# ADR-0067 — Strategy Research Laboratory: a quarantined, file-backed, float64 research namespace (P835)

| Field | Value |
|---|---|
| ADR ID | ADR-0067 |
| Status | **Approved** for research use; does not amend any live-path rule |
| Date | 2026-10-25 |
| Creates | `aurum_core.strategy_lab` (new top-level module); `docs/84-strategy-research-laboratory.md`; `apps/core/scripts/strategy_lab_export.py`; two import-linter contracts |
| Concerns | P835 directive (autonomous multi-strategy research); ADR-0003 / ADR-0010 numeric determinism; DOC-11 execution model; ADR-0016 holdout governance; ADR-0028 research scheduler |

## Context

P835 asks for a research system that tests dozens of intraday strategy
families, with parameter, exit and cost variations, on up to six years of
1-minute data, concurrently, unattended, with controls and multiple-testing
accounting. Four facts about the existing platform shape the decision:

1. **The live core is Decimal-only by design.** ADR-0003/0010 forbid floats
   anywhere in the Feature Engine's computation path, and accept the
   resulting ~47x arithmetic cost because the live cadence is one 5m close at
   a time. A research sweep is ~10^8-10^9 bar evaluations per session; at
   Decimal speed it would not finish.
2. **The live core is Postgres-backed.** Every existing research module
   persists through SQLAlchemy to TimescaleDB. The owner's research machine is
   a MacBook (`~/Aurum-Research`, Python 3.13, pandas/numpy/pyarrow) where the
   docker stack may not be running.
3. **`research_scheduler` (ADR-0028) is a single deterministic tick with no
   executors and no worker loop**, and its import contract forbids it from
   reaching `research`. It cannot run work; it can only order it.
4. **DOC-11 forbids trailing stops, partial exits and time exits on the live
   path** ("this document does not invent ... time-based exits"). P835 needs
   all three as *research variations*.

## Decision

Build the lab as a **new top-level module, `aurum_core.strategy_lab`, that is
quarantined in both directions**, following the precedent `feature_mining`
(ADR-0022) set for a research-namespace computation surface:

- **Imports nothing else in `aurum_core`** — not even `common` — and **nothing
  in `aurum_core` may import it** (two forbidden contracts in
  `pyproject.toml`). It can therefore never become a live signal, order or
  permission by import. The one bridge from governed market data is
  `scripts/strategy_lab_export.py`, outside the package, which reads only
  through `marketdata.MarketView` (verified candles, time-bounded).
- **Computes in IEEE-754 float64 (numpy)**, with these compensating rules:
  prices are parsed through `Decimal` at the file boundary and their precision
  is recorded on the dataset manifest; all reductions are fixed-order numpy
  operations, single-threaded per process; every result is reproduced
  bit-identically under different worker counts (tested); and **no lab number
  ever enters the live path** (structural, above). Anything the lab finds
  PROMISING must be re-implemented and re-verified through the existing
  Decimal pipeline (`research.backtest`, DOC-11) before it can approach any
  live-adjacent governance.
- **File-backed state**: SQLite (stdlib, WAL, single writer) for the work
  queue; append-only, hash-chained JSONL for the evidence ledger, research
  memory and holdout ledger. It runs with no database server. A later bridge
  may mirror lab experiments into `research_registry`; this ADR does not.
- **Randomness**: numpy `PCG64`, explicitly seeded, seed recorded. PCG64's bit
  stream is documented as stable across platforms and numpy versions for a
  given seed, which is the property `common.rng.SeededRng` (Mersenne Twister)
  provides; PCG64 is used because the lab's bootstraps and controls draw
  millions of values per experiment, vectorised.
- **Execution model**: inherits every DOC-11 rule (no fill on the decision
  bar, gap-through fills at the worse open, strict-through limits, no
  positive slippage on targets, stop-first on same-bar ambiguity, unresolved
  trades never coerced) and adds, *for research only*, time/session/trailing/
  partial exits and an explicit optimistic bound beside every conservative
  result. It also resolves the **fill bar**, which `research.execution`
  currently skips (see docs/84 §9).
- **Holdout governance** mirrors ADR-0016: one unlock per (family,
  instrument), named human reviewer only, append-only, consumption recorded.

## Consequences

- The lab is fast enough to run P835's research loop on a laptop with bounded
  parallelism, and cannot touch live trading.
- Numbers from the lab are research evidence, not live-grade values. The
  float/Decimal boundary is a deliberate line, not an oversight; crossing it
  means re-implementing in the Decimal path.
- Two persistence systems now exist (Postgres for the governed platform,
  files for the lab). The lab's records are self-contained and hash-chained;
  mirroring into `research_registry` is future work, not assumed.
- `numpy`, `pyarrow`, `scikit-learn` and `mlflow-skinny` become **optional**
  extras (`lab`, `lab-ml`, `lab-tracking`). `make setup` and CI install them
  so the lab's tests always run; the governed core's dependency surface is
  unchanged.

## Alternatives rejected

- **Extend `research` / `research_scheduler`.** Their contracts and Postgres
  coupling would have to widen, and the lab's float arithmetic would sit one
  import away from the live coordinator. Rejected on blast radius.
- **Decimal throughout.** Correct but not feasible at research scale (ADR-0003
  benchmark: 47x).
- **Put the lab in BARAR-ZENIN.** That repository's own CLAUDE.md freezes new
  features while its B-01 is open, and its harness is daily-portfolio-shaped
  (skfolio); P835 is intraday and explicitly Aurum's.
