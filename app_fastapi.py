"""Server FastAPI (ASGI) - endpoint /data. Jalankan: python app_fastapi.py  (port 8000)"""
import asyncio
from fastapi import FastAPI
import uvicorn

app = FastAPI()
PAYLOAD = [{"id": i, "nama": f"item-{i}", "harga": 1000 * i} for i in range(1, 21)]

@app.get("/data")
async def data():
    await asyncio.sleep(0.005)        # simulasi I/O ringan (5 ms), SAMA di kedua framework
    return {"status": "ok", "items": PAYLOAD}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")   # 1 proses
