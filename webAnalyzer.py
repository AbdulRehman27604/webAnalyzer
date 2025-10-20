import sys
import ssl
from urllib.parse import urlparse
import socket
import re
import time

# Global variables
cookies = []
is_protected = False
response_time = None


def webconnection(hostname, portnumber, path, use_ssl=False):
    """
    Establish a connection to the given hostname and port,
    send an HTTP GET request, and return the server's response.
    """

    global response_time
    # Create a TCP socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # Wrap in SSL if HTTPS
    if use_ssl:
        context = ssl.create_default_context()
        context.set_alpn_protocols(["http/1.1"])  # Force HTTP/1.1
        s = context.wrap_socket(s, server_hostname=hostname)

    start_time = time.time()
    # Connect to the server
    s.connect((hostname, portnumber))

    # Build and send HTTP request
    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {hostname}\r\n"
        f"Connection: close\r\n\r\n"
    )
    s.send(request.encode())

    # Read response data
    data = b""
    while True:
        try:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
        except socket.timeout:
            break

    s.close()

    end_time = time.time()
    response_time = round(end_time - start_time, 3)

    # Process and return parsed response
    return handle_response(request, data, hostname, portnumber, use_ssl)


def check_http2(hostname, port):
    """
    Check if the server supports HTTP/2 using ALPN negotiation.
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    context = ssl.create_default_context()
    context.set_alpn_protocols(["h2", "http/1.1"])
    s = context.wrap_socket(s, server_hostname=hostname)
    s.connect((hostname, port))
    protocol = s.selected_alpn_protocol()
    s.close()
    return protocol == "h2"


def handle_response(request, data, hostname, portnumber, use_ssl):
    """
    Decode server response and split headers from body.
    Forward headers/body to response parser.
    """
    text = data.decode(errors="ignore")
    parts = text.split("\r\n\r\n", 1)

    if len(parts) == 2:
        headers_text, body = parts
    else:
        headers_text, body = text, ""


    return parse_http_response(headers_text, body, hostname, portnumber, use_ssl)


def parse_http_response(headers_text, body, hostname, portnumber, use_ssl):
    """
    Handle server response based on status codes.
    """
    global is_protected
    #print(headers_text)
    header_lines = headers_text.splitlines()
    if not header_lines:
        print("No response received.")
        return hostname, use_ssl and check_http2(hostname, portnumber)

    # Parse HTTP status code
    status_line = header_lines[0]
    parts = status_line.split(" ", 2)
    if len(parts) < 2:
        print("Invalid response")
        return hostname, use_ssl and check_http2(hostname, portnumber)

    status_code = int(parts[1])

    # Handle response codes
    if status_code == 200:
        parse_cookies(header_lines)
        return hostname, use_ssl and check_http2(hostname, portnumber)

    elif status_code in (301, 302):
        return redirect_server(header_lines)

    elif status_code == 401:
        is_protected = True

    elif status_code == 404:
        print("The requested document does not exist on this server")

    elif status_code == 505:
        print("HTTP version not supported")

    else:
        print(f"Unhandled status code: {status_code}")

    return hostname, use_ssl and check_http2(hostname, portnumber)


def parse_cookies(header_lines):
    """
    Parse Set-Cookie headers and store cookie attributes in global list.
    """
    global cookies
    cookies = []  # Reset for each new request

    for line in header_lines:
        if line.lower().startswith("set-cookie:"):
            cookie_str = line.split(":", 1)[1].strip()
            parts = [p.strip() for p in cookie_str.split(";")]

            cookie_dict = {}
            name_value = parts[0].split("=", 1)
            cookie_dict["name"] = name_value[0]

            # Extract cookie attributes
            for attr in parts[1:]:
                if "=" in attr:
                    key, val = attr.split("=", 1)
                    key = key.lower()
                    if key == "expires":
                        cookie_dict["expires"] = val
                    elif key == "domain":
                        cookie_dict["domain"] = val
                else:
                    key = attr.lower()
                    cookie_dict[key] = True

            cookies.append(cookie_dict)


def redirect_server(header_lines):
    """
    Handle HTTP redirects by following Location header.
    """

    for line in header_lines:
        if line.lower().startswith("location:"):
            location = line.split(":", 1)[1].strip()
            #print(f"Redirecting to {location} ...")

            # Normalize redirect URL
            if "http" in location and "https" in location:
                parts = re.split(r"https?://", location)
                for part in parts:
                    if part:
                        location = "https://" + part  # Force HTTPS
                        break

            parsed = urlparse(location)
            new_host = parsed.hostname
            new_path = parsed.path if parsed.path else "/"

            # Decide on new scheme and port
            if parsed.scheme == "http":
                new_port = 443
                use_ssl = True
            else:
                new_port = parsed.port or (443 if parsed.scheme == "https" else 80)
                use_ssl = parsed.scheme == "https"

            return webconnection(new_host, new_port, new_path, use_ssl)


def url_parser(raw_input):
    """
    Parse input URL into scheme, hostname, port, and path.
    Always prepend http:// if no scheme is given.
    """
    if "://" not in raw_input:
        raw_input = "http://" + raw_input   # default scheme

    parsed = urlparse(raw_input)
    scheme = parsed.scheme or "http"
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("Invalid URL: missing hostname")

    port = parsed.port or (443 if scheme == "https" else 80)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query

    return scheme, hostname, port, path

def print_final_info(hostname, support_http2):
    """
    Return final report about the website instead of printing it.
    """
    global cookies, is_protected
    http2_ok = "True" if support_http2 else "False"

    lines = []
    lines.append(f"Website: {hostname}")
    lines.append(f"1. Supports http2: {http2_ok}")
    lines.append(f"2. Response time: {response_time} seconds")

    if cookies:
        lines.append("3. List of cookies:")
        for c in cookies:
            output = f"cookie name: {c.get('name', '')}"
            if "expires" in c:
                output += f", expires time: {c['expires']}"
            if "domain" in c:
                output += f", domain: {c['domain']}"
            lines.append(output)
    else:
        lines.append("3. No cookies received")

    password_protect = "Yes" if is_protected else "No"
    lines.append(f"4. Password protected: {password_protect}")

    # ✅ Instead of printing, return as a single string
    return "\n".join(lines)

def validate_hostname(hostname):
    """
    Check if a hostname can be resolved via DNS.
    """
    try:
        socket.gethostbyname(hostname)
        return True
    except socket.gaierror:
        return False


def mainfuc(raw_input):
    try:
        scheme, hostname, portnumber, path = url_parser(raw_input)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    if not validate_hostname(hostname):
        print(f"Error: Hostname '{hostname}' could not be resolved.")
        sys.exit(1)

    use_ssl = scheme == "https"

    # Check HTTP/2 support
    try:
        supports_http2 = check_http2(hostname, 443)
    except Exception:
        supports_http2 = False

    # Perform connection and request
    final_host, _ = webconnection(
        hostname, portnumber, path=path, use_ssl=use_ssl
    )

    # Report results
    return print_final_info(final_host, supports_http2)





