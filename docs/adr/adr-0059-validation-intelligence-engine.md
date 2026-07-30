# ADR-0059 — Validation Intelligence Engine (Milestone 57)

| Field | Value |
|---|---|
| ADR ID | ADR-0059 |
| Status | **Approved** |
| Date | 2026-07-29 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M57 marked built) |
| Creates | `docs/75-validation-intelligence-engine.md`; `aurum_core.validation_intelligence` and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 57 — deterministic hypothesis validation and evidence publication; no trade execution, no portfolio mutation, no automatic approval, no presentation |

## Context

**This milestone landed in the single most overlap-prone area of the codebase, and the resolution is almost entirely reuse rather than new statistics.** Before writing any code, the existing "validation" surface was surveyed directly: `research.validation` (Milestone 4/11, a narrow strategy-promotion gate wired into `experiments`/`gates`/`holdout_unlock`), `aurum_core.validation_evidence_engine` (Milestone 29, ADR-0031, a `common`-only bounded context for the evidentiary process itself — citations, provenance, and six named validator `Protocol` interfaces with **zero concrete implementations**, explicitly deferred), and `research.validation_science` (Milestone 51, ADR-0053, a mature, already-shipped statistical validation framework: fourteen metrics, seven bias detectors, seven robustness dimensions, five overfitting metrics, and the exact three-branch `validated`/`conditionally_validated`/`rejected` decision logic).

**`research.validation_science` already names `"hypothesis"` as a first-class target kind**, and its own `ValidationEvidenceInput` is a plain, generically-constructible dataclass (returns, regime labels, instrument labels, parameter values, bias-safety flags) with no coupling to any specific upstream module — built in Milestone 51, before Milestone 56's hypotheses existed, deliberately generic. This meant the correct design was not a new statistical engine but an **adapter**: convert a `hypothesis_generation.CandidateHypothesis` and the `MarketObservation`s it rests on into that already-defined shape, then hand it to the mature, already-tested Milestone 51 computations unmodified. `evidence.py` is that adapter, and it is the only place in this milestone where a hypothesis's own vocabulary meets `research.validation_science`'s own vocabulary.

**Milestone 29's six Protocols are the deferred seam this milestone fulfils.** `validation_evidence_engine.interfaces`'s own module docstring states the reasoning directly: "Each is a substantial algorithmic procedure this platform already has real, working implementations of elsewhere... that this common-only foundation has no import path to and should not duplicate." `StatisticalValidator`, `RobustnessValidator`, `WalkForwardValidator`, `CrossValidator`, `OutOfSampleValidator`, `StabilityValidator` are near-exact matches for this milestone's own named components. `protocols.py` provides one concrete class per Protocol, each a thin adapter over the same pure functions the rest of this package already uses — no computation is duplicated a third time, and Milestone 29's own module is untouched (still `common`-only, as that ADR fixed it).

### Why "publish evidence to the Edge Intelligence Engine" cannot mean writing into it

`edge_intelligence` (Milestone 55, ADR-0057) is schema-less by its own explicit decision and has no mutator of any kind — there is nothing in that module for this one to write into. It must also not import `validation_intelligence`: Milestone 55 was built first, and adding a dependency on a later milestone would invert this platform's own one-directional dependency order.

The resolution: `publish_validation_evidence` produces an immutable `PublishedValidationEvidence`, keyed by the **same canonical edge identifier** `edge_intelligence.registry.build_edge_definition` would independently derive for the same edge. `edge_intelligence.identifiers.derive_edge_id` is a pure function of `(edge_type, hypothesis_reference, regime_context)`; two callers computing it from the same triple always agree, with neither importing the other. `edge_type` is derived from the hypothesis's own `expected_direction`/`expected_holding_period` (the closest thing a `CandidateHypothesis` carries to "what kind of edge is this"), and `regime_context` is the most frequently observed regime label in the evidence this validation ran against, falling back to the identical `"unspecified"` sentinel `edge_intelligence.registry` uses for a hypothesis with no regime evidence. A regression test proves the two derivations agree.

### Why this module is schema-less

The instruction names no schema, migration, or persisted lifecycle, and every genuinely stateful concept it asks for is already satisfiable without one: "schedule validation tasks" is the fixed, eight-stage pipeline order (`lifecycle.py`'s `VALIDATION_STAGE_ORDER`) every run passes through identically, and "track validation lifecycle" is the complete set of intermediate results `ValidationResult` retains, not an event log. This is the third module in this arc (after Milestones 52 and 55/56) to reach the schema-less resolution for this class of wording.

### Two real bugs found and fixed during verification

**A false critical bias from an omitted field, not a real leak.** `research.validation_science.bias.detect_data_leakage` reads `ValidationEvidenceInput.walk_forward_start`/`walk_forward_end` directly — a *separate* pair of fields from the `start`/`end` this milestone's own `walkforward.run_walk_forward_validation` takes as arguments. The first working version of `evidence.py` never populated the evidence object's own copy, so every validation run reported an unconditional critical `data_leakage` finding regardless of whether a real walk-forward window was used elsewhere in the same run — two representations of the same fact, one of them always empty. Fixed by threading a single resolved `(start, end)` pair into *both* the evidence builder and the walk-forward runner from one call site (`engine._resolve_walk_forward_bounds`), so the two can never disagree. A regression test pins the fix directly.

**A hardcoded seed almost introduced in `StabilityValidatorImpl`.** The M29 `StabilityValidator` Protocol's own `validate(self, history)` signature carries no seed parameter, and an early draft of the adapter constructed its own `SeededRng(seed=0)` internally to compensate. That is a silent, un-chosen constant baked into the class — the identical "must never guess" violation a bare `random` import would be, one level removed, since the seed is never genuinely supplied or persisted by any caller. Fixed by making `rng: SeededRng` a required field on the dataclass, so the caller-supplied, persisted seed is provided at construction time instead. An AST regression test asserts no `SeededRng(...)` call anywhere in this package uses a literal `seed=` argument.

## Decision

Create `aurum_core.validation_intelligence` as a schema-less, read-only package of thirteen modules implementing the seven components Milestone 57 names — Validation Engine, Statistical Validation, Walk-Forward Validation, Robustness Testing, Sensitivity Analysis, Validation Reports, Explainability — composed in `engine.py`'s `validate_hypothesis`, a single pure function.

## Consequences

1. **Almost nothing here is new statistics.** The overwhelming majority of this milestone's value is the adapter and the composition, not new formulas — the intended outcome of "reuse existing shared statistical components wherever possible."
2. **Two identifier schemes coexist by design**: this module's own content-address ids (`val-`, `vrp-`, `vpub-`) for its own artefacts, and `edge_intelligence`'s `derive_edge_id` reused verbatim for the one identifier that must match across modules.
3. **A hypothesis's evidence is exactly as good as what the caller supplies.** `evidence.py` cannot attest to bias-safety flags it has no basis to judge; they default to "no problem detected" unless the caller overrides them directly on a hand-built `ValidationEvidenceInput`.
4. **The walk-forward window bounds are now a single source of truth threaded through the whole pipeline** — a deliberate correction of the bug found during verification, not merely a patch.
5. **`StabilityValidatorImpl` has an unusual shape among the six protocol adapters** — a required constructor field where the others take none — because it is the only one whose Protocol signature has no room for a seed. This asymmetry is documented, not hidden.
6. **No new migration slot was consumed**, so the next milestone needing persistence still takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 604 tests.
- `lint-imports` — **42 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — see `docs/75` §13.
