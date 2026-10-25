strategy_lab — the P835 Strategy Research Laboratory: a quarantined, file-backed research namespace that registers strategy hypotheses, tests them in parallel on real market datasets under pre-registered rules, and records everything in append-only ledgers (ADR-0067; `docs/84`). Owns no Postgres schema. **Not a trading system**: it places no orders, opens no holdout without a named human, and nothing in `aurum_core` can import it.

## Status (P835 — Strategy Research Laboratory)

Implemented and tested (143 tests); **research blocked on data** — no experiment has run on real market data (see `docs/84` §5, §12).

- `registry/` — 119-entry canonical catalogue with provenance classes A–E (unread sources stay unclassified and unimplemented), duplicate groups, the TSG audit record (BLOCKED) and a robots-respecting crawler for a machine that can reach the site.
- `data/` — Decimal-parsed CSV/Parquet loaders, fingerprinted provenance manifests, quality audit, DST-correct sessions (DOC-07), fixed chronological splits and the holdout ledger, the LSE credential/endpoint diagnosis.
- `engine/` — bar simulator inheriting DOC-11 with conservative and optimistic bounds, fill-bar resolution, time/session/trailing/partial/signal exits, OCO brackets; two-leg pairs engine.
- `strategies/` — 34 generators (Raschke A/B, NQ ORB, FTSE Monday, gaps, breakouts, momentum, VWAP, indicator/candlestick/SMC reconstructions, controls).
- `validation/`, `regime/`, `ml/`, `portfolio/` — §20 metrics, block bootstrap, Holm/BH, deflated Sharpe, verdict rules; overlapping point-in-time regimes; purged CV, meta-labelling, adaptive selector; portfolio and prop-firm analysis downstream of validation.
- `orchestration/` — content-addressed experiments, SQLite queue, bounded parallel scheduler with leases/retries/recovery/cancellation/budgets, evidence ledger + research memory (hash-chained), MLflow mirror, the bounded research loop.
- `reporting.py`, `cli.py` — dashboard, daily summary, cumulative findings; `python -m aurum_core.strategy_lab --help`.

### Local setup

`make setup` installs the `lab`, `lab-ml` and `lab-tracking` extras. No database is required. See `docs/84` §11 for the MacBook workflow.
