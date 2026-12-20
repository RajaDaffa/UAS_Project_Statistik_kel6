"""Load test: 30 sesi x 2 framework, 100 concurrent users, urutan diselang-seling.
Hasil: data_mentah.csv (kolom sama seperti file dosen) + spesifikasi_lingkungan.txt
Pakai:  python bench.py            (penuh: 30 sesi x 3000 request)
        python bench.py --uji      (uji cepat: 5 sesi x 500 request)"""
import argparse, asyncio, csv, platform, random, statistics, sys, time
import httpx

URL = {"Flask": "http://127.0.0.1:5000/data", "FastAPI": "http://127.0.0.1:8000/data"}

async def satu_sesi(url, total, conc):
    sisa = {"n": total}; lat = []; err = 0
    async def worker(client):
        nonlocal err
        while sisa["n"] > 0:
            sisa["n"] -= 1
            t0 = time.perf_counter()
            try:
                ok = (await client.get(url)).status_code == 200
            except Exception:
                ok = False
            dt = (time.perf_counter() - t0) * 1000
            if ok: lat.append(dt)
            else: err += 1
    lim = httpx.Limits(max_connections=conc, max_keepalive_connections=conc)
    async with httpx.AsyncClient(limits=lim, timeout=15) as c:
        t0 = time.perf_counter()
        await asyncio.gather(*[worker(c) for _ in range(conc)])
        dur = time.perf_counter() - t0
    lat.sort()
    return statistics.mean(lat), lat[int(0.95 * len(lat)) - 1], len(lat) / dur, err

async def main(sesi, total, conc, warm):
    random.seed(42)
    print("Warm-up ...")
    for nama in URL:
        await satu_sesi(URL[nama], warm, conc)
    baris = []
    for s in range(1, sesi + 1):
        urut = ["Flask", "FastAPI"]; random.shuffle(urut)      # kontrol drift/noise
        h = {}
        for nama in urut:
            h[nama] = await satu_sesi(URL[nama], total, conc)
            await asyncio.sleep(1)
        baris.append([s, round(h["Flask"][0], 2), round(h["FastAPI"][0], 2),
                      round(h["Flask"][2], 1), round(h["FastAPI"][2], 1),
                      round(h["Flask"][1], 2), round(h["FastAPI"][1], 2),
                      h["Flask"][3], h["FastAPI"][3], total, conc])
        print(f"sesi {s}: Flask {h['Flask'][0]:.1f} ms | FastAPI {h['FastAPI'][0]:.1f} ms")
    with open("data_mentah.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Sesi", "Flask_Latensi_ms", "FastAPI_Latensi_ms", "Flask_RPS", "FastAPI_RPS",
                    "Flask_P95_ms", "FastAPI_P95_ms", "Flask_Error", "FastAPI_Error", "Req_per_sesi", "Concurrency"])
        w.writerows(baris)
    import importlib.metadata as md
    with open("spesifikasi_lingkungan.txt", "w") as f:
        f.write(f"OS: {platform.platform()}\nCPU: {platform.processor()}\nPython: {sys.version.split()[0]}\n")
        for p in ["flask", "waitress", "fastapi", "uvicorn", "httpx"]:
            f.write(f"{p}: {md.version(p)}\n")
        f.write(f"Sesi: {sesi}; request/sesi: {total}; concurrency: {conc}; warm-up: {warm}\n")
        f.write("ISI MANUAL: model CPU, RAM, jenis disk (SSD/HDD), aplikasi lain yang ditutup\n")
    print("Selesai -> data_mentah.csv, spesifikasi_lingkungan.txt")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--uji", action="store_true")
    a = ap.parse_args()
    if a.uji: asyncio.run(main(5, 500, 100, 200))
    else:     asyncio.run(main(30, 3000, 100, 500))
