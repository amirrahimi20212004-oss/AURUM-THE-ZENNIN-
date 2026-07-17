# ADR-0029 — Relationship Discovery Engine Foundation (Milestone 27)

| Field | Value |
|---|---|
| ADR ID | ADR-0029 |
| Status | **Approved** |
| Date | 2026-07-17 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`relationship_discovery` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M27 marked built) |
| Creates | `docs/45-relationship-discovery-engine.md`; `aurum_core.relationship_discovery` (new schema `relationship_discovery`, new role `aurum_relationship_discovery`) |
| Concerns | Milestone 27, exactly the scope the instruction approved — no AI, no ML, no trading logic, no signal generation, no execution logic |

## Context

**No integration point named, same situation as Milestone 26.** The instruction lists five future systems this module will integrate with (Statistical Arbitrage Lab, Behavioural Finance Engine, Hypothesis Engine, Portfolio Intelligence, Research Scheduler) but explicitly says to document that integration "without implementing those systems." None of the five is named as something this milestone's code should actually import or call. Following the identical reasoning ADR-0028 §"Module, schema, and import contract" already used for `research_scheduler`, this module gets the strictest available contract — `common` only — rather than speculatively wiring into `portfolio`/`research_scheduler`, both of which already exist in this codebase and could technically be imported without a cycle. Wiring them in now would be scope creep the instruction didn't authorise ("this milestone is infrastructure only").

**"Statistical calculation interfaces," read literally.** The brief's own wording distinguishes two groups: Pearson/Spearman/Rolling Correlation/Spread Statistics/Z-score are named as plain computations, while Cointegration and Half-life are each explicitly suffixed "**Interface**." This ADR treats that distinction as deliberate, not incidental: the first group is implemented as real, working, pure-`Decimal` functions in `statistics.py`; Cointegration and Half-life are each a `Protocol` with **zero concrete implementations** — the identical "inject an evaluator, never hardcode one, ship the seam without the engine" shape `research_scheduler.executor.ResearchJobExecutor` already established for this exact kind of "the real thing needs a numerical library or a modelling decision this foundation milestone shouldn't make" situation (a real cointegration test needs an ADF/Engle-Granger implementation and critical-value tables; a real half-life estimator needs an AR(1)-on-residuals regression — both are legitimate future work, neither belongs in a deterministic infrastructure milestone that must stay `Decimal`-only and dependency-free).

**Asset classes are metadata about scope, not a stored field.** The instruction's required-fields list for a relationship (UUID, Asset A, Asset B, Relationship Type, Strength/Stability/Confidence Score, Discovery Timestamp, Last Validation Timestamp, Status, Validation Count, Failure Count, Notes) has no "asset class" field. Combined with "the architecture must allow future asset classes without modification," this ADR resolves the apparent gap by making `asset_a`/`asset_b` opaque `str` identifiers with no closed vocabulary and no branching logic anywhere in this module keyed on what kind of instrument either side is. Equities/ETFs/Indices/FX/Commodities/Futures/Bonds are supported today, and any future asset class will be supported tomorrow, for the same reason: nothing in this module's code path ever inspects what an identifier "is," only that it is a string. No enum to extend, no code to modify.

## Decision

### Module, schema, and import contract

Add `aurum_core.relationship_discovery` — new schema `relationship_discovery`, new least-privilege role `aurum_relationship_discovery` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract `research_scheduler`/`feature_mining` already have. All price/return series this module needs are **caller-supplied `Sequence[Decimal]`**, never fetched from `marketdata` — the same "vocabulary/statistics, not a detector that reaches into the platform for its own data" discipline `edge.orb`/`discovery`'s Feature Experiments/`feature_mining` already established.

