"""Analisis lengkap Topik 06. Pakai: python analisis.py [file.csv]   (default data_mentah.csv)
Keluaran: tabel_deskriptif.csv, hasil_uji.txt, grafik_*.png"""
import sys
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ALPHA = 0.05
path = sys.argv[1] if len(sys.argv) > 1 else "data_mentah.csv"
df = pd.read_excel(path, sheet_name="Data_Mentah") if path.endswith("xlsx") else pd.read_csv(path)
out = []
def say(s=""): print(s); out.append(s)

# ---------- 1. VALIDASI DATA ----------
say("=== 1. VALIDASI DATA ===")
kol = ["Sesi", "Flask_Latensi_ms", "FastAPI_Latensi_ms", "Flask_RPS", "FastAPI_RPS"]
assert all(k in df.columns for k in kol), f"Kolom wajib: {kol}"
cek = {
  "Jumlah sesi n = 30": len(df) == 30,
  "Tidak ada data kosong (NaN)": not df[kol].isna().any().any(),
  "Semua nilai positif": bool((df[kol[1:]] > 0).all().all()),
  "Nomor sesi unik": df["Sesi"].is_unique,
}
if "Flask_Error" in df.columns:
    cek["Tidak ada request gagal"] = int(df["Flask_Error"].sum() + df["FastAPI_Error"].sum()) == 0
conc = float(df["Concurrency"].iloc[0]) if "Concurrency" in df.columns else 100.0
for nama in ["Flask", "FastAPI"]:     # Hukum Little: latensi(s) x RPS ~ concurrency
    L = df[f"{nama}_Latensi_ms"] / 1000 * df[f"{nama}_RPS"]
    cek[f"Hukum Little {nama} (latensi x RPS ~ {conc:.0f}, toleransi 25%)"] = bool(((L - conc).abs() / conc < 0.25).all())
for k, v in cek.items(): say(f"[{'OK' if v else 'PERIKSA'}] {k}")
fl, fa = df["Flask_Latensi_ms"], df["FastAPI_Latensi_ms"]

# ---------- 2. DESKRIPTIF ----------
say("\n=== 2. STATISTIK DESKRIPTIF & 95% CI ===")
rows = {}
for nama, x in [("Flask Latensi (ms)", fl), ("FastAPI Latensi (ms)", fa),
                ("Flask RPS", df["Flask_RPS"]), ("FastAPI RPS", df["FastAPI_RPS"])]:
    n = len(x); m = x.mean(); s = x.std(ddof=1); se = s / np.sqrt(n); t = stats.t.ppf(1 - ALPHA/2, n-1)
    q1, q3 = x.quantile(.25), x.quantile(.75); iqr = q3 - q1
    outl = x[(x < q1 - 1.5*iqr) | (x > q3 + 1.5*iqr)]
    rows[nama] = {"n": n, "Mean": m, "Median": x.median(), "SD": s, "Varians": s**2, "Min": x.min(),
                  "Q1": q1, "Q3": q3, "IQR": iqr, "Maks": x.max(), "Skewness": stats.skew(x, bias=False),
                  "SE": se, "CI95_bawah": m - t*se, "CI95_atas": m + t*se,
                  "Outlier (sesi:nilai)": "; ".join(f"{df.Sesi[i]}:{v}" for i, v in outl.items()) or "-"}
tab = pd.DataFrame(rows).T; tab.to_csv("tabel_deskriptif.csv")
say(tab.to_string())

# ---------- 3. UJI ASUMSI ----------
say("\n=== 3. UJI ASUMSI ===")
sw_f, sw_a = stats.shapiro(fl), stats.shapiro(fa); lev = stats.levene(fl, fa, center="median")
say(f"Shapiro-Wilk Flask   : W={sw_f.statistic:.3f}, p={sw_f.pvalue:.4f} -> {'normal' if sw_f.pvalue>ALPHA else 'TIDAK normal'}")
say(f"Shapiro-Wilk FastAPI : W={sw_a.statistic:.3f}, p={sw_a.pvalue:.4f} -> {'normal' if sw_a.pvalue>ALPHA else 'TIDAK normal'}")
say(f"Levene               : F={lev.statistic:.3f}, p={lev.pvalue:.6f} -> varians {'homogen' if lev.pvalue>ALPHA else 'TIDAK homogen'}")
normal = sw_f.pvalue > ALPHA and sw_a.pvalue > ALPHA
if normal and lev.pvalue > ALPHA: metode, eq = "Student's t-test (varians sama)", True
elif normal:                       metode, eq = "Welch's t-test (varians tidak sama)", False
else:                              metode, eq = "Mann-Whitney U (data tidak normal)", None
say(f"Metode terpilih otomatis: {metode}")

