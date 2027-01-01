# Nifty 500 momentum study

Scripts and the dated member list behind [reports/momentum-nifty500-findings.md](../../reports/momentum-nifty500-findings.md). Python 3 with NumPy.

## Rebuild the tables

```bash
python3 research/momentum500/study.py          # every simulation, about 20 seconds on 4 cores, about 2 GB of memory
python3 research/momentum500/tables.py         # writes the tables into the report
python3 research/momentum500/tables.py --check # or: fail if the report differs from the results
```

The inputs hold prices, so they are not in the repository. Put them in `.research-data/momentum500/` (gitignored), or point `MOMENTUM500_DATA` at another folder:

| Path | What it is |
|---|---|
| `panel.npz` | Day by symbol arrays from December 2005 to December 2026: `days`, `names`, open `O`, close `C`, volume `V` (all adjusted for corporate actions) and dividends `DV` |
| `turnover.npz` | `TN`, traded value per day, on the same grid |
| `indices/` | `NIFTY_500_TRI.json`, `NIFTY_500_PRI.json`, `NIFTY200_MOMENTUM_30_TRI.json`, `NIFTY500_MOMENTUM_50_TRI.json`, in the format `research/py/fetch_tri.py` writes |
| `saved/raw30.json` | The unadjusted price of each pick on each swap day, used for whole shares |
| `saved/real.json` | For each real fund window: what the fund and the plain Nifty 500 fund returned, from their published net asset values |

The fund figures are the recorded ones: the scripts recompute the back-test beside them, not the funds.

## Rebuild the inputs

**These steps have not been rerun in this form.** They are the study's own scripts with their paths changed, and the raw files they read were not kept. NSE's website terms bar scripted collection of its data, and this study adds no download of its own.

They read `build/` inside the data folder:

* `build/nse/`: bhavcopies from December 2005, corporate actions, NSE Indices press releases and symbol lists, laid out as `research/py/nse_fetch.py` stores them. That script starts at January 2006.
* `build/pit/`: a copy of [marketcalls/india-index-pit-universe](https://github.com/marketcalls/india-index-pit-universe) (MIT licence), which gives the members from 2015.

Run each from the repository root as `python3 research/momentum500/NAME.py`:

1. Member list: `parse_releases`, `months_traded`, `members`. It writes `build/nifty500_members.csv`, to compare with the committed list. `company_names` on its own lists the company names that still need a symbol.
2. Price panel: `prices`, `panel`, `splits` (early splits that NSE's records miss), `turnover`.
3. Unadjusted pick prices: `pick_prices`.

## The member list

`nifty500_members.csv` has one row per spell of membership: `from` is the first day in the index and `to` the first day out. From 2015 it is the marketcalls list. For 2007 to 2014 it was built by walking back from 1 January 2015, undoing each change in NSE's press releases. Hand decisions are in `hand_names.json` (release names matched to symbols), `extra_renames.json` (renames NSE's rename file lacks) and `members.py` (release dates and rows). Do not edit the CSV by hand.

`nifty50_members.csv` is the repository's Nifty 50 list carried back to 2007, used by the "Nifty 50 stocks only" change.

### Known gaps

* NSE's site served no periodic release for early 2008. About 5 to 10 names may be wrong in January 2007 and January 2008.
* The list holds 499 names from January to 28 November 2007 and 501 from April 2016 to August 2024, where 500 are expected.
* The release for the change of 7 March 2012 is no longer served. Provogue leaving and Jindal Saw entering is inferred.
* The years from 2015 rest on a third-party list. In October 2026 its names were compared with the holdings of a Nifty 500 index fund: all 500 matched, and the list had one extra company, just demerged.
