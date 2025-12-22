## WebAnalyzer - Simple HTTP/HTTPS Response Analyzer
==============================================


## Description:
------------
This script tests a given website URL and provides information about:
1. Whether the server supports HTTP/2
2. Any cookies returned by the server
3. Whether the website requires password protection (HTTP 401)

It also follows redirects, parses cookies, and prints useful diagnostic 
information about the website's response.

---------------------------------------------------------
## Usage:
------
    python3 WebAnalyzer.py <url>

## Example:
--------
    python3 WebAnalyzer.py https://example.com

---------------------------------------------------------
## Features:
---------
- Establishes TCP connections over HTTP or HTTPS
- Forces HTTP/1.1 request by default
- Negotiates ALPN to check if HTTP/2 is supported
- Handles common HTTP response codes:
  * 200 (OK)
  * 301 / 302 (Redirect)
  * 401 (Unauthorized / password-protected)
  * 404 (Not Found)
  * 505 (HTTP Version Not Supported)
- Parses and displays cookies with attributes:
  * name
  * expires time
  * domain
- Validates hostnames before connecting
- Follows Location headers on redirects

---------------------------------------------------------
## Output:
-------
The script prints a final summary report:

    Website: <hostname>
    1. Supports http2: True/False
    2. List of cookies:
       - cookie name: <name>, expires time: <time>, domain: <domain>
       OR
       No cookies received
    3. Password protected: Yes/No

---------------------------------------------------------
