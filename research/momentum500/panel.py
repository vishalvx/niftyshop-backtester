"""Compact day x symbol arrays from the built price files, so every later step loads in under a second."""
import glob, os, numpy as np
from paths import BUILD
def main():
    fs = sorted(f for f in glob.glob(BUILD + "/prices/*.csv") if not f.endswith("_div.csv"))
    names = [os.path.basename(f)[:-4].replace("_and_", "&") for f in fs]
    alld = set(); data = []
    for f in fs:
        rows = [l.split(",") for l in open(f).read().split("\n")[1:] if l]
        d = [r[0] for r in rows]; alld.update(d); data.append((d, [float(r[1]) for r in rows], [float(r[4]) for r in rows], [float(r[6]) for r in rows]))
    days = sorted(alld); ix = {d: i for i, d in enumerate(days)}
    O, C, V, DV = (np.full((len(days), len(fs)), np.nan, np.float64) for _ in range(4)); DV[:] = 0
    for j, (d, o, c, v) in enumerate(data):
        i = [ix[x] for x in d]; O[i, j] = o; C[i, j] = c; V[i, j] = v
        p = fs[j][:-4] + "_div.csv"
        if os.path.exists(p):
            for l in open(p).read().split("\n")[1:]:
                if l:
                    a, b = l.split(","); k = np.searchsorted(days, a)
                    if k < len(days): DV[k, j] += float(b)
    np.savez(BUILD + "/panel_unsplit.npz", days=np.array(days), names=np.array(names), O=O, C=C, V=V, DV=DV); print(C.shape, np.isfinite(C).sum())
main()
