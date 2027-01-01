"""Daily simulator of the study. Gross = dividends in, no costs, no tax. Net = costs and dated tax."""
import csv, json, os, datetime as dt, numpy as np
from paths import HERE, DATA
D = dt.date.fromisoformat
Z = np.load(os.path.join(DATA, "panel.npz")); DAYS = [D(str(x)) for x in Z["days"]]; NAMES = list(map(str, Z["names"])); NX = {s: i for i, s in enumerate(NAMES)}
C, DV = Z["C"], Z["DV"]; TN = np.load(os.path.join(DATA, "turnover.npz"))["TN"]; ND = len(DAYS)
# last price known on each day, and how many trading days old it is
LAST = C.copy(); AGE = np.where(np.isfinite(C), 0, 9999)
for i in range(1, ND):
    m = ~np.isfinite(C[i]); LAST[i, m] = LAST[i-1, m]; AGE[i, m] = AGE[i-1, m] + 1
LRET = np.vstack([np.full(C.shape[1], np.nan), np.diff(np.log(LAST), axis=0)])
def spells(path):
    o = []
    for r in csv.DictReader(open(path)):
        if r["symbol"] in NX: o.append((NX[r["symbol"]], D(r["from"]), D(r["to"]) if r["to"] else dt.date.max))
    return o
MEM = {"n500": spells(os.path.join(HERE, "nifty500_members.csv")), "n50": spells(os.path.join(HERE, "nifty50_members.csv"))}
def members(pool, i): return np.array(sorted({j for j, a, b in MEM[pool] if a <= DAYS[i] < b}))
def idx(name, kind):
    path = os.path.join(DATA, "indices", f"{name}_{kind}.json")
    k = "TotalReturnsIndex" if kind == "TRI" else None; r = json.load(open(path))
    if kind == "PRI": k = next(x for x in r[0] if x.upper().startswith("CLOSE"))
    def pd(s):
        for f in ("%d %b %Y", "%d-%b-%Y"):
            try: return dt.datetime.strptime(s, f).date()
            except ValueError: pass
    dk = next(x for x in r[0] if "date" in x.lower()); m = {pd(x[dk]): float(str(x[k]).replace(",", "")) for x in r}
    a = np.full(ND, np.nan); v = np.nan; ks = sorted(m); q = 0
    for i, d in enumerate(DAYS):
        while q < len(ks) and ks[q] <= d: v = m[ks[q]]; q += 1
        a[i] = v
    return a
