from flask import Flask
import psutil
import socket

app = Flask(__name__)

def check_server(ip, port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    result = sock.connect_ex((ip, port))
    sock.close()

    if result == 0:
        return "ONLINE"
    return "OFFLINE"

@app.route("/")
def home():
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    server_status = check_server("127.0.0.1", 5000)

    return f"""
    <html>
    <head>
        <meta http-equiv="refresh" content="5">
        <title>MCraft Infrastructure Monitoring</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                background-color: #f4f7fb;
                margin: 0;
                padding: 0;
            }}

            .container {{
                width: 600px;
                margin: 80px auto;
                background-color: white;
                padding: 30px;
                border-radius: 15px;
                box-shadow: 0 10px 25px rgba(0,0,0,0.1);
            }}

            h1 {{
                text-align: center;
                color: #0f172a;
            }}

            .card {{
                background-color: #eef4ff;
                margin: 15px 0;
                padding: 18px;
                border-radius: 10px;
                font-size: 20px;
            }}

            .value {{
                font-weight: bold;
                color: #2563eb;
            }}

            .online {{
                color: green;
                font-weight: bold;
            }}

            .offline {{
                color: red;
                font-weight: bold;
            }}
        </style>
    </head>

    <body>
        <div class="container">
            <h1>MCraft Infrastructure Monitoring</h1>

            <div class="card">
                CPU-Auslastung: <span class="value">{cpu}%</span>
            </div>

            <div class="card">
                RAM-Auslastung: <span class="value">{ram}%</span>
            </div>

            <div class="card">
                Serverstatus: <span class="{server_status.lower()}">{server_status}</span>
            </div>

            <div class="card">
                Aktualisierung: alle 5 Sekunden
            </div>
        </div>
    </body>
    </html>
    """

app.run(host="0.0.0.0", port=5000)
