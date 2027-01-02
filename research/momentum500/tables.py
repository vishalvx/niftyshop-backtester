#!/usr/bin/env python3
"""Write the tables of reports/momentum-nifty500-findings.md from DATA/out (see study.py).

Each table sits between <!-- table:NAME --> and <!-- /table:NAME -->. Never edit one by hand.
Usage: tables.py          rewrite the tables in the report
       tables.py --check  exit 1 if a table in the report differs from the results
"""
import json, os, re, sys
import numpy as np
from paths import REPO, OUT
import sim
from sim import D, TRI, DAYS, ND, first_on, maxdd

REPORT = os.path.join(REPO, "reports", "momentum-nifty500-findings.md")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

def load(name): return json.load(open(os.path.join(OUT, name + ".json")))

def money(v):
    v = max(v, 0)  # a flat sale fee can take an almost empty account a few rupees below zero
    if v >= 1e7: return f"₹{v/1e7:.2f} crore"
    if v >= 1e5: return f"₹{v/1e5:.2f} lakh"
    return f"₹{v:,.0f}"

def pct(v): return f"{v*100:.1f}%"
def med(x): return float(np.median(x))
def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])

# ---------- the plan: one stock
def plan_summary():
    Y, W, rows = load("yr"), load("walk"), []
    for y in (2007, 2015, 2022):
        for label, runs in (("Once a year", [Y[f"{y}_{m}"] for m in range(1, 13)]), ("Every six months", [W[f"12_{y}_{m}"] for m in range(1, 7)])):
            e = [r["end"] for r in runs]
            rows.append([y, label, money(e[0]), money(med(e)), money(min(e)), money(max(e)), f"{sum(v < 1e5 for v in e)} of {len(e)}",
                         f"{sum(r['end'] > r['inet'] for r in runs)} of {len(e)}", money(runs[0]["inet"])])
    return table(["From", "Swap", "January start", "Middle start month", "Worst", "Best", "Start months that lost money", "Beat the index", "Index, January start"], rows)

def plan_by_month():
    Y, W = load("yr"), load("walk")
    rows = []
    for m in range(1, 13):
        six = W[f"12_2007_{(m-1) % 6 + 1}"]
        rows.append([MONTHS[m-1], money(Y[f"2007_{m}"]["end"]), money(six["end"]) if m <= 6 else f"as {MONTHS[m-7]}", money(Y[f"2007_{m}"]["inet"])])
    return table(["First buy, 2007", "Swapped once a year", "Every six months (this month and six later)", "Nifty 500"], rows)

def plan_thirty_thousand():
    R = load("r30"); rows = []
    for label, a, b in [(f"{y} to {y+4}", f"roll_6_{y}", f"roll_12_{y}") for y in range(2007, 2023)] + [("**2007 to 2026**", "6_2007_1", "12_2007_1")]:
        rows.append([label, money(R[a]["end"]), money(R[b]["end"]), money(R[a]["inet"])])
    return table(["January to December", "Every six months", "Once a year", "Nifty 500"], rows)

def plan_thirty_thousand_summary():
    R = load("r30"); rows = []
    for label, g in (("Every six months", 6), ("Once a year", 12)):
        q = [R[f"roll_{g}_{y}"] for y in range(2007, 2023)]; e = [r["end"] for r in q]
        rows.append([label, money(med(e)), money(min(e)), money(max(e)), sum(v < 30000 for v in e), sum(r["end"] > r["inet"] for r in q)])
    q = [R[f"roll_6_{y}"]["inet"] for y in range(2007, 2023)]
    rows.append(["Nifty 500", money(med(q)), money(min(q)), money(max(q)), sum(v < 30000 for v in q), ""])
    return table(["Over the 16 five-year periods", "Middle", "Worst", "Best", "Periods that lost money", "Periods ahead of the index"], rows)

