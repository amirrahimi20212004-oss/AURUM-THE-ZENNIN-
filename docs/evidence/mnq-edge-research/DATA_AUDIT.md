# Data audit: MNQ/NQ futures

- **Audit date:** 2026-10-13
- **Result:** **no usable CME MNQ/NQ futures data is available locally or to this environment.** No backtest was run, and no performance figure exists.
- **Protocol:** `RESEARCH_PROTOCOL.md` v1.0 was frozen before this audit, with sha256 `325dfd42a738d29a2dbf7e8f7ce8d2f4a315caa28682dfb79b3db97afc678b3b`.

## 1. What was searched

| Where | How | Found |
|---|---|---|
| Working tree on branch `claude/determined-volta-rjn9xh` | All CSV, Parquet, DBN, Zstd, HDF5, Feather and gzipped JSON/CSV files over 1 KB | 3 sample datasets and 1 fixture (below) |
| All remote branches (`main`, `claude/eager-tesla-90orqs`, `claude/determined-volta-rjn9xh`) and full git history | Path names matching NQ, MNQ, Nasdaq, NAS100, US100, USTEC, NDX, GLBX, Databento, CME or futures | `nas100_5m_sample.csv`, `docs/evidence/p910/raw/yahoo__NDX.json` |
| Whole container filesystem | Files named `*mnq*`, `*glbx*`, `*.dbn.zst` | none |
| Earlier Aurum research (P804–P912 on `claude/eager-tesla-90orqs`) | Data-capability audits (`docs/evidence/p911/01-data-capability-audit.md`) | LSE Vault, HistData and Dukascopy (below) |
| Credentials | Presence check only; values never read or printed: `DATABENTO_API_KEY`, `AURUM_MARKETDATA_LSE_API_KEY`, `POLYGON_API_KEY`, `MASSIVE_API_KEY`, `BARCHART_API_KEY`; `apps/core/.env` | none set; `.env` absent; `databento` package not installed |

## 2. Candidates, and why each is rejected

| Candidate | What it is | Verdict |
|---|---|---|
| `apps/core/tests/support/sample_datasets/nas100_5m_sample.csv` | 288 deterministically generated 5-minute bars for one day. The dataset README says "source_origin=sample". | **Rejected: synthetic.** |
| `docs/evidence/p910/raw/yahoo__NDX.json` (eager-tesla branch) | Yahoo chart snapshot of the **cash Nasdaq-100 index** (`^NDX`) | **Rejected:** an index, not a tradable future. No CME fills, spread, roll or volume, and Yahoo terms limit use. |
| HistData.com `NSXUSD` M1 (used by P911/P912; raw zips were never committed) | One-minute **bid** quotes of a CFD-style US100 stream; volume always 0; upstream source and licence unstated | **Rejected: CFD, not CME futures.** Excluded by the brief. |
| Dukascopy M1 bid/ask (P911 sample) | CFD broker quote stream | **Rejected: CFD.** |
| FTMO US500.cash / US100.cash bid/ask (P912, and this repo's P912 recorder) | CFD quotes from FTMO's MT5 server | **Rejected: CFD.** Explicitly excluded for MNQ/NQ fills, spreads, fees and slippage. |
| LSE Vault tapes (P804–P904) | Earlier provider (tick, 1 s, 1 m, 5 m) | **Unavailable:** no API key in this container, the API returned 401 in P911, and the cached tapes were lost. Its CME coverage is not established either. |

## 3. Checks that could not be run (no data)

Each of these is defined in `DATA_NEEDED.md` §6 and must run before any backtest:

- missing-bar counts per session;
- RTH coverage;
- DST-correct conversion to `America/New_York`, checked against the 09:30 open and the 17:00 ET maintenance break;
- duplicate or out-of-order timestamps;
- OHLC consistency;
- zero-volume bars;
- contract roll dates;
- price gaps at rolls;
- comparing MNQ against NQ in overlapping periods;
- early-close and holiday handling.

## 4. Consequence

**Verdict: INSUFFICIENT DATA.**

By the protocol and the brief, these files are **not created**: `backtest_mnq_session_strategy.py` results, `trade_log.csv`, `daily_pnl.csv`, `performance_report.md` and `PROP_FIRM_FIT.md`. Producing them now would mean inventing results.

The data specification is in `DATA_NEEDED.md`.