# ---------- 4. UJI HIPOTESIS ----------
say(f"\n=== 4. UJI HIPOTESIS (alpha={ALPHA}) ===")
say("H0: mu_FastAPI = mu_Flask | H1: mu_FastAPI < mu_Flask (satu arah kiri)")
def ttest(a, b, equal_var):
    r = stats.ttest_ind(a, b, equal_var=equal_var, alternative="less")
    va, vb, na, nb = a.var(ddof=1), b.var(ddof=1), len(a), len(b)
    if equal_var: dfree = na + nb - 2
    else:
        x, y = va/na, vb/nb; dfree = (x+y)**2 / (x**2/(na-1) + y**2/(nb-1))
    return r.statistic, dfree, r.pvalue, stats.t.ppf(ALPHA, dfree)
for nm, ev in [("Welch", False), ("Student", True)]:
    t, d, p, tk = ttest(fa, fl, ev)
    say(f"{nm:8s}: t={t:.3f}, df={d:.2f}, t kritis={tk:.3f}, p(satu sisi)={p:.3e}")
u = stats.mannwhitneyu(fa, fl, alternative="less")
say(f"Mann-Whitney: U={u.statistic:.1f}, p(satu sisi)={u.pvalue:.3e}")
if eq is None: p_final = u.pvalue
else: p_final = ttest(fa, fl, eq)[2]
say(f"KEPUTUSAN ({metode}): p={p_final:.3e} -> {'TOLAK H0' if p_final < ALPHA else 'GAGAL TOLAK H0'}")

# ---------- 5. EFFECT SIZE ----------
say("\n=== 5. DAMPAK PRAKTIS ===")
t, d, p, tk = ttest(fa, fl, False)
diff = fa.mean() - fl.mean(); se = np.sqrt(fa.var(ddof=1)/30 + fl.var(ddof=1)/30); t2 = stats.t.ppf(1-ALPHA/2, d)
say(f"Selisih rata-rata (FastAPI - Flask) = {diff:.2f} ms; CI95 selisih = [{diff-t2*se:.2f}, {diff+t2*se:.2f}]")
say(f"Perubahan latensi = {diff/fl.mean()*100:.2f}% ; speedup = {fl.mean()/fa.mean():.2f}x")
say(f"Cohen's d = {diff/np.sqrt((fa.var(ddof=1)+fl.var(ddof=1))/2):.2f}  (|d|: 0.2 kecil, 0.5 sedang, 0.8 besar)")
rt = stats.ttest_ind(df.FastAPI_RPS, df.Flask_RPS, equal_var=False, alternative="greater")
say(f"RPS (pendukung): Welch t={rt.statistic:.2f}, p={rt.pvalue:.3e}; Mann-Whitney p={stats.mannwhitneyu(df.FastAPI_RPS, df.Flask_RPS, alternative='greater').pvalue:.3e}")
open("hasil_uji.txt", "w", encoding="utf-8").write("\n".join(out))

# ---------- 6. GRAFIK ----------
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for a_, x, nm, c in [(ax[0], fl, "Flask", "tab:red"), (ax[1], fa, "FastAPI", "tab:green")]:
    a_.hist(x, bins=8, color=c, edgecolor="k", alpha=.8); a_.set_title(f"Histogram latensi {nm}")
    a_.set_xlabel("Latensi (ms)"); a_.set_ylabel("Frekuensi")
plt.tight_layout(); plt.savefig("grafik_histogram.png", dpi=150); plt.close()
plt.figure(figsize=(5, 4)); plt.boxplot([fl, fa]); plt.xticks([1, 2], ["Flask", "FastAPI"]); plt.ylabel("Latensi (ms)")
plt.title("Boxplot latensi (n=30 sesi)"); plt.tight_layout(); plt.savefig("grafik_boxplot.png", dpi=150); plt.close()
plt.figure(figsize=(5, 4))
ms = [tab.loc["Flask Latensi (ms)"], tab.loc["FastAPI Latensi (ms)"]]
plt.bar(["Flask", "FastAPI"], [m["Mean"] for m in ms], yerr=[m["Mean"] - m["CI95_bawah"] for m in ms],
        capsize=8, color=["tab:red", "tab:green"]); plt.ylabel("Rata-rata latensi (ms)")
plt.title("Rata-rata latensi dengan error bar 95% CI"); plt.tight_layout(); plt.savefig("grafik_ci.png", dpi=150); plt.close()
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for a_, x, nm in [(ax[0], fl, "Flask"), (ax[1], fa, "FastAPI")]:
    stats.probplot(x, dist="norm", plot=a_); a_.set_title(f"Q-Q plot {nm}")
plt.tight_layout(); plt.savefig("grafik_qq.png", dpi=150); plt.close()
print("\nTersimpan: tabel_deskriptif.csv, hasil_uji.txt, grafik_histogram/boxplot/ci/qq.png")