One file beyond the instruction's own "suggested modules" list is added: `db.py` (engine/session-scope helper). Every other module in this codebase keeps this as its own file rather than folding it into `repository.py`; matching that shape is "follow existing project architecture," which the instruction itself requires, and the instruction's own module list is prefixed "Suggested," not exhaustive.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `relationships` — one immutable row per relationship: `relationship_id`, `asset_a`, `asset_b`, `relationship_type`, `discovered_at`, `notes` (nullable, captured once at discovery time; this foundation milestone has no update-notes operation — a deliberate simplification, disclosed in Consequences). Never updated.
- `relationship_events` — a generic, append-only, `kind`-discriminated log (mirrors `research_scheduler_events`/`discovery_events`/`challenger_events`/`portfolio_events` exactly). A relationship's current `status`, `strength_score`, `stability_score`, `confidence_score`, `validation_count`, `failure_count`, and `last_validation_at` are always resolved fresh from this log at read time — never mutable columns, the "current = latest/derived-from event log" discipline every prior append-only module in this codebase already uses.

### Lifecycle

```
candidate -> {validated, retired}
validated -> {active, retired}
active    -> {weakening, retired}
weakening -> {decayed, retired}
decayed   -> {retired}
retired   -> {}                     # terminal
```

Enforced by an explicit `_LEGAL_TRANSITIONS` table and a `LifecycleError` on any skipped/illegal jump (`lifecycle.py`) — the identical mechanism `challenger.lifecycle`/`discovery.lifecycle`/`research_scheduler.vocabulary` already use. Six event kinds carry a 1:1 mapping to the six named domain events and their target status (`DISCOVERED`→candidate, `VALIDATED`→validated, `ACTIVATED`→active, `WEAKENED`→weakening, `DECAYED`→decayed, `RETIRED`→retired-from-anywhere-non-terminal). Two additional bookkeeping event kinds are additive, disclosed vocabulary beyond the six named events (same disclosure class ADR-0028 used for `RETRIED`/`REPRIORITIZED`/`JOB_CREATED`): `REVALIDATED` (a repeat confirmation of an already-`validated`/`active`/`weakening` relationship — increments `validation_count`, never changes status) and `VALIDATION_FAILED` (a single failed re-check — increments `failure_count`, never itself changes status; sustained degradation is a separate, explicit monitoring decision, not an automatic side effect of one failed check).

**Deliberately one-directional — no recovery path.** `weakening`/`decayed` never transition back to `active`/`validated`. A relationship whose statistics genuinely recover must be rediscovered fresh through `discover_relationship()`, not resurrected in place. This is a disclosed simplification (Consequences), chosen specifically because it also sidesteps a real bug class Milestone 26 hit and fixed: `research_scheduler.retry()` initially used one generic transition-legality check to guard a status (`"scheduled"`) reachable from *two different* source statuses via two different operations, and the shared check couldn't tell those operations apart. Here, every non-terminal status has exactly one legal predecessor status reached by exactly one operation (the sole exception, `retired`, is reachable from every non-terminal status via the *same* single `retire_relationship()` operation, not several ambiguous ones — mirrors `research_scheduler.cancel()`'s own precedent exactly) — the ambiguous-transition trap has no way to recur by construction.

### Statistical metrics (`statistics.py`)

