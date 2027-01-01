"""Adjusted prices from December 2005 for every Nifty 500 member since 2007, built with research/py/nse_build.py.
Writes DATA/build/prices/."""
import os, csv, datetime as dt, glob
from concurrent.futures import ProcessPoolExecutor
from paths import HERE, BUILD, nse_build
nb = nse_build()
import renames
nb.PRICE_DIR = os.path.join(BUILD, "prices"); nb.PRICE_START = dt.date(2005, 12, 1); nb.CA_OUT = os.path.join(BUILD, "corporate_actions.csv")
nb.INDICES = {"nifty500": (500, "", "2007-01-01", None)}
def _chunk(a):
    files, spans = a; out = {}
    for path in files:
        day = dt.datetime.strptime(os.path.basename(path)[:8], "%Y%m%d").date()
        for sym, ser, o, h, lo, cl, v in nb.read_bhav(path):
            if sym not in spans or ser not in nb.SERIES_OK or cl <= 0: continue
            for x, y, c in spans[sym]:
                if x <= day < y:
                    prev = out.setdefault(c, {}).get(day)
                    if prev is None or (prev[6] != "EQ" and ser == "EQ"): out[c][day] = (o or cl, h or cl, lo or cl, cl, v, sym, ser)
    return out
def raw_series(syms, canon):
    """Same result as nse_build.raw_series, read in parallel."""
    spans = nb.defaultdict(list)
    for c in canon:
        for sym, a, b in syms.history(c): spans[sym].append((a or dt.date.min, b or dt.date.max, c))
    files = sorted(glob.glob(nb.RAW + "/bhav/*/*.zip")); n = 24
    out = {c: {} for c in canon}
    with ProcessPoolExecutor(6) as ex:
        for part in ex.map(_chunk, [(files[i::n], dict(spans)) for i in range(n)]):
            for c, d in part.items(): out[c].update(d)
    return out
nb.raw_series = raw_series
def universe_symbols():
    return sorted({r["symbol"] for r in csv.DictReader(open(os.path.join(HERE, "nifty500_members.csv")))})
nb.universe_symbols = universe_symbols
# build_prices makes its own Symbols from the committed overrides, which lack this study's extra renames
nb.Symbols = lambda ov, _make=renames.symbols: _make()
if __name__ == "__main__": nb.build_prices()
