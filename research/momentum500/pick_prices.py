"""The unadjusted price of each pick on each swap day, for buying whole shares. Writes DATA/saved/raw30.json."""
import zipfile, io, csv, json, os
from paths import BUILD, SAVED
from sim import DAYS, NAMES, LAST, first_on
from study import J, top
REN=list(csv.reader(open(os.path.join(BUILD,"pit","symbol_renames.csv"))))[1:]
def raw_all(day):
    z=zipfile.ZipFile(os.path.join(BUILD,"nse","bhav",str(day.year),f"{day:%Y%m%d}.csv.zip")); rows=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]),"utf8",errors="replace"))); o={}
    for r in rows:
        r={(k or "").strip():(v or "").strip() for k,v in r.items()}
        s=r.get("TckrSymb") or r.get("SYMBOL"); e=r.get("SctySrs") or r.get("SERIES"); c=r.get("ClsPric") or r.get("CLOSE"); n=r.get("ISIN","")
        if e in ("EQ","BE","BZ","SM","ST") : 
            if s not in o or e=="EQ": o[s]=(float(c),n)
    return o
if __name__=="__main__":
    need={}
    for y in range(2007,2027):
        for m in range(1,13):
            i=first_on(J(y,m)); j=top(J(y,m))[0][0]; need.setdefault(i,set()).add(j)
    out={}; miss=[]; old={}
    for r in REN:
        old.setdefault(r[1],set()).add(r[0]); old.setdefault(r[0],set()).add(r[1])
    for i,js in need.items():
        R=raw_all(DAYS[i])
        for j in js:
            c=[NAMES[j]]; seen=set(c)
            while c:
                x=c.pop()
                if x in R: break
                for q in old.get(x,()):
                    if q not in seen: seen.add(q); c.append(q)
            else: x=None
            if x is None: miss.append((str(DAYS[i]),NAMES[j])); continue
            out[f"{i}_{j}"]=R[x][0]; f=R[x][0]/LAST[i,j]
            if f<.999: miss.append(("low",str(DAYS[i]),NAMES[j],R[x][0],float(LAST[i,j])))
    os.makedirs(SAVED,exist_ok=True); json.dump(out,open(os.path.join(SAVED,"raw30.json"),"w")); print(len(out),"missing",miss)
