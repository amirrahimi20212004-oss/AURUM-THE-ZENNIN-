strategy_lab — the P835 Strategy Research Laboratory: a quarantined, file-backed research namespace that registers strategy hypotheses, tests them in parallel on real market datasets under pre-registered rules, and records everything in append-only ledgers (ADR-0067; `docs/84`). Owns no Postgres schema. **Not a trading system**: it places no orders, opens no holdout without a named human, and nothing in `aurum_core` can import it.

## Status (P835 — Strategy Research Laboratory)

Implemented and tested (P835: 143 tests; P836: 184); **research blocked on data** — no experiment has run on real market data (see `docs/84` §5, §12).

- `registry/` — 119-entry canonical catalogue with provenance classes A–E (unread sources stay unclassified and unimplemented), duplicate groups, the TSG audit record (BLOCKED) and a robots-respecting crawler for a machine that can reach the site.
- `data/` — Decimal-parsed CSV/Parquet loaders, fingerprinted provenance manifests, quality audit, DST-correct sessions (DOC-07), fixed chronological splits and the holdout ledger, the LSE credential/endpoint diagnosis.
- `engine/` — bar simulator inheriting DOC-11 with conservative and optimistic bounds, fill-bar resolution, time/session/trailing/partial/signal exits, OCO brackets; two-leg pairs engine.
- `strategies/` — 34 generators (Raschke A/B, NQ ORB, FTSE Monday, gaps, breakouts, momentum, VWAP, indicator/candlestick/SMC reconstructions, controls).
- `validation/`, `regime/`, `ml/`, `portfolio/` — §20 metrics, block bootstrap, Holm/BH, deflated Sharpe, verdict rules; overlapping point-in-time regimes; purged CV, meta-labelling, adaptive selector; portfolio and prop-firm analysis downstream of validation.
- `orchestration/` — content-addressed experiments, SQLite queue, bounded parallel scheduler with leases/retries/recovery/cancellation/budgets, evidence ledger + research memory (hash-chained), MLflow mirror, the bounded research loop.
- `reporting.py`, `cli.py` — dashboard, daily summary, cumulative findings; `python -m aurum_core.strategy_lab --help`.

## P836 additions (docs/85)

- `conditional/` — *when* does a strategy work: point-in-time conditions at each decision bar (momentum, trend, volatility, range expansion, time of day, session, previous-day structure, efficiency, VWAP distance with real volume only, plus generator annotations); walk-forward single-condition rules and ridge / regime-mean expectancy models with a NO TRADE option, random-filter controls, BH across filters, cost scaling; the recency study (long vs rolling 3/6/12/24 months vs regime-conditioned, nested chronological window selection, Holm).
- `orchestration/conditional_runs.py` — those as governed experiment kinds (`conditional_edge`, `recency_study`); the loop enqueues them in `COND::` / `RECENCY::` families after each family's development stage, with one frozen validation look for a PROMISING filter.
- `strategies/orb.py` — P836-ORB (5/15/30-minute range; immediate / close-confirm / retest / momentum entries; NQ only, refuses other instruments).
- `data/profile.py` — coverage profile and execution-data limitations (`audit-data` prints them).
- `p836_report.py` — `python -m aurum_core.strategy_lab p836 --config <cfg>` runs everything and writes the twelve-section deliverables report.

### Local setup

`make setup` installs the `lab`, `lab-ml` and `lab-tracking` extras. No database is required. See `docs/84` §11 for the MacBook workflow.
