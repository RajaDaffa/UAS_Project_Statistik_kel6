"""Simulasi untuk MEMBUKTIKAN prosedur analisis benar. Pakai: python simulasi_validasi.py [file.csv]"""
import sys
import numpy as np, pandas as pd
from scipy import stats
ALPHA = 0.05; rng = np.random.default_rng(42)
path = sys.argv[1] if len(sys.argv) > 1 else "data_mentah.csv"
df = pd.read_excel(path, sheet_name="Data_Mentah") if path.endswith("xlsx") else pd.read_csv(path)
fl, fa = df["Flask_Latensi_ms"].to_numpy(), df["FastAPI_Latensi_ms"].to_numpy()
n = len(fl); out = []
def say(s=""): print(s); out.append(s)

say("=== A. Rumus manual vs scipy (Welch) ===")
va, vb = fa.var(ddof=1), fl.var(ddof=1); se = np.sqrt(va/n + vb/n)
t_man = (fa.mean() - fl.mean()) / se
df_man = (va/n + vb/n)**2 / ((va/n)**2/(n-1) + (vb/n)**2/(n-1))
r = stats.ttest_ind(fa, fl, equal_var=False, alternative="less")
say(f"t manual={t_man:.4f} | scipy={r.statistic:.4f} | df manual={df_man:.3f} | scipy={r.df:.3f}")
say("Cocok" if np.isclose(t_man, r.statistic) and np.isclose(df_man, r.df) else "TIDAK cocok -> periksa rumus")

say("\n=== B. Simulasi Tipe I: kalau H0 benar, berapa % salah menolak? (target ~ 5%) ===")
B = 10000; mu = np.concatenate([fa, fl]).mean()
X = rng.normal(mu, fa.std(ddof=1), (B, n)); Y = rng.normal(mu, fl.std(ddof=1), (B, n))
p = stats.ttest_ind(X, Y, axis=1, equal_var=False, alternative="less").pvalue
say(f"Tolak H0 pada {np.mean(p < ALPHA)*100:.2f}% dari {B} simulasi (harapan sekitar 5%)")

say("\n=== C. Simulasi Power: jika selisih sama seperti data, seberapa sering terdeteksi? ===")
X = rng.normal(fa.mean(), fa.std(ddof=1), (B, n)); Y = rng.normal(fl.mean(), fl.std(ddof=1), (B, n))
p = stats.ttest_ind(X, Y, axis=1, equal_var=False, alternative="less").pvalue
say(f"Power = {np.mean(p < ALPHA)*100:.2f}% dengan n={n} per kelompok")

say("\n=== D. Uji permutasi (tanpa asumsi distribusi) vs Welch ===")
obs = fa.mean() - fl.mean(); gab = np.concatenate([fa, fl]); cnt = 0; P = 20000
for _ in range(P):
    rng.shuffle(gab); cnt += (gab[:n].mean() - gab[n:].mean()) <= obs
say(f"p permutasi = {(cnt+1)/(P+1):.5f} (batas bawah resolusi = {1/(P+1):.5f}); p Welch = {r.pvalue:.3e}")

say("\n=== E. Bootstrap 95% CI selisih rata-rata ===")
bs = [rng.choice(fa, n).mean() - rng.choice(fl, n).mean() for _ in range(10000)]
say(f"CI bootstrap = [{np.percentile(bs, 2.5):.2f}, {np.percentile(bs, 97.5):.2f}] ms")

say("\n=== F. Sensitivitas: buang 1 sesi (leave-one-out), apakah keputusan berubah? ===")
ps = []
for i in range(n):
    m = np.arange(n) != i
    ps.append(stats.ttest_ind(fa[m], fl[m], equal_var=False, alternative="less").pvalue)
say(f"p terbesar dari {n} skenario = {max(ps):.3e} -> keputusan {'TIDAK berubah' if max(ps) < ALPHA else 'BERUBAH pada beberapa skenario'}")
open("simulasi_hasil.txt", "w", encoding="utf-8").write("\n".join(out))
