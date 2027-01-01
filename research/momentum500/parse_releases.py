"""Extract CNX 500 / S&P CNX 500 exclusions and inclusions from the 2006-09..2015-04 releases."""
import os, re, json
from paths import BUILD, nse_build
nb = nse_build()
root = os.path.join(BUILD, "nse", "press")
ix = {r["file"][:-4]: r for r in json.load(open(os.path.join(root, "_index.json")))}
IS500 = re.compile(r"^(s\s*&\s*p\s+)?cnx\s*500\b(?!\s*(shariah|industry))", re.I)
IDX = re.compile(r"^\(?\s*(?:\d{1,2}|[a-zA-Z]|[ivx]+)?\s*[\).]?\s*((?:S\s*&\s*P\s+)?(?:CNX|NIFTY|Nifty|S&P|LIX|NI15|NV20)\b[^:]{0,70}?)\s*[:.]?\s*$")
ROW = re.compile(r"^\s*(\d{1,3})\s*[\.\)]?\s+(\S.*?)\s*$")
out = []
for rid in sorted((f[:-4] for f in os.listdir(root) if f.endswith(".txt") and f[:-4] in ix and "2006-09" <= ix[f[:-4]]["date"][:7] <= "2015-04"), key=lambda x: ix[x]["date"]):
    text = open(f"{root}/{rid}.txt", encoding="utf8", errors="replace").read()
    if "500" not in text: continue
    when = nb.effective_date(ix[rid]["title"], text)
    cur = mode = None; n = 0; expect = 0
    for line in text.replace("\f", "\n").splitlines():
        s = " ".join(line.split()); low = s.lower()
        if not s: continue
        m = IDX.match(s)
        if m and "following" not in low and len(s) < 90 and not re.search(r"\b(ltd|limited)\b", low):
            cur = bool(IS500.match(m.group(1).strip())); mode = None; continue
        if not cur: continue
        if re.search(r"follo|being|f ll", low) and re.search(r"excl|incl|xcl|ncl|\bi b i|l d d", low):
            mode = "out" if re.search(r"exclu|xclu|excl", low) else "in" if re.search(r"inclu|incl", low) else "??"
            m2 = nb.DATE.search(s); w2 = nb.parse_date(m2) if m2 else None
            cw = w2 or when; expect = 1; continue
        if re.match(r"^(note|place|the above|about|date\b)", low): mode = None; continue
        if mode:
            r = ROW.match(line)
            if r:
                parts = re.split(r"\s{2,}", r.group(2)); sym = parts[-1] if len(parts) > 1 and nb.SYM.match(parts[-1]) else ""
                num = int(r.group(1)); flag = "" if num == expect else f"SEQ{num}!={expect}"; expect = num + 1
                out.append([rid, ix[rid]["date"], str(cw), mode, " ".join(parts[0].split()), sym, flag]); n += 1
            elif not re.search(r"sr\.?|company|^no\.?$|^page|iisl", low):
                out.append([rid, ix[rid]["date"], str(cw), mode + "?", s, "", "UNNUMBERED"])
json.dump(out, open(os.path.join(BUILD, "events.json"), "w"), indent=0)
from collections import Counter, OrderedDict
g = OrderedDict()
for r in out: g.setdefault((r[0], r[2]), Counter())[r[3]] += 1
for k, v in g.items(): print(k, dict(v))
print("no symbol:", sum(1 for r in out if not r[5] and r[3] in("in","out")), "of", len(out))
for r in out:
    if r[6]: print(r)