TRI = idx("NIFTY_500", "TRI"); PRI = idx("NIFTY_500", "PRI")
SMA200 = np.array([PRI[i-199:i+1].mean() if i >= 199 else np.nan for i in range(ND)])
def first_on(d): return next(i for i, x in enumerate(DAYS) if x >= d)
def last_before(d): return first_on(d) - 1
def addm(d, k): m = d.year * 12 + d.month - 1 + k; return dt.date(m // 12, m % 12 + 1, 1)

def rank(month1, look=12, skip=0, score="ret", pool="n500", n=10**6):
    """Ranked list on the first trading day of the month starting month1: [(name index, rise)]."""
    i = first_on(month1); e = last_before(addm(month1, -skip)); s = last_before(addm(month1, -look)); m = members("n50" if pool == "n50" else "n500", i)
    if pool == "liq200":
        t = np.nanmean(np.where(np.isfinite(TN[i-63:i, :][:, m]), TN[i-63:i, :][:, m], 0), axis=0); m = m[np.argsort(-t, kind="stable")[:200]]
    ok = np.isfinite(C[i, m]) & (AGE[e, m] <= 10) & (AGE[s, m] <= 20) & np.isfinite(LAST[s, m]); m = m[ok]
    r = LAST[e, m] / LAST[s, m] - 1; k = r
    if score == "vol": k = r / (np.nanstd(LRET[s+1:e+1][:, m], axis=0, ddof=1) * np.sqrt(252))
    o = np.argsort(-k, kind="stable"); return [(int(m[x]), float(r[x])) for x in o[:n]]

# ---------- costs and tax: the repository's tables (internal/costs/rates.go, tax.go), re-typed
def statutory(t):
    stt = .00125 if t < D("2012-07-01") else .001
    ex = (3.25e-5 if t < D("2021-01-01") else 3.45e-5 if t < D("2023-04-01") else 3.35e-5 if t < D("2024-04-01") else 3.32e-5 if t < D("2024-10-01") else 3.07e-5 if t < D("2026-03-01") else 3.07e-5)
    sebi = 2e-6 if t < D("2017-01-01") else 1.5e-6 if t < D("2019-04-01") else 1e-6
    stamp = 1e-4 if t < D("2020-07-01") else 1.5e-4
    gst = (.1236 if t < D("2009-02-24") else .103 if t < D("2012-04-01") else .1236 if t < D("2015-06-01") else .14 if t < D("2015-11-15") else .145 if t < D("2016-06-01") else .15 if t < D("2017-07-01") else .18)
    return stt, ex, sebi, stamp, gst
BRK, SLIP = .0010, .0025
def charge(t, v, buy, free):
    if free or v <= 0: return 0.0, 0.0
    stt, ex, sebi, stamp, gst = statutory(t); f = v * (BRK + ex + sebi) * (1 + gst) + (v * stamp if buy else 15.0)
    return f + v * stt, f   # total, deductible
def rates(t, today=False):
    if today or t >= D("2024-07-23"): return .20 * 1.04, .125 * 1.04, 125000
    if t >= D("2018-04-01"): return .15 * 1.04, .10 * 1.04, 100000
    return (.10 if t < D("2008-04-01") else .15) * 1.03, None, 0
def fy(t): return t.year + (t.month >= 4)
class Tax:
    def __init__(s, today=False, allshort=False): s.today, s.allshort, s.y, s.sales, s.paid, s.cst, s.clt, s.total, s.log = today, allshort, None, [], 0.0, [], [], 0.0, []
    def _calc(s, commit=False):
        st, lt, ex = {}, {}, 0
        for g, long, t in s.sales:
            a, b, e = rates(t, s.today)
            if long:
                if b is None: continue
                lt[b] = lt.get(b, 0) + g; ex = max(ex, e)
            else: st[a] = st.get(a, 0) + g
        def loss(b):
            x = sum(-v for v in b.values() if v < 0)
            for k in b: b[k] = max(b[k], 0)
            return x
        def absorb(b, x):
            for k in sorted(b, reverse=True):
                u = min(b[k], x); b[k] -= u; x -= u
            return x
        sl = absorb(st, loss(st)); ll = absorb(lt, loss(lt)); sl = absorb(lt, sl); cs, cl = [], []
        for y, x in s.cst:
            if s.y - y <= 8:
                x = absorb(lt, absorb(st, x))
                if x > 0: cs.append((y, x))
        for y, x in s.clt:
            if s.y - y <= 8:
                x = absorb(lt, x)
                if x > 0: cl.append((y, x))
        if commit: s.cst = cs + ([(s.y, sl)] if sl > 0 else []); s.clt = cl + ([(s.y, ll)] if ll > 0 else [])
        tax = sum(k * v for k, v in st.items())
        for k in sorted(lt, reverse=True): c = min(ex, lt[k]); ex -= c; tax += k * (lt[k] - c)
        return tax
    def sell(s, t, gain, long):
        if s.y is not None and fy(t) != s.y: s._calc(True); s.sales, s.paid = [], 0.0
        s.y = fy(t); s.sales.append((gain, long and not s.allshort, t)); s.log.append((t, gain, long))
    def due(s):
        if s.y is None: return 0.0
        x = s._calc(); d = x - s.paid; s.paid = x; s.total += d; return d
FMV = first_on(D("2018-01-31"))
def plus12(d):
    try: return d.replace(year=d.year + 1)
    except ValueError: return dt.date(d.year + 1, 3, 1)

def simulate(picks, end=ND-1, net=False, stop=None, start_cash=1e5, today=False, allshort=False, trim=True):
    """picks: {day index: [name indexes]} ([] = cash). Equal money at each swap; only the differences are traded."""
    cash, lots, tax = start_cash, {}, Tax(today, allshort); free = not net; eq = np.full(ND, np.nan); trades = []; pend = {}
    def sell(i, j, sh):
        nonlocal cash
        t = DAYS[i]; px = LAST[i, j] * (1 if free else 1 - SLIP); tot, ded = charge(t, sh * px, False, free); cash += sh * px - tot; left = sh; val = sh * px
        while left > 1e-12 and lots[j]:
            L = lots[j][0]; q = min(L[0], left); cost = L[1] * q; pr = (val - ded) * q / sh; long = t > plus12(DAYS[L[2]])
            if not today and long and DAYS[L[2]] < D("2018-02-01") and t >= D("2018-04-01") and np.isfinite(LAST[FMV, j]): cost = max(cost, min(LAST[FMV, j] * q, pr))
            if net: tax.sell(t, pr - cost, long)
            trades.append((NAMES[j], DAYS[L[2]], t, L[3], LAST[i, j], long)); L[0] -= q; left -= q
            if L[0] <= 1e-12 * max(1, q): lots[j].pop(0)
        if not lots[j]: del lots[j]
    def buy(i, j, money):
        nonlocal cash
        t = DAYS[i]; px = LAST[i, j] * (1 if free else 1 + SLIP); tot, _ = charge(t, 1e6, True, free); val = money / (1 + tot / 1e6); tot, ded = charge(t, val, True, free)
        q = val / px; cash -= val + tot; lots.setdefault(j, []).append([q, (val + ded) / q, i, LAST[i, j]])
    i0 = min(picks)
    for i in range(i0, end + 1):
        for j, L in list(lots.items()):
            if DV[i, j]:
                inc = sum(x[0] for x in L if x[2] < i) * DV[i, j]; cash += inc * (1 - (.312 if net and (today or DAYS[i] >= D("2020-04-01")) else 0))
        if stop:
            for j in list(pend):
                if j in lots and i not in picks: sell(i, j, sum(x[0] for x in lots[j])); cash -= tax.due() if net else 0
            pend = {j: 1 for j, L in lots.items() if LAST[i, j] <= L[0][3] * (1 - stop)}
        if i in picks:
            tg = picks[i](set(lots)) if callable(picks[i]) else picks[i]
            if not trim and tg:
                new = [j for j in tg if j not in lots]
            for j in [j for j in lots if j not in tg]: sell(i, j, sum(x[0] for x in lots[j]))
            if net: cash -= tax.due()
            if tg and not trim:
                c0 = cash
                for j in new: buy(i, j, c0 / len(new))
            elif tg:
                val = {j: sum(x[0] for x in lots.get(j, [])) * LAST[i, j] for j in tg}; w = (cash + sum(val.values())) / len(tg)
                if len(tg) > 1:
                    for j in tg:
                        if val[j] > w * 1.001: sell(i, j, (val[j] - w) / LAST[i, j]); val[j] = w
                    if net: cash -= tax.due()
                need = {j: max(0, w - val[j]) for j in tg}; s = sum(need.values())
                if s > 1e-6 and cash > 0:
                    c0 = cash
                    if len(tg) > 1 or not val[tg[0]]:
                        for j in tg:
                            if need[j] > 0: buy(i, j, c0 * need[j] / s)
                    elif val[tg[0]] and cash > 1: buy(i, tg[0], cash)
        eq[i] = cash + sum(sum(x[0] for x in L) * LAST[i, j] for j, L in lots.items())
    for j in list(lots): sell(end, j, sum(x[0] for x in lots[j]))
    if net: cash -= tax.due()
    return {"end": cash, "eq": eq[i0:end+1], "i0": i0, "trades": trades, "tax": tax.total, "taxlog": tax.log}
def cagr(v, i0, end=ND-1, s=1e5): y = (DAYS[end] - DAYS[i0]).days / 365.25; return (v / s) ** (1 / y) - 1 if v > 0 else -1
def maxdd(eq):
    pk = np.maximum.accumulate(eq); dd = eq / pk - 1; k = int(dd.argmin()); return float(dd[k]), int(eq[:k+1].argmax()), k
def index_after_tax(i0, end=ND-1, fee=.002, s=1e5):
    y = (DAYS[end] - DAYS[i0]).days / 365.25; v = s * TRI[end] / TRI[i0] * (1 - fee) ** y; c = s
    if DAYS[i0] < D("2018-02-01"): c = max(s, min(v, s * TRI[FMV] / TRI[i0]))
    return v - max(0, v - c - 125000) * .13
