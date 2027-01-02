"""The repository's symbol history plus the renames NSE's rename file lacks (same issuer ISIN or contiguous trading)."""
import json, os
from paths import HERE, REPO, nse_build
nb = nse_build()
Symbols = nb.Symbols  # prices.py replaces nb.Symbols with symbols() below

def symbols():
    ov = json.load(open(os.path.join(REPO, "research", "nse", "members_overrides.json")))
    have = {(a, b) for a, b, *_ in ov["symbol_changes"]}
    extra = json.load(open(os.path.join(HERE, "extra_renames.json")))
    ov["symbol_changes"] += [[a, b, w, "momentum study"] for a, b, w in extra if (a, b) not in have]
    return Symbols(ov)
