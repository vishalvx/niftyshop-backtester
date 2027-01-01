"""Traded value per day from the raw bhavcopies' own rupee figure, aligned to panel.npz."""
import zipfile, glob, os, numpy as np, datetime as dt
from concurrent.futures import ProcessPoolExecutor
from paths import DATA, BUILD, nse_build
nb = nse_build()
import renames
def one(y):
    out = []
    for p in sorted(glob.glob(os.path.join(BUILD, "nse", "bhav", str(y), "*.zip"))):
        with zipfile.ZipFile(p) as z: t = z.read(z.namelist()[0]).decode("latin-1").split("\n")
        h = [x.strip() for x in t[0].split(",")]; a, b, c = (0, 1, h.index("TOTTRDVAL")) if h[0] == "SYMBOL" else (h.index("TckrSymb"), h.index("SctySrs"), h.index("TtlTrfVal"))
        m = {}
        for l in t[1:]:
            r = l.split(",")
            if len(r) > c and r[b].strip() in nb.SERIES_OK: m[r[a].strip()] = m.get(r[a].strip(), 0) + float(r[c] or 0)
        out.append((os.path.basename(p)[:8], m))
    return out
if __name__ == "__main__":
    Z = np.load(os.path.join(DATA, "panel.npz")); days = {str(d).replace("-", ""): i for i, d in enumerate(Z["days"])}; names = list(map(str, Z["names"])); TN = np.full((len(days), len(names)), np.nan, np.float32)
    syms = renames.symbols(); sp = {}
    for j, c in enumerate(names):
        for s, a, b in syms.history(c): sp.setdefault(s, []).append((a or dt.date.min, b or dt.date.max, j))
    with ProcessPoolExecutor(5) as ex:
        for part in ex.map(one, range(2005, 2027)):
            for d, m in part:
                i = days.get(d); dd = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
                if i is None: continue
                for s, v in m.items():
                    for a, b, j in sp.get(s, ()):
                        if a <= dd < b: TN[i, j] = v
    np.savez_compressed(os.path.join(DATA, "turnover.npz"), TN=TN); print(TN.shape, np.isfinite(TN).sum())
