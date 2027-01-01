"""Nifty 500 membership spells Jan 2007 -> now. 2015 on: the MIT-licensed marketcalls/india-index-pit-universe build.
2007-2014: walk back from its 1 Jan 2015 state through NSE's own press releases, undoing each change."""
import csv, json, os, datetime as dt
from collections import defaultdict
from paths import HERE, BUILD
import company_names as mp, renames
syms = renames.symbols(); D = dt.date.fromisoformat
HAND = json.load(open(os.path.join(HERE, "hand_names.json")))
present = json.load(open(os.path.join(BUILD, "months_traded.json")))  # month -> symbols traded
def traded(sym, on):
    for k in range(0, 4):
        for sgn in (-1, 1):
            m = on.year * 12 + on.month - 1 + sgn * k
            if sym in P.get(f"{m//12}-{m%12+1:02d}", ()): return True
    return False
P = {k: set(v) for k, v in present.items()}
raw = json.load(open(os.path.join(BUILD, "events.json")))
DROP = {"ind_prs04092009": "superseded by 09092009", "ind_prs07112013": "superseded by 13112013"}
DATE = {"ind_prs09092009": "2009-10-22", "ind_prs23032011": "2011-03-25", "ind_prs13112013": "2013-11-18"}
ev = []
for rid, pub, when, act, name, sym, _ in raw:
    if act not in ("in", "out") or rid in DROP: continue
    when = DATE.get(rid, when)
    if rid == "ind_prs04042012" and name.startswith(("Alfa", "J. Kumar")): when = "2012-04-12"
    ev.append([rid, when, act, name, sym])
ev += [["ind_prs02082013","2013-08-07","out","Sujana Tower","SUJANATOW"],["ind_prs02082013","2013-08-07","in","Wipro","WIPRO"],
 ["ind_prs05032013","2013-03-07","out","Orient Paper","ORIENTPPR"],["ind_prs05032013","2013-03-07","in","Sun Pharma Advanced","SPARC"],
 ["ind_prs08062012","2012-06-18","out","Chemplast Sanmar","CHEMPLAST"],["ind_prs08062012","2012-06-18","in","Man Infra","MANINFRA"],
 ["ind_prs11072013","2013-07-17","out","Century Plyboards","CENTURYPLY"],["ind_prs11072013","2013-07-17","out","Jindal Poly","JINDALPOLY"],
 ["ind_prs11072013","2013-07-17","in","20 Microns","20MICRONS"],["ind_prs11072013","2013-07-17","in","Infinite","INFINITE"],
 ["ind_prs25042014","2014-05-12","out","Wyeth","WYETH"],["ind_prs25042014","2014-05-12","in","Marico","MARICO"],
 ["ind_prs18062014","2014-06-30","out","Mahindra Ugine","MAHINDUGIN"],["ind_prs18062014","2014-06-30","in","Rain","RAIN"],
 ["ind_prs18072014","2014-07-28","out","Man Industries","MANINDS"],["ind_prs18072014","2014-07-28","in","Castrol","CASTROLIND"],
 ["ind_prs16052011","2011-05-18","out","Binani Cement","BINANICEM"],["ind_prs16052011","2011-05-18","in","IL&FS Engineering","IL&FSENGG"],
 ["ind_prs12042010","2010-04-15","out","Zee News","ZEENEWS"],["ind_prs12042010","2010-04-15","out","Kirloskar Oil Engines","KIRLOSOIL"],
 ["ind_prs12042010","2010-04-15","in","Adani Power","ADANIPOWER"],["ind_prs12042010","2010-04-15","in","Oil India","OIL"],
 ["ind_prs20052010","2010-05-26","out","Grasim","GRASIM"],["ind_prs20052010","2010-05-26","in","JSW Energy","JSWENERGY"],
 # ind_prs02032012 (one CNX 500 change w.e.f. 7 Mar 2012) is no longer served. Inferred: Provogue's symbol was suspended and relisted that week and it has no other exit; Jindal Saw has no other re-entry.
 ["ind_prs02032012*","2012-03-07","out","Provogue (inferred)","PROVOGUE"],["ind_prs02032012*","2012-03-07","in","Jindal Saw (inferred)","JINDALSAW"]]
ev = [e for e in ev if "2007-01-02" < e[1] < "2015-01-01"]
bad = []
for e in ev:
    on = D(e[1]) - dt.timedelta(days=1)
    if not e[4] and e[0]=='ind_prs26022008' and e[3].startswith('Bajaj Auto'): e[4]='BAJAJAUTO'
    if not e[4]:
        c = HAND.get(e[3]) or sorted((mp.strict.get(mp.norm2(e[3])) or mp.loose.get(mp.norm(e[3])) or {}), key=lambda s: -traded(s, on))
        c = [c] if isinstance(c, str) else c
        ok = [s for s in c if traded(s, on)]
        if len(ok) != 1: bad.append((e[0], e[1], e[2], e[3], c, ok))
        e[4] = (ok or c or ["?"])[0]
    e.append(syms.canonical(e[4], on))
    if not traded(e[4], on): bad.append(("NOTTRADED", *e))
# state on 2015-01-01
iv = list(csv.DictReader(open(os.path.join(BUILD, "pit", "broad", "intervals", "NIFTY500.csv"))))
spells = [[syms.canonical(r["symbol_at_entry"], D(r["start"])), D(r["start"]), D(r["end"]) if r["end"] else None, "pit", "pit", r["symbol_at_entry"]] for r in iv if "DUMMY" not in r["symbol_at_entry"]]
j1 = D("2015-01-01"); cur = {s[0]: s for s in spells if s[1] == j1}
print("state 2015-01-01:", len(cur))
by = defaultdict(list)
for e in ev: by[e[1]].append(e)
err = []; counts = {}
for when in sorted(by, reverse=True):
    w = D(when); ins = {e[5]: e for e in by[when] if e[2] == "in"}; outs = {e[5]: e for e in by[when] if e[2] == "out"}
    for c in set(ins) & set(outs): del ins[c], outs[c]
    for c, e in ins.items():
        if c not in cur: err.append((when, "IN but not member after", e)); continue
        cur[c][1] = w; cur[c][3] = e[0]; cur.pop(c)
    for c, e in outs.items():
        if c in cur: err.append((when, "OUT but still member after", e)); continue
        s = [c, D("2007-01-01"), w, "start", e[0], e[4]]; spells.append(s); cur[c] = s
    counts[when] = len(cur)
if __name__ == "__main__":
    for c in list(cur.values()):
        c[1] = D("2007-01-01") if c[1] == j1 or c[1] == D("2007-01-01") else c[1]
    print("members on 2007-01-01:", len(cur)); print("bad names", len(bad)); [print("  ", b) for b in bad]
    print("errors", len(err)); [print("  ", e) for e in err]
    print({k: v for k, v in counts.items() if v != 500})
    with open(os.path.join(BUILD, "nifty500_members.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["symbol", "from", "to", "added_by", "removed_by"])
        for s in sorted(spells, key=lambda s: (s[0], s[1])): w.writerow([s[0], s[1], s[2] or "", s[3], s[4]])
