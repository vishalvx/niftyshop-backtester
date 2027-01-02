"""Early-2006/2007 splits and bonuses NSE's records feed misses. Ratio read from the opening price on the day; each is a clean ratio."""
import os, numpy as np
from paths import BUILD, DATA
Z=dict(np.load(os.path.join(BUILD,"panel_unsplit.npz"))); days=list(map(str,Z["days"])); nx={str(s):i for i,s in enumerate(Z["names"])}
FIX=[("COROMANDEL","2006-01-02",5),("GAEL","2006-01-06",5),("RADICO","2006-01-06",5),("AARTIIND","2006-01-13",2),("DABUR","2006-01-19",2),("MERCATOR","2006-02-02",2.5),("TORNTPHARM","2006-02-20",4),("CHEMPLAST","2006-03-08",10),("JUBLPHARMA","2006-03-17",5),("NOVAPETRO","2006-03-17",2),("MASTEK","2006-03-27",2),("IVRCLINFRA","2006-03-29",5),("THERMAX","2006-03-31",5),("KPIL","2006-04-13",2),("HLVLTD","2006-09-08",5),("NIRMA","2007-03-14",2)]
for s,d,f in FIX:
    i=next(k for k,x in enumerate(days) if x>=d); j=nx[s]; p=Z["C"][:i,j]; p=p[np.isfinite(p)][-1]; o=Z["O"][i,j]
    print(s,d,"open/prev x f =",round(float(o/p*f),3)); Z["C"][:i,j]/=f; Z["O"][:i,j]/=f; Z["DV"][:i,j]/=f
np.savez_compressed(os.path.join(DATA,"panel.npz"),**Z)
