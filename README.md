# StrategyX

Backtests of rule-based strategies for Indian stocks, each compared with its benchmark. It covers the **NiftyShop** mean-reversion rules and several momentum rules.

## Which strategies beat their benchmark

"Beat" means ahead of the benchmark after costs and tax in more than half of the start dates tested. These are back-tests, none has been traded, and **none is kept as a live rule**: beating an index here is not a reason to use a rule.

| Strategies tested | Benchmark | Beat it | Did not beat it |
| :--- | :--- | :--- | :--- |
| [NiftyShop mean reversion, Nifty 50](reports/long-run-findings.md): 6 variants, 5-year periods | Nifty 50 total return | None | All 6 (best: 24.5% of periods) |
| [Momentum rotation, Nifty 50](reports/momentum-nifty50-findings.md): 8 variants, 5-year periods | Nifty 50 total return | 3: top 20 half-yearly and top 20 monthly (79% of periods), top 10 half-yearly (56%) | 5: all four with a 200-day filter, and top 10 monthly |
| The same 8 variants | Nifty200 Momentum 30 fund (mostly back-calculated index history) | None | All 8 |
| [One Nifty 500 stock, the past year's best](reports/momentum-nifty500-findings.md#the-plan-one-stock-all-the-money), from 2007 | Nifty 500 total return | None | Swapped yearly (2 of 12 start months) and half-yearly (3 of 6) |
| [30 Nifty 500 stocks, momentum](reports/momentum-nifty500-findings.md#side-test-30-stocks), from 2007 (side test, chosen with hindsight) | Nifty 500 total return | 11 rules: X1 to X5, X7, X8, N1, N2, N4 and the half-yearly 6-month rule | 3 rules: X6 (monthly), X9 (200-day filter), N3 (200 most traded) |

* X6 was tested from one start month and X5 from three, so they say less than the others.
* The 30-stock rules that beat the index still fell 65% to 80% from a peak (X9, which did not beat it, fell 52%).
* NiftyShop was also run on a Midcap list that is not point-in-time; it did not beat the Midcap 50 there either.
* The Nifty 500 report's 15 one-step changes are not in the table because they were run from January only: 8 ended ahead of the index and 7 behind from 2007.

## Features
* **Point-in-time index membership**: trades only stocks that were in the index on the day, from NSE's official lists with exact effective dates (Nifty 50 from 2008, Nifty Midcap 150 from 2016), priced from NSE's official daily prices including delisted and renamed members. A run stops if a day has the wrong member count or an unpriced member.
* **Confirmed rule set**: the `nsx` and `nsx-lot` presets follow the rules the maintainer confirmed in October 2026 and are the baseline; other presets cover the written spec, exit variants and momentum rotations (`rotation-n50`, `mom-...`).
* **Costs and tax**: dated Indian brokerage, STT, stamp duty and capital-gains tax, reported in stages (`gross`, `cost`, `tax-dated`, `tax-today`).
* **Total-return benchmarks**: every result is compared with the index's total-return series (TRI), not its price series.
* **Robustness checks**: start-date lotteries, capital jitter, walk-forward tests and the deflated Sharpe ratio.

---

## Getting Started

### Prerequisites
* Go 1.24.0 or higher.
* Python 3 and `curl` (for downloading price and index data), and poppler's `pdftotext` (`brew install poppler`) for the NSE press releases.

### Download data
Prices and index series are not in the repository. Download them into `.research-data/` (gitignored). NSE's website terms bar scripted collection of its data, which the scripts below do to NSE's sites; read the terms before you run them.

Official NSE data for the `nifty50` and `niftymidcap150` universes (about 400 MB, 20 to 40 minutes; on a Mac wrap it in `caffeinate -i` so the machine does not sleep):
```bash
python3 research/py/nse_fetch.py            # bhavcopies, corporate actions, press releases, constituent lists, archived lists
python3 research/py/nse_build.py prices     # .research-data/nse/prices/<SYMBOL>.csv, checked for missed corporate actions
python3 research/py/fetch_tri.py "NIFTY 50" "NIFTY MIDCAP 150"
```
`nse_build.py members` rebuilds the committed member lists from the same download; see [research/nse/README.md](research/nse/README.md).

Yahoo data for the long-run study's `nifty50yahoo` and `nifty50static` universes:
```bash
python3 research/py/fetch_yahoo.py $(tr '\n' ' ' < research/symbols_literal.txt) TMPV.NS LTF.NS UNITDSPR.NS INDUSTOWER.NS SAMMAANCAP.NS BAJAJ-AUTO.NS
python3 research/py/fetch_tri.py "NIFTY 50" "NIFTY 500"
```

### Run a backtest
Score the confirmed rules on the Nifty 50 from its first tradable month, against the Nifty 50 TRI:
```bash
go run ./cmd/research score -universe nifty50 -start 2008-02-01 -end 2026-09-30 -variants nsx,nsx-lot
```
`-universe` is one of:
* `nifty50` and `niftymidcap150`: point-in-time members with exact dates and official NSE prices. The run stops if any day has the wrong member count or a member without a price.
* `nifty50yahoo`: the month snapshots and Yahoo prices the long-run study used (nine members never priced). Use it to reproduce the study or to measure what the data change moves.
* `nifty50static`: the August 2025 Nifty 50 members held fixed, a survivorship-bias probe.

Other subcommands (`lottery`, `jitter`, `wfvariants`, `sweep`, ...) are listed in [cmd/research/main.go](cmd/research/main.go).

### Reproduce the long-run study
```bash
go build -o /tmp/research_final ./cmd/research
zsh research/run_complete.sh        # the Nifty 50 tables for nsx and nsx-lot
zsh research/py/verify_sim.sh       # Go simulator against the independent Python reference
```

### Reproduce the Nifty 500 momentum study
The study is in Python and needs NumPy. Its price panel is not in the repository and the download steps above do not create it, so a fresh clone cannot run these until the inputs are in `.research-data/momentum500/`; [research/momentum500/README.md](research/momentum500/README.md) lists them.
```bash
python3 research/momentum500/study.py            # every simulation
python3 research/momentum500/tables.py --check   # the report's tables against the results
```

### Removed in October 2026
The study tested NiftyShop on four member lists and with V-Pivot entry filters. Only the Nifty 50 list is trustworthy, and no V-Pivot variant beat its own index after tax, so the rest was removed:
* the Nifty Midcap 50, Nifty Smallcap 50 and Nifty500 Momentum 50 member lists (`internal/data/*_weights.csv`) and their `-universe` values. They were stale or made up (see [issue #4](https://github.com/vishalvx/strategyx/issues/4)).
* the V-Pivot presets (`cam-s1-5`, `fib-s1-15`, `spec-cam-s1-5`, `app-vpivot-*`, `pivot:`, `appv:` and the `:<system>:<level>:<pool>` suffix), the 39-point pivot grid (`grid` subcommand and the pivot family of the tuning trial set), and `research/rules/vpivot-camarilla-s1-5.json`.
* the `repro` subcommand, which re-ran the retired engine's published numbers, and the study scripts built on the removed parts (`run_study.sh`, `rerun_study.sh`, `rerun_all.sh`, `run_lot3.sh`, `run_lot3ix.sh`, `run_nsx.sh`).

The tag [`findings-2026-10`](https://github.com/vishalvx/strategyx/tree/findings-2026-10) is the last commit that reproduces every table in [reports/long-run-findings.md](reports/long-run-findings.md); check it out to re-run the removed parts. The committed outputs in `research/out/final/complete` came from that tag. The simulator still accepts a `pivot` rule in a rules file; nothing in the repository uses it.

---

## Documentation
* **Strategy Rules**: See [strategy.md](strategy.md) for details on entry, exit, and averaging criteria.
* **Long-run findings**: See [reports/long-run-findings.md](reports/long-run-findings.md). The complete backtest from the start of each index finds that no variant clears 15% a year after costs and tax and none reliably beats its own index after tax; earlier figures in `reports/report.md`, `reports/pivot_comparison_report.md` and `nifty-shop-v-pivot.md` do not reproduce and are marked as superseded.
* **Momentum findings**: See [reports/momentum-nifty50-findings.md](reports/momentum-nifty50-findings.md). Eight momentum rotations on the Nifty 50, frozen in advance: the best match or beat the Nifty 50 index after costs and tax, but every one trails a Nifty200 Momentum 30 index fund by 4.5 points a year or more, so none is kept.
* **Nifty 500 momentum findings**: See [reports/momentum-nifty500-findings.md](reports/momentum-nifty500-findings.md). Buying last year's best Nifty 500 stock, its start months and 15 one-step changes, a 30-stock side test and the comparison with real funds; nothing is kept as a live rule. Scripts and the dated member list are in [research/momentum500](research/momentum500/README.md).
* **Architecture**: See [CONTEXT.md](CONTEXT.md) for the packages and the data each index has. The original engine (`cmd/backtester`) was retired in October 2026: it did not follow the written rules and its published numbers came from a data-loader bug.
* **Contributing**: Check [CONTRIBUTING.md](CONTRIBUTING.md) to set up development and submit code changes.

---

## References & Credits
* **Data Sourcing**: Detailed constituents scraping and data collection were performed using [nifty-indices-datasets](https://github.com/vishalvx/nifty-indices-datasets).
* **Development Superpowers**: This project was developed utilizing the agentic coding skills from [superpowers](https://github.com/obra/superpowers).