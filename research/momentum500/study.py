#!/usr/bin/env python3
"""Rerun every simulation behind reports/momentum-nifty500-findings.md from the saved panel.

Reads DATA/panel.npz, turnover.npz, indices/ and saved/ (see README.md); writes DATA/out/*.json.
Usage: study.py [changes|walk|yearly|thirty_thousand|rules|first_n|real ...]   (no argument = all)
"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np
from paths import SAVED, OUT
import sim
from sim import D, DAYS, NAMES, ND, LAST, DV, FMV, SLIP, Tax, charge, plus12, first_on, addm, rank, simulate, cagr, maxdd, index_after_tax

def J(y, m=1): return D(f"{y}-{m:02d}-01")
def saved(name): return json.load(open(os.path.join(SAVED, name + ".json")))
def dump(name, x): json.dump(x, open(os.path.join(OUT, name + ".json"), "w"))

@lru_cache(None)
def top(d, look=12): return rank(d, look=look)

def schedule(y0, months=(1,), step=1): return [J(y, m) for y in range(y0, 2027, step) for m in months]

# ---------- the 15 one-step changes
CHANGES = [("base", "Base: best stock of the year, swapped every January", {}),
    ("v01", "Buy the 2nd best", dict(k=2)), ("v02", "Buy the 3rd best", dict(k=3)), ("v03", "Hold the top 5", dict(n=5)),
    ("v04", "Hold the top 10", dict(n=10)), ("v05", "Hold the top 30", dict(n=30)), ("v06", "Rank on the last 6 months", dict(look=6)),
    ("v07", "Leave December out of the ranking", dict(skip=1)), ("v08", "Rank on rise divided by price swing", dict(score="vol")),
    ("v09", "Swap every 6 months", dict(months=(1, 7))), ("v10", "Hold for 2 years", dict(step=2)), ("v11", "Swap in April", dict(months=(4,))),
    ("v12", "Nifty 50 stocks only", dict(pool="n50")), ("v13", "200 most traded stocks only", dict(pool="liq200")),
    ("v14", "Stay in cash when the index is under its 200-day average", dict(flt=True)), ("v15", "Sell after a 25% loss", dict(stop=.25))]

def change(a):
    id, label, kw, y0 = a; kw = dict(kw); stop = kw.pop("stop", None)
    n_, k, months, step, flt = (kw.pop(x, d) for x, d in (("n", 1), ("k", 1), ("months", (1,)), ("step", 1), ("flt", False)))
    p = {}
    for d in schedule(y0, months, step):
        i = first_on(d)
        if flt and sim.PRI[i-1] < sim.SMA200[i-1]: p[i] = []; continue
        p[i] = [x[0] for x in rank(d, **kw)[k-1:k-1+n_]]
    g = simulate(p, stop=stop); n = simulate(p, net=True, stop=stop); i0 = g["i0"]
    r = dict(id=id, label=label, y0=y0, gross=g["end"], net=n["end"], gcagr=cagr(g["end"], i0), ncagr=cagr(n["end"], i0), dd=maxdd(g["eq"])[0],
             picks={str(DAYS[i]): [NAMES[j] for j in p[i]][:10] for i in sorted(p)})
    idx = 1e5 * sim.TRI[-1] / sim.TRI[i0]
    r.update(index=idx, index_net=index_after_tax(i0), index_ncagr=cagr(index_after_tax(i0), i0), index_dd=maxdd(sim.TRI[i0:])[0])
    return r

def changes():
    with ProcessPoolExecutor(4) as ex:
        dump("results", list(ex.map(change, [(a, b, c, y) for y in (2007, 2015) for a, b, c in CHANGES])))

# ---------- one stock every six months (walk) and once a year (yearly), part shares, Rs 1 lakh
def walk_one(a):
    key, look, y0, m0, n, keep = a
    p = {}; d = J(y0, m0); ds = []
    while d < J(2027):
        i = first_on(d); ds.append((i, d)); o = [x[0] for x in top(d, look)]
        # keep: a held stock stays while it ranks at or above this; freed places go to the best not held
        p[i] = o[:n] if not keep else (lambda held, o=o: (lambda k: k + [j for j in o if j not in k][:n - len(k)])([j for j in o[:keep] if j in held]))
        d = addm(d, 6)
    r = simulate(p, net=True); i0 = r["i0"]; eq = r["eq"]; rows = []
    for q, (i, d) in enumerate(ds):
        k = ds[q+1][0] if q+1 < len(ds) else ND-1
        row = dict(buy=str(DAYS[i]), sell=str(DAYS[k]), v0=float(1e5 if q == 0 else eq[i-i0]), v1=float(eq[k-i0] if q+1 < len(ds) else r["end"]))
        if n == 1:
            j = top(d, look)[0][0]
            row.update(stock=NAMES[j], chg=float((LAST[k, j] + np.nansum(DV[i+1:k+1, j])) / LAST[i, j] - 1))
        row["idx"] = float(sim.TRI[k] / sim.TRI[i] - 1)
        rows.append(row)
    out = dict(rows=rows, end=float(r["end"]), dd=maxdd(eq)[0], inet=index_after_tax(i0))
    return key, out

def walk():
    jobs = [(f"12_{y}_{m}", 12, y, m, 1, None) for y in (2007, 2015, 2022) for m in range(1, 7)]
    jobs += [(f"30_{y}_{m}", 6, y, m, 30, 60) for y in (2007, 2015, 2022) for m in range(1, 7)]
    with ProcessPoolExecutor(4) as ex: dump("walk", dict(ex.map(walk_one, jobs)))

def yearly_one(a):
    y0, m0 = a; p = {}; d = J(y0, m0); ds = []
    while d < J(2027): i = first_on(d); ds.append(i); p[i] = [top(d)[0][0]]; d = addm(d, 12)
    r = simulate(p, net=True); i0 = r["i0"]; rows = []
    for q, i in enumerate(ds):
        k = ds[q+1] if q+1 < len(ds) else ND-1; j = p[i][0]
        rows.append(dict(buy=str(DAYS[i]), stock=NAMES[j], chg=float((LAST[k, j] + np.nansum(DV[i+1:k+1, j])) / LAST[i, j] - 1),
                         v1=float(r["eq"][k-i0]) if q+1 < len(ds) else float(r["end"])))
    key = f"{y0}_{m0}"
    return key, dict(rows=rows, end=float(r["end"]), dd=maxdd(r["eq"])[0], inet=index_after_tax(i0))

def yearly():
    with ProcessPoolExecutor(4) as ex: dump("yr", dict(ex.map(yearly_one, [(y, m) for y in (2007, 2015, 2022) for m in range(1, 13)])))

# ---------- Rs 30,000 and whole shares, at the unadjusted price of each swap day
@lru_cache(None)
def unadjusted(): return {tuple(map(int, k.split("_"))): v for k, v in saved("raw30").items()}
S0 = 30000.0

def whole(gap, y0, m0, y1=2027, whole=True, start=S0):
    """One stock, all the money, gap months between swaps; ends at the last close before y1-m0, or on the last day."""
    d = J(y0, m0); e = J(y1, m0) if J(y1, m0) <= DAYS[-1] else None; end = first_on(e) if e else ND-1; sw = []
    while d < J(2027) and first_on(d) < end: sw.append(d); d = addm(d, gap)
    cash = start; tax = Tax(); j = None; lots = []; rows = []; low = start
    def sell(i):
        nonlocal cash, lots
        sh = sum(x[0] for x in lots); t = DAYS[i]; px = LAST[i, j] * (1 - SLIP); tot, ded = charge(t, sh * px, False, False); cash += sh * px - tot; val = sh * px
        for q, c, k in lots:
            pr = (val - ded) * q / sh; long = t > plus12(DAYS[k])
            if long and DAYS[k] < D("2018-02-01") and t >= D("2018-04-01") and np.isfinite(LAST[FMV, j]): c = max(c, min(LAST[FMV, j], pr / q))
            tax.sell(t, pr - c * q, long)
        lots = []
    def buy(i, n):
        nonlocal cash
        t = DAYS[i]; px = LAST[i, n] * (1 + SLIP); f = unadjusted()[(i, n)] / LAST[i, n] if whole else 1; r = charge(t, 1e6, True, False)[0] / 1e6
        k = cash / (px * f * (1 + r)); k = np.floor(k + 1e-9) if whole else k
        if k <= 0: return 0
        q = k * f; tot, ded = charge(t, q * px, True, False); cash -= q * px + tot; lots.append([q, (q * px + ded) / q, i]); return k
    ds = [first_on(x) for x in sw]
    for a, (x, i) in enumerate(zip(sw, ds)):
        n = top(x)[0][0]; kept = (n == j)
        if not kept:
            if j is not None: sell(i)
            cash -= tax.due(); j = n; k = buy(i, n)
        else:
            cash -= tax.due(); k = buy(i, n) if cash > 1 else 0
        nx = ds[a+1] if a+1 < len(ds) else end
        for z in range(i+1, nx+1):
            if DV[z, j]: cash += sum(x[0] for x in lots) * DV[z, j] * (1 - (.312 if DAYS[z] >= D("2020-04-01") else 0))
            w = cash + sum(x[0] for x in lots) * LAST[z, j]; low = min(low, w)
        rows.append(dict(buy=str(DAYS[i]), stock=NAMES[j], kept=kept, shares=float(k), chg=float((LAST[nx, j] + np.nansum(DV[i+1:nx+1, j])) / LAST[i, j] - 1), v=float(w)))
    sell(end); cash -= tax.due(); rows[-1]["v"] = cash
    return dict(end=float(cash), rows=rows, low=float(low), inet=index_after_tax(ds[0], end, s=start))

def whole_one(a):
    key, args = a
    return key, whole(*args)

def thirty_thousand():
    jobs = [(f"{g}_{y}_{m}", (g, y, m)) for y in (2007, 2022) for g in (6, 12) for m in range(1, g+1)]
    jobs += [(f"roll_{g}_{y}", (g, y, 1, y+5)) for y in range(2007, 2023) for g in (6, 12)]
    with ProcessPoolExecutor(4) as ex: dump("r30", dict(ex.map(whole_one, jobs)))

# ---------- side test: the 13 buy and sell rules for 30 stocks
def order(d, entry):
    if entry == "skip": r = rank(d, skip=1)
    elif entry == "steady": r = rank(d, score="vol")
    elif entry == "liq": r = rank(d, pool="liq200")
    elif entry == "mix":
        a = [x[0] for x in top(d)]; b = [x[0] for x in top(d, 6)]; pa = {j: k for k, j in enumerate(a)}; pb = {j: k for k, j in enumerate(b)}
        return sorted([j for j in a if j in pb], key=lambda j: (pa[j] + pb[j], pa[j]))
    else: r = top(d)
    return [x[0] for x in r]

# rule: months between swaps, last rank at which a held stock stays, extras
RULES = {"X1": (12, 30, {}), "X2": (12, 60, {}), "X3": (6, 30, {}), "X4": (6, 60, {}), "X5": (3, 60, {}), "X6": (1, 60, {}),
    "X7": (6, 60, dict(trim=False)), "X8": (6, 60, dict(stop=.25)), "X9": (6, 60, dict(flt=True)),
    "N1": (6, 60, dict(entry="skip")), "N2": (6, 60, dict(entry="steady")), "N3": (6, 60, dict(entry="liq")), "N4": (6, 60, dict(entry="mix")),
    "C1": (6, 60, dict(entry="steady", trim=False))}  # only in the fund comparison
N = 30

def build(y0, m0, step, keep, entry="base", flt=False):
    p = {}; d = J(y0, m0)
    while d < J(2027):
        i = first_on(d)
        if flt and sim.PRI[i-1] < sim.SMA200[i-1]: p[i] = []
        else:
            def f(held, o=order(d, entry)):
                k = [j for j in o[:keep] if j in held][:N]
                if keep <= N: return o[:N]
                new = [j for j in o if j not in held][:N - len(k)]
                return [j for j in o if j in set(k) | set(new)]
            p[i] = f
        d = addm(d, step)
    return p

def rule_one(a):
    r, y0, m0 = a; step, keep, kw = RULES[r]; kw = dict(kw); stop = kw.pop("stop", None); trim = kw.pop("trim", True)
    g = simulate(build(y0, m0, step, keep, **kw), stop=stop, trim=trim); n = simulate(build(y0, m0, step, keep, **kw), net=True, stop=stop, trim=trim); i0 = g["i0"]
    return dict(rule=r, y0=y0, m0=m0, gross=g["end"], net=n["end"], nc=cagr(n["end"], i0), dd=maxdd(n["eq"])[0],
                ic=cagr(index_after_tax(i0), i0), inet=index_after_tax(i0))

def rules():
    jobs = [(r, y, m) for r in RULES if r != "C1" for y in (2007, 2015) for m in range(1, RULES[r][0]+1)]
    with ProcessPoolExecutor(4) as ex: dump("exits", list(ex.map(rule_one, jobs)))

# ---------- side test: the first N of a list sorted by rise, no rank buffer
def first_one(a):
    look, step, n, y0, m0 = a; p = {}; d = J(y0, m0)
    while d < J(2027): p[first_on(d)] = [x[0] for x in top(d, look)[:n]]; d = addm(d, step)
    r = simulate(p, net=True); i0 = r["i0"]
    return dict(look=look, step=step, n=n, y0=y0, m0=m0, end=r["end"], nc=cagr(r["end"], i0), dd=maxdd(r["eq"])[0],
                ic=cagr(index_after_tax(i0), i0), iend=index_after_tax(i0))

def first_n():
    with ProcessPoolExecutor(4) as ex:
        for look, step in ((12, 12), (12, 6), (6, 6)):
            dump(f"pick_{look}_{step}", list(ex.map(first_one, [(look, step, n, y, m) for n in (1, 5, 10, 30) for y in (2007, 2015) for m in range(1, step+1)])))

# ---------- the rules on the dates of real funds. Fund values are the study's, from published NAVs.
def real_one(x):
    step, keep, kw = RULES[x["r"]]; kw = dict(kw); trim = kw.pop("trim", True)
    e0 = first_on(D("2026-12-24")); i0 = first_on(J(x["y"], x["m"]))
    p = {i: f for i, f in build(x["y"], x["m"], step, keep, **kw).items() if i <= e0}
    mine = simulate(p, end=e0, net=True, trim=trim)["end"]
    return {k: x[k] for k in ("c", "y", "m", "r", "fund", "fc", "plain", "pc")} | {"mine": mine, "mc": cagr(mine, i0, e0)}

def real():
    with ProcessPoolExecutor(4) as ex: dump("real", list(ex.map(real_one, saved("real"))))

PARTS = dict(changes=changes, walk=walk, yearly=yearly, thirty_thousand=thirty_thousand, rules=rules, first_n=first_n, real=real)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or PARTS:
        PARTS[name](); print("done", name, flush=True)