def changes():
    R = {(r["id"], r["y0"]): r for r in load("results")}; rows = []
    for (id, y), r in R.items():
        if y != 2007: continue
        s = R[id, 2015]
        rows.append([r["label"], money(r["gross"]), money(r["net"]), pct(r["dd"]), money(s["gross"]), money(s["net"])])
    a, b = R["base", 2007], R["base", 2015]
    rows.append(["*Nifty 500 total return index*", money(a["index"]), money(a["index_net"]), pct(a["index_dd"]), money(b["index"]), money(b["index_net"])])
    return table(["One change from the base rule", "2007: before costs", "2007: after costs and tax", "2007: largest fall", "2015: before costs", "2015: after costs and tax"], rows)

# ---------- side test: 30 stocks
RULE_TEXT = {"X1": "Yearly, sell what left the top 30", "X2": "Yearly, sell below rank 60", "X3": "Half-yearly, sell what left the top 30",
    "X4": "Half-yearly, sell below rank 60", "X5": "Quarterly, sell below rank 60", "X6": "Monthly, sell below rank 60",
    "X7": "X4, never trimming what is kept", "X8": "X4 with a 25% stop-loss", "X9": "X4, all cash when the index is under its 200-day average",
    "N1": "X4, ranked leaving out the last month", "N2": "X4, ranked on rise divided by price swing", "N3": "X4, only the 200 most traded",
    "N4": "X4, ranked on the average of the 6 and 12 month ranks"}

def rules():
    R = load("exits"); rows = []
    for k, text in RULE_TEXT.items():
        q = [r for r in R if r["rule"] == k and r["y0"] == 2007]; s = [r for r in R if r["rule"] == k and r["y0"] == 2015]
        rows.append([k, text, pct(med([r["nc"] for r in q])), f"{pct(min(r['nc'] for r in q))} to {pct(max(r['nc'] for r in q))}",
                     f"{sum(r['nc'] > r['ic'] for r in q)} of {len(q)}", pct(med([r["dd"] for r in q])), pct(med([r["nc"] for r in s]))])
    W = load("walk")
    def grown(y, m, key="end"): return sim.cagr(W[f"30_{y}_{m}"][key], first_on(D(f"{y}-{m:02d}-01")))
    nc = [grown(2007, m) for m in range(1, 7)]
    rows.append(["later", "Half-yearly, 6-month rise, sell below rank 60", pct(med(nc)), f"{pct(min(nc))} to {pct(max(nc))}",
                 f"{sum(grown(2007, m) > grown(2007, m, 'inet') for m in range(1, 7))} of 6", pct(med([W[f"30_2007_{m}"]["dd"] for m in range(1, 7)])), pct(med([grown(2015, m) for m in range(1, 7)]))])
    rows.append(["", "*Nifty 500 total return index*", pct(med([r["ic"] for r in R if r["y0"] == 2007])), "", "", pct(maxdd(TRI[first_on(D("2007-01-01")):])[0]), pct(med([r["ic"] for r in R if r["y0"] == 2015]))])
    return table(["Rule", "What it does", "2007: growth a year, middle start", "Range across start months", "Start months ahead of index", "Largest fall", "2015: growth a year"], rows)

def steady():
    W = load("walk"); rows = []
    for m in range(1, 7):
        rows.append([f"{MONTHS[m-1]} and {MONTHS[m+5]}"] + [money(W[f"30_{y}_{m}"][k]) for y in (2007, 2015, 2022) for k in ("end", "inet")])
    rows.append(["**Middle**"] + [money(med([W[f"30_{y}_{m}"][k] for m in range(1, 7)])) for y in (2007, 2015, 2022) for k in ("end", "inet")])
    rows.append(["**Largest fall, middle**"] + [x for y in (2007, 2015, 2022) for x in (pct(med([W[f"30_{y}_{m}"]["dd"] for m in range(1, 7)])), "")])
    return table(["Swap months", "From 2007", "Index", "From 2015", "Index", "From 2022", "Index"], rows)

