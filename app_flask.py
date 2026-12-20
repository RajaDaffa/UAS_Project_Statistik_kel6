"""Server Flask (WSGI) - endpoint /data. Jalankan: python app_flask.py  (port 5000)"""
import time
from flask import Flask, jsonify
from waitress import serve

app = Flask(__name__)
PAYLOAD = [{"id": i, "nama": f"item-{i}", "harga": 1000 * i} for i in range(1, 21)]

@app.get("/data")
def data():
    time.sleep(0.005)                 # simulasi I/O ringan (5 ms), SAMA di kedua framework
    return jsonify({"status": "ok", "items": PAYLOAD})

if __name__ == "__main__":
    serve(app, host="127.0.0.1", port=5000, threads=4, connection_limit=1000)   # 1 proses, 4 thread
