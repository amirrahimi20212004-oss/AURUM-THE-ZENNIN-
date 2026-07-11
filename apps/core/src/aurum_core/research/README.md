research — hypothesis registration and reproducible dataset snapshots (docs/15 §4-§5). Owns schema `research`. docs/15.

## Status (Milestone 3 — Deterministic Analytics, Feature Engine Foundation, and Market Regime Research Infrastructure)

Implements only the substrate task scope item 9 requires — not DOC-15's full experiment tracker, trial accounting, or promotion governance (§6-§9), which have nothing to attach to yet (no strategy, no Risk Engine exists).

- **Hypothesis registration** (`hypotheses.py`): `register_hypothesis` records a DOC-15 §4.2 hypothesis document (append-only, natural-keyed on `hypothesis_id`) plus its initial `"draft"` status event; `record_hypothesis_status` appends further lifecycle transitions. No experiment-running code exists yet to gate on this, but any future one must resolve a `hypothesis_id` through here first (DOC-15 §4.3's pre-registration rule) — never invent one inline.
- **Dataset snapshots** (`snapshots.py`): `assert_not_holdout` implements DOC-15 §5.4's *read gate* (raises if an `evaluation_time` falls inside a manifest's declared holdout region) — the single logged "holdout unlock" exception DOC-15 describes is not implemented, since nothing exists yet to unlock a holdout for. `create_feature_regime_snapshot` itself is re-exported here for convenience but is actually implemented in `intelligence.snapshots`: building a snapshot means reading canonical candles via `marketdata.MarketView`, and docs/03 §4's import matrix does not let `research` import `marketdata` directly (only `intelligence` may reach it) — `research` genuinely reads only the resulting immutable manifest (docs/15 §2), never a live table itself.

### Not implemented (out of Milestone 3 scope)

Experiment tracker, trial/multiplicity accounting, statistical validation battery, promotion/demotion governance, backtester, replayer-driven simulation, MLflow integration, any profitability metric. No optimisation loop of any kind runs against a snapshot's holdout region.

### Local setup

Uses the same `make up` / `make check` entry points as the rest of the monorepo. Requires `AURUM_RESEARCH_DATABASE_URL` (defaults to the `aurum_research` role, seeded by its own migration) in addition to `AURUM_MARKETDATA_DATABASE_URL` and `AURUM_REGISTRY_DATABASE_URL` (this module reads both).
