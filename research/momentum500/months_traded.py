"""Which symbols traded in each month of 2006-2015, from every fourth bhavcopy: used to pick between company names."""
import zipfile, glob, json, os
from concurrent.futures import ProcessPoolExecutor
from paths import BUILD

def one(y):
    out = {}
    for p in sorted(glob.glob(os.path.join(BUILD, "nse", "bhav", str(y), "*.zip")))[::4]:
        b = os.path.basename(p); k = f"{b[:4]}-{b[4:6]}"
        with zipfile.ZipFile(p) as z: t = z.read(z.namelist()[0]).decode("latin-1")
        out.setdefault(k, set()).update(r.split(",")[0].strip() for r in t.splitlines()[1:] if r.split(",")[1].strip() in ("EQ", "BE", "BZ"))
    return {k: sorted(v) for k, v in out.items()}

if __name__ == "__main__":
    d = {}
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, range(2006, 2016)): d.update(r)
    json.dump(d, open(os.path.join(BUILD, "months_traded.json"), "w")); print(len(d))
