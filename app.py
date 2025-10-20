from flask import Flask, render_template, request, redirect, url_for
import webAnalyzer

app = Flask(__name__)

@app.route('/', methods = ['GET', 'POST'])
def mainpage():

    if request.method == 'POST':
        web_url = request.form['web_url']

        data = webAnalyzer.mainfuc(web_url)
        return render_template('info.html', data=data)

    return render_template('main.html')

@app.route('/h')
def info():
    data = """Website: www.google.com
1. Supports http2: True
2. List of cookies:
cookie name: AEC, expires time: Sat, 18-Apr-2026 03:13:22 GMT, domain: .google.com
cookie name: NID, expires time: Tue, 21-Apr-2026 03:13:22 GMT, domain: .google.com
3. Password protected: No"""
    return render_template('info.html',data=data)


if __name__ == "__main__":
    app.run(debug=True)


#get the ip address and the port of the server
#get the location of the server and show it in google map using api
#define if the server supports TLS
#use ping and trace route to get more information
#with trace route make a map in that in which cities packet went through
#use ping to get the latency and packet loss of packets