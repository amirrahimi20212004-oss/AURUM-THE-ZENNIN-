# M97 — Forecast Lifecycle Trace: Why the Probabilistic Layer Is Never Consumed

**Date:** 2026-09-14
**Published artifact:** https://claude.ai/code/artifact/a42918cf-44cd-44ec-a3a6-0cbda4b654b9
**Reproducible basis:** `forecast_trace.py` in this directory (stdlib only; run from repo root)

**Answer: the wire is connected at both ends and there is nothing on it.**

`expected_probability` is a field on `EdgeObservation`, a keyword parameter on
`ingest_completed_research_trade`, threaded to the constructed observation at
`edge/ingestion.py:281`, and the input `compute_brier_score` requires.
**Source call sites that supply it: zero.** `SetupCandidate` (15 fields) and
`TradeResult` (17 fields) carry no probability field at all, so the only caller
that could populate it has nothing to populate it from. `compute_brier_score`
therefore returns `None`, always.

**Severed twice:** `ingest_completed_research_trade` has **0 source callers and
14 test callers**. The bridge is never crossed either.

**Why 166 tests pass over a dead net:** the tests construct `EdgeObservation`
directly — 12 call sites in tests against 2 in source — and supply the
probability themselves. The suite provides the input production cannot.

**Structural cause:** `EdgeObservation` makes `outcome` one of 11 *required*
fields and `expected_probability` one of 49 *optional* ones — an unresolved
forecast is unrepresentable. And `edge` imports `research`, so the component that
resolves cannot call the component that scores. A resolver must be a leaf module
importing neither.

**Highest-EV next action — one hour, not one day.** Before wiring anything, open
`strategies/` and answer: can any strategy state a probability at entry it would
defend? If no, `expected_probability` is not dead wiring but an honest vacancy,
and the finding is that Aurum has a calibration layer and nothing worth
calibrating.

---

Aurum's calibration layer is not unused because nobody wired it up. It is wired up. The parameter it needs is threaded all the way from the strategy layer to the scorer — and no component in the entire source tree ever supplies a value for it.

Traced by reading the actual type definitions and counting call sites across `apps/core/src`, excluding tests. Every claim below names the file and the field.

## The dead net

It is a field on `EdgeObservation`. It is a keyword parameter on `ingest_completed_research_trade`. It is threaded through to the constructed observation at `edge/ingestion.py:281`. It is the input `compute_brier_score` requires.

**And the bridge itself is never crossed: `ingest_completed_research_trade` has 0 callers in source and 14 in the test tree.** The chain is severed twice — no forecast is ever attached, and the function that would attach one is never invoked outside a test.

**Call sites in source that supply it: zero.** `SetupCandidate` — what a strategy emits at entry — has no probability field. `TradeResult` — what resolution produces — has no probability field. So the only caller that could populate it has nothing to populate it from, and every ingested observation carries `expected_probability = None`.

**Consequence: `compute_brier_score` returns `None`. Always.** The calibration layer runs, passes 166 tests, and scores nothing — because the tests supply the probability that production cannot.

## Forecast lifecycle map

Six stages. Five have working code. The break is not at a stage — it is on the edge between two of them, and it is one absent field wide.

**[figure: the forecast lifecycle traced through Aurum types — expected_probability declared at every node, supplied at none — see artifact]* Types read from `strategies/framework/outputs.py`, `research/execution.py`, `edge/observations.py`, `edge/ingestion.py`, `edge/calibration.py` and `probability/engine.py`. Call-site counts exclude the test tree.*

| # | Stage | Where | Exists | Carries a forecast |
| --- | --- | --- | --- | --- |
| 1 | **Produce** | `strategies/framework/outputs.py` · `SetupCandidate` | yes | no field |
| 2 | **Resolve** | `research/execution.py:171` · `resolve_open_position` → `TradeResult` | yes | no field |
| 3 | **Ingest** | `edge/ingestion.py:132` · `expected_probability=None` at 139, used at 281. **0 source callers, 14 test callers** | never invoked | 0 suppliers |
| 4 | **Score** | `edge/calibration.py:130` · `compute_brier_score` | yes | input is None |
| 5 | **Update** | `probability/bayesian.py:95` · `update_posterior` | yes | 0 callers |
| 6 | **Register** | `probability/models.py:85` · `ProbabilityEstimate` | yes | no ORM row |

## Dead forecast inventory

Ranked by how much of the loop each one blocks. A forecast is dead when it is produced but never reaches resolution, scoring and calibration.

| # | Dead forecast | Why it is dead | Blocks |
| --- | --- | --- | --- |
| D-1 | **`expected_probability`**declared on the observation, threaded through ingestion, required by the scorer | **Zero source call sites supply it.** Neither `SetupCandidate` nor `TradeResult` has a probability field, so the caller has nothing to pass | Brier, ECE, MCE, reliability buckets, drift — **the entire calibration layer** |
| D-2 | **`update_posterior`**7 test callers, 0 source callers | Nothing in production ever advances a prior from scored evidence. The self-improving loop's update step is dead code | Every subsequent forecast — priors never move |
| D-3 | **`ProbabilityEstimate`** | No ORM row type, no persistence, and one mention outside its own package — in a docstring. It is computed and discarded | Any cross-run comparison; any drift measurement over time |
| D-4 | **Every forecast, structurally** | `EdgeObservation` makes `outcome` one of 11 *required* fields and `expected_probability` one of 49 *optional* ones. **You cannot construct a record for an unresolved prediction** | Registering any forecast in advance. This is a type-level prohibition, not an omission |
| D-5 | **The dependency direction** | `edge/ingestion.py` imports `research.execution`. Import-linter forbidden contracts enforce the layering, so `research` — the component that *resolves* — cannot call `edge` to register or score | Any in-process wiring of producer to scorer. The repo's own comment at `research/edge_lifecycle/__init__.py:18` names this collision |

#### Why 166 tests pass over a dead net

The tests construct `EdgeObservation` directly — **12 call sites in the test tree against 2 in source** — and supply `expected_probability` themselves. **The test suite provides the input that production cannot.**

Those tests are not wrong; they correctly verify the mathematics. But they verify it against a hand-supplied probability, so a green suite is *consistent with* the calibration layer never scoring a real forecast. `[OPINION]` This is the most instructive finding in M97: a passing test suite told the programme its calibration worked, and the thing it was calibrating had no source.

## Forecast Resolution Engine v1

The design is constrained by D-5 before it is constrained by anything else. If the engine lives inside `edge` or inside `research`, it cannot be called by the other.

#### The load-bearing decision: a leaf module

`aurum_core.forecast` must import **nothing** from the domain — not `edge`, not `research`, not `strategies`. It holds the record type and the registry port only. Every other module may then depend on it without creating a cycle, and the import-linter contract becomes "`forecast` imports nothing" — trivially checkable and impossible to violate by accident.

Put it anywhere else and D-5 reproduces itself within a release.

```python

# aurum_core/forecast/models.py — imports only stdlib

@dataclass(frozen=True, slots=True)
class Forecast:
    forecast_id: str            # content hash of the payload below
    produced_at: datetime
    producer: str               # module + version that emitted it

    distribution: Distribution  # discrete PMF or a CDF callable + support
    uncertainty: Decimal        # the producer's own dispersion, its choice of measure
    decision_relevance: str     # the decision this feeds; free text is fine, absence is not

    resolves_at: datetime       # REQUIRED. when this becomes checkable
    resolution_key: str         # REQUIRED. what to look up to check it

    # NO outcome field. NO score field. Deliberately.

@dataclass(frozen=True, slots=True)
class Resolution:
    forecast_id: str
    resolved_at: datetime
    observed_value: Decimal
    resolver: str

@dataclass(frozen=True, slots=True)
class Score:
    forecast_id: str
    scored_at: datetime
    metric: str                 # "brier" | "crps" | "log_loss" | "pit"
    value: Decimal
    scorer_version: str

```

**Three records, not one.** That is the whole design. `EdgeObservation`'s defect is that it fuses forecast and outcome into a single row, which makes a forecast unrecordable until it is no longer a forecast. Splitting them makes the illegal state unrepresentable in the other direction: **a `Forecast` cannot carry an outcome, so it cannot be written retrospectively.**

### Why `resolves_at` and `resolution_key` are required, not optional

They are the constructor-level enforcement of your second condition. A producer that cannot state when its forecast becomes checkable, and against what, is not making a forecast — it is making a remark. `[INFERENCE]` Had this rule existed at M76, `expected_probability` could not have been declared as an optional field that nothing populates, because declaring it would have required naming its resolution.

### The resolver

A single process, not a method on anything. It reads unresolved forecasts whose `resolves_at` has passed, looks up `resolution_key` against whatever source that key names, and writes a `Resolution`. It is idempotent on `forecast_id`, it never mutates the forecast, and it is the only component allowed to write resolutions. **Missing a resolution is a first-class state** — record it as `UNRESOLVABLE` with a reason rather than silently dropping the forecast, or the registry quietly develops survivorship bias in exactly the way M92 found in the equity panel.

## Registry and wiring roadmap

### Forecast Registry

- **Append-only, three tables** — `forecasts`, `resolutions`, `scores` — mirroring the append-only grant already used by `research_runs`. No UPDATE, so a forecast cannot be edited after the fact.
- **`forecast_id` is a content hash** of distribution + resolves_at + resolution_key + producer. Re-emitting the same forecast is idempotent; changing any part of it produces a different id and cannot overwrite the original.
- **The one query that matters:** `forecasts LEFT JOIN resolutions LEFT JOIN scores`. Every dead forecast in the system is then a row with a null join, and the inventory in section B becomes a view instead of an audit.
- **Scores are computed by the scorer, never written by the producer.** A forecaster that can write its own score is not being measured.

### Calibration update pipeline

Four steps, all of which already have mathematics in the repository: score the resolution against the forecast (`edge/calibration.py`, extended with CRPS and PIT for distributional forecasts) → group scores by producer and slice (`probability/filters.py`) → advance the posterior (`probability/bayesian.py` `update_posterior`, currently dead) → publish the report (`generate_calibration_report`).

**Nothing in that chain needs to be written. It needs to be called.**

### Wiring roadmap

| # | Change | Size | Termination gate |
| --- | --- | --- | --- |
| W-1 | **Add `expected_probability` to `SetupCandidate` and `TradeResult`**, and pass it at the existing ingestion call site. Three fields across three dataclasses | ~1 day | **If no strategy can state a probability at entry, stop here** — there is nothing to calibrate and the rest of this roadmap is void |
| W-2 | **Assert it.** A test that ingests a production-shaped trade and requires `compute_brier_score` to return a number rather than `None` | ~1 hr | Cannot be made to pass → W-1 did not actually close the net |
| W-3 | **`aurum_core.forecast`** leaf module: the three records, the registry port, an import-linter contract saying it imports nothing | ~3 days | Any domain import appears in it → the design has already failed |
| W-4 | **The resolver process**, with `UNRESOLVABLE` as a recorded state | ~3 days | Unresolvable rate above 20% → the resolution keys are not well-defined |
| W-5 | **Call `update_posterior`** from the pipeline. It is written, tested and currently unreachable | ~1 day | Posteriors do not move on synthetic scored data → the wiring is wrong, not the mathematics |
| W-6 | **PIT + CRPS + log loss** for distributional forecasts, in `edge/calibration.py` | ~1 wk | PIT not uniform on a known-good synthetic forecast → the implementation is wrong; fix before use |

**W-1 and W-2 together are about one day, and they convert a permanently-`None` Brier score into a number.** Everything after them is infrastructure that only earns its keep once that number exists.

## Gates, ranking, and the hostile read

### Findings ranked by expected value

| # | Finding | Fix | Why it ranks here |
| --- | --- | --- | --- |
| 1 | `expected_probability` has zero suppliers | 1 day | Unblocks every calibration metric at once. Nothing else in this document matters until it is done |
| 2 | No strategy states a probability at entry | unknown | **This may be the real answer and it is not an engineering problem.** See the hostile read |
| 3 | `update_posterior` has zero callers | 1 day | The update step of the self-improving loop, written and dead |
| 4 | `EdgeObservation` requires `outcome` | 3 days | Type-level prohibition on recording an unresolved forecast. The leaf module fixes it without touching `edge` |
| 5 | `edge` → `research` dependency direction | included | Constrains the design; does not block W-1 |
| 6 | `ProbabilityEstimate` is never persisted | 2 days | Only matters once forecasts exist to compare across runs |

### Hostile review of this analysis

#### Where I am probably right

- **The call-site counts are mechanical.** Zero suppliers of `expected_probability` and zero callers of `update_posterior` are facts, not readings.
- **The required/optional split on `EdgeObservation` is a fact** read from the dataclass field order, and it does make an unresolved forecast unrepresentable.
- **The three-record split is the standard fix** for a fused forecast/outcome row, and it makes the illegal state unrepresentable rather than merely discouraged.

#### Where I am probably wrong

- **The biggest one: this may not be a wiring bug at all.** `expected_probability` may be unpopulated because **no Aurum strategy has ever had a principled probability to state.** If so, W-1 adds a field that will be filled with a fabricated number, and a calibration layer fed fabricated forecasts is worse than one fed none. *Check before building: can any strategy in `strategies/` produce a probability it would defend?*
- **Static call-site counting misses dynamic dispatch.** If something populates the field through a registry or kwargs expansion, my grep would not see it.
- **I read six types and counted call sites; I did not execute the pipeline.** The strongest version of this analysis ingests one production-shaped trade and prints the Brier score. That is W-2, and it is an hour.
- **All of it is downstream of the fee schedule.** Calibrating forecasts for a strategy that cannot clear costs is a well-instrumented way to lose money slowly.

#### Highest-EV next action

**One hour. Open `strategies/` and answer one question: can any strategy state a probability at entry that it would defend?**

If **yes** — W-1 and W-2 are a day's work, and the calibration layer starts scoring real forecasts tomorrow. If **no** — then `expected_probability` is not dead wiring, it is an honest vacancy, and the finding is that **Aurum has a calibration layer and nothing worth calibrating**. That is a more important result than any amount of wiring, and it costs an hour to establish.

`[OPINION]` I would bet on the second. The field was declared optional by someone who knew nothing would fill it, and left in place because removing it would have made that explicit.

**Method.** Type definitions read directly from `strategies/framework/outputs.py`, `research/execution.py`, `edge/observations.py`, `edge/ingestion.py`, `edge/calibration.py`, `probability/engine.py`, `probability/models.py` and `probability/bayesian.py`. Call sites counted across `apps/core/src` with the test tree excluded, then counted again inside the test tree for contrast. Dependency direction confirmed against the import-linter contracts in `apps/core/pyproject.toml` and the two concrete `edge`→`research` imports at `edge/ingestion.py:81–82`.

**Limits.** Static analysis. A value supplied through dynamic dispatch, kwargs expansion or a plugin registry would not appear in these counts, and the honest way to settle it is W-2 — one test, one hour — rather than more grepping. `[OPINION]` This is not an independent review; it was produced by the same system that wrote several documents it builds on, and the finding it most wants to be true — that the fix is one day of wiring — is the one I have flagged as most likely wrong.