Real, pure-`Decimal` implementations: `pearson_correlation`, `spearman_correlation` (rank-transform then Pearson — independently reimplemented, not imported, mirroring `discovery`'s own Information Coefficient rank-correlation precedent; this module has no import path to `discovery` regardless), `rolling_correlation`, `lagged_correlation` (supports Lead/Lag relationship discovery via a caller-chosen lag), `zscore`/`zscore_series`, `spread_statistics` (mean/stdev/min/max/current of the elementwise `a - b` series). Interfaces only, zero concrete implementations: `CointegrationTest` and `HalfLifeEstimator` `Protocol`s.

### Validation, scoring, and the normalized-metric contract

`discover_relationship()`/`revalidate_relationship()` take an already-computed `metric_value: Decimal` rather than choosing a formula themselves per relationship type. This keeps `validation.py`/`scoring.py` relationship-type-agnostic: **the caller is responsible for supplying a metric already on a comparable, bounded scale** (Pearson/Spearman correlation are naturally `[-1, 1]`; a z-scored spread or distance is naturally comparable on the same footing). One universal gate applies everywhere: `sample_size >= RD-01 (30)` and `abs(metric_value) >= RD-02 (0.6)` — both disclosed, reasoned, unvalidated research-default round numbers (the same disclosure class `docs/09`'s RSK-xx/`docs/44`'s PS-xx already use), stored as plain dataclass defaults, not routed through `aurum_core.registry` (same precedent ADR-0028 set: `registry` import would cost nothing architecturally, but the two most recent foundation-only milestones both keep their own defaults local rather than reaching for the central FP-xxxx registry, and this ADR follows that precedent rather than reintroducing the older RSK-xx/VG-xx convention inconsistently).

`compute_strength_score` = `min(abs(metric_value), 1)`. `compute_stability_score` = `1 / (1 + stdev(history))` over a caller-supplied rolling history of the same metric (`None` if fewer than two points exist — insufficient history is disclosed, never fabricated as a confident score). `compute_confidence_score` = `sample_size / (sample_size + target_sample_size)`, a closed-form, monotonically-increasing-with-evidence heuristic — explicitly not a true statistical p-value or confidence interval (no such computation exists in this module).

### Discovery pipeline vs. ongoing monitoring

`discovery.py::discover_relationship()` is the one-shot entry point: validate → score → register. **If validation fails, nothing is persisted** — the same "structurally refuses" discipline `research.experiments`/`discovery`'s promotion gates already use, so the platform never accumulates junk rows for statistically insignificant asset pairs. If validation passes, the relationship is registered directly in `candidate` status via one `DISCOVERED` event (which itself counts as the first validation — `validation_count` starts at 1, `failure_count` at 0).

`monitoring.py` owns every subsequent lifecycle-driving operation: `revalidate_relationship()` (repeat statistical confirmation — `candidate`→`validated` on the first success, bookkeeping-only `REVALIDATED`/`VALIDATION_FAILED` thereafter), `activate_relationship()` (human/programmatic-identity-gated, only legal from `validated` — mirrors `challenger.promote_challenger`/`discovery.approve_research_unit`'s identical human-gated-promotion pattern), `evaluate_stability()` (threshold-crossing `active`→`weakening`→`decayed`, driven by caller-supplied stability/strength scores from fresh data — this module never re-fetches its own history to auto-detect decay, the caller drives each monitoring cycle explicitly), `retire_relationship()` (legal from any non-terminal status), and `summarize_monitoring()` (a read-only snapshot: stability, drift versus the first recorded metric, validation/failure counts, current scores — assembled from the event log, no separate monitoring table).

## Consequences

1. **No recovery path from `weakening`/`decayed`.** A relationship that improves again must be rediscovered, not resumed — simpler, and avoids the shared-target-status ambiguity class ADR-0028 already had to fix once (see Decision).
2. **`Notes` is immutable-from-discovery.** No update-notes operation exists this milestone; the instruction's "Update" repository responsibility is interpreted as the lifecycle-state-changing operations in `monitoring.py`, not a raw field-level edit.
3. **Cointegration and Half-life are interfaces only** — zero concrete implementations, by the instruction's own "Interface" wording. A future Statistical Arbitrage Lab milestone would supply a real `CointegrationTest`/`HalfLifeEstimator` implementation without changing this module's call sites, the same seam-first pattern `research_scheduler.executor.ResearchJobExecutor` already established.
4. **Validation/scoring are relationship-type-agnostic by design.** Callers must supply an already-normalized `metric_value`; this module does not itself decide, per relationship type, which raw statistic "is" the metric — that mapping is future integration work (`docs/45` §7), not this foundation.
5. **Zero changes to any existing module.** `relationship_discovery` imports only `common`; no existing module imports it back. `research_scheduler`'s own `relationship_discovery` research-domain literal (ADR-0028) remains unrelated vocabulary — a research-scheduling *domain label*, not an import of, or dependency on, this module.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 27 completion report. No commit is made per instruction.