def first_n():
    rows = []
    for name, label in (("pick_12_12", "1 year, once a year"), ("pick_12_6", "1 year, every 6 months"), ("pick_6_6", "6 months, every 6 months")):
        R = load(name)
        for n in (1, 5, 10, 30):
            q = [r for r in R if r["n"] == n and r["y0"] == 2007]; s = [r for r in R if r["n"] == n and r["y0"] == 2015]
            rows.append([label, n, money(med([r["end"] for r in q])), money(min(r["end"] for r in q)), money(max(r["end"] for r in q)),
                         f"{sum(r['end'] < 1e5 for r in q)} of {len(q)}", f"{sum(r['nc'] > r['ic'] for r in q)} of {len(q)}",
                         money(med([r["iend"] for r in q])), money(med([r["end"] for r in s])), money(med([r["iend"] for r in s]))])
    return table(["List and swap", "Stocks", "2007: middle", "2007: worst", "2007: best", "Lost money", "Beat the index", "2007: index", "2015: middle", "2015: index"], rows)

# ---------- against real funds
FUNDS = {148703: "UTI Nifty 200 Momentum 30 index fund", 152875: "Motilal Oswal Nifty 500 Momentum 50 index fund"}

def real_funds():
    R = load("real"); rows = []
    for c, name in FUNDS.items():
        q = [r for r in R if r["c"] == c]; starts = sorted({(r["y"], r["m"]) for r in q})
        span = f"{MONTHS[starts[0][1]-1]} {starts[0][0]} to {MONTHS[starts[-1][1]-1]} {starts[-1][0]}"
        one = [r for r in q if r["r"] == "N2"]
        add = lambda who, values, growth: rows.append([name, span, who, money(med(values)), pct(med(growth)), f"{money(min(values))} to {money(max(values))}"])
        add("The momentum fund", [r["fund"] for r in one], [r["fc"] for r in one])
        add("Motilal Oswal Nifty 500 index fund", [r["plain"] for r in one], [r["pc"] for r in one])
        for k in ("N2", "X4", "C1", "N4"):
            x = [r for r in q if r["r"] == k]
            add(f"30 stocks, rule {k} (back-test)", [r["mine"] for r in x], [r["mc"] for r in x])
    return table(["Compared with", "Bought from", "What", "₹1 lakh became, middle", "Growth a year", "Range across six start months"], rows)

def launch():
    idx = {"Nifty200 Momentum 30": ("NIFTY200_MOMENTUM_30", "2020-08-25"), "Nifty500 Momentum 50": ("NIFTY500_MOMENTUM_50", "2024-06-04")}
    rows = []
    for name, (f, day) in idx.items():
        S = sim.idx(f, "TRI"); s, l, e = first_on(D("2007-01-01")), first_on(D(day)), ND-1
        grow = lambda X, a, b: (X[b] / X[a]) ** (365.25 / (DAYS[b] - DAYS[a]).days) - 1
        for label, a, b in ((f"Before launch, 2007 to {day}", s, l), (f"After launch, {day} to 2026", l, e)):
            m, n = grow(S, a, b), grow(TRI, a, b)
            rows.append([name, label, pct(m), pct(n), f"{(m-n)*100:+.1f} points"])
    return table(["Index", "Period", "Momentum index, a year", "Nifty 500, a year", "Lead"], rows)

TABLES = {f.__name__: f for f in (plan_summary, plan_by_month, plan_thirty_thousand, plan_thirty_thousand_summary, changes, rules, steady, first_n, real_funds, launch)}

def render(text):
    seen = []
    def fill(m):
        seen.append(m.group(1))
        return f"<!-- table:{m.group(1)} -->\n{TABLES[m.group(1)]()}\n<!-- /table:{m.group(1)} -->"
    out = re.sub(r"<!-- table:(\w+) -->.*?<!-- /table:\1 -->", fill, text, flags=re.S)
    if sorted(seen) != sorted(TABLES): sys.exit(f"tables: the report holds {seen}, expected each of {list(TABLES)} once")
    return out

if __name__ == "__main__":
    old = open(REPORT, encoding="utf-8").read(); new = render(old)
    if "--check" in sys.argv:
        print("tables: match" if new == old else "tables: the report differs from the results"); sys.exit(new != old)
    open(REPORT, "w", encoding="utf-8").write(new); print("tables: written")
