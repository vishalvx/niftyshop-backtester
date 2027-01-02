"""Map release company names to the NSE symbol traded at that date, using NSE's own corporate-action records, lists and rename file."""
import json, csv, re, glob, difflib
from collections import defaultdict, Counter
from paths import BUILD
def norm(s):
    s = s.lower().replace("&", " and ").replace("(i)", " india ").replace("(india)", " india ")
    s = re.sub(r"\b(limited|ltd|company|co|corporation|corpn|corp|the|of|and|industries|inds|india|private|pvt)\b\.?", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)
def norm2(s): return re.sub(r"[^a-z0-9]", "", re.sub(r"\b(limited|ltd|the)\b\.?", " ", s.lower().replace("&", " and ")))
strict, loose = defaultdict(Counter), defaultdict(Counter)
def add(n, s):
    if n and s: strict[norm2(n)][s] += 1; loose[norm(n)][s] += 1
for f in glob.glob(BUILD + "/nse/ca/*.json"):
    for r in json.load(open(f)): add(r.get("comp", ""), r["symbol"].strip())
for r in csv.reader(open(BUILD + "/nse/lists/symbolchange.csv", encoding="latin-1")):
    if len(r) >= 4: add(r[0], r[2].strip())
for r in csv.DictReader(open(BUILD + "/nse/lists/EQUITY_L.csv", encoding="latin-1")): add(r["NAME OF COMPANY"], r["SYMBOL"].strip())
for r in csv.DictReader(open(BUILD + "/pit/broad/changes/NIFTY500.csv")): add(r["company"], r["symbol"])
for r in csv.DictReader(open(BUILD + "/pit/broad/intervals/NIFTY500.csv")): add(r["company"], r["symbol_at_entry"])
raw = json.load(open(BUILD + "/events.json"))
for r in raw:
    if r[5]: add(r[4], r[5])
if __name__ == "__main__":
    names = sorted({r[4] for r in raw if r[3] in ("in", "out") and not r[5]})
    miss = []; amb = []
    for n in names:
        c = strict.get(norm2(n)) or loose.get(norm(n))
        if not c: miss.append((n, [(x, dict(loose[x])) for x in difflib.get_close_matches(norm(n), loose, 3, 0.75)]))
        elif len(c) > 1: amb.append((n, dict(c)))
    print(len(names), "names; unmatched", len(miss), "ambiguous", len(amb))
    for m in miss: print("MISS", m)
    for a in amb: print("AMB", a)
