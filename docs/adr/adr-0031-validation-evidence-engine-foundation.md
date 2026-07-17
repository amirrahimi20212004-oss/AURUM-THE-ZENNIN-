# ADR-0031 — Validation & Evidence Engine Foundation (Milestone 29)

| Field | Value |
|---|---|
| ADR ID | ADR-0031 |
| Status | **Approved** — one naming correction made against the instruction as literally implied (see Context) |
| Date | 2026-07-17 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`validation_evidence_engine` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M29 marked built) |
| Creates | `docs/47-validation-evidence-engine.md`; `aurum_core.validation_evidence_engine` (new schema `validation_evidence_engine`, new role `aurum_validation_evidence_engine`) |
| Concerns | Milestone 29, exactly the scope the instruction approved — no AI, no ML, no optimisation, no trading logic, no signal generation |

## Context

**Naming correction: `validation_evidence_engine`, not the bare `validation`.** The instruction's own suggested filename `validation.py` is fine as a submodule (it holds this milestone's `create_validation` entry point only), but the obvious top-level package name would be `aurum_core.validation`. That name is already taken in spirit: `aurum_core.research.validation` (Milestone 4/11, DOC-15 §7) already implements a full validation battery — `check_in_sample`/`check_out_of_sample`/`check_walk_forward`/`check_robustness`/`check_multiplicity`/`check_holdout`, each producing one of `proceed`/`revise`/`reject`/`insufficient_evidence` against `docs/27`'s real (if research-default) numeric gates. That system and this milestone's system are genuinely different: `research.validation` evaluates a **strategy's backtest evidence** against promotion gates; this milestone evaluates a **hypothesis** and produces a **letter evidence grade** (A/B/C/D/Rejected), a different record shape, a different lifecycle, a different purpose. The exact same collision class ADR-0030 identified and corrected for `research.hypotheses`/`hypothesis_engine` applies here — this ADR names the new module `aurum_core.validation_evidence_engine` (spelling out the instruction's own "VEE" acronym in full) and discloses the correction here rather than silently building the collision or silently avoiding it without comment.

**No integration point named for actual import, same situation as Milestones 26–28.** "Related Hypothesis ID" is a required field, and the Objective frames this engine's purpose around hypotheses from the Hypothesis Engine — but the Documentation section's own closing instruction ("Document future integration with: Hypothesis Engine, Monte Carlo Engine, Portfolio Intelligence, Decision Engine, Research Scheduler ... **without implementing those systems**") is the identical phrasing ADR-0028/0029/0030 already used to mean "no actual import this milestone." `related_hypothesis_id` is therefore an opaque, caller-supplied `str` — never validated against `hypothesis_engine`, never dereferenced — the same "store references only" discipline ADR-0030 already established for its own `related_relationships` field. This keeps the common-only import contract intact.

**Validation domains are not a stored field, mirroring the M27 asset-class resolution.** The instruction lists five "supported validation domains" and requires "future validation domains without modification," but the explicit "Validation Model" field list has no domain field at all. The strongest possible reading of "without modification" is chosen here: no domain vocabulary is stored or gated on by this module at all — a validation's implicit domain is already carried by whatever hypothesis its `related_hypothesis_id` points at (in `hypothesis_engine`'s own, deliberately open, `research_domain` field). There is nothing here to modify for a new domain, ever, because nothing here represents one.

**All six validation types are `Protocol` interfaces with zero concrete implementations.** The instruction's own "Implement interfaces only where calculations belong to future milestones" applies to every one of Statistical/Robustness/Walk-Forward/Cross/Out-of-Sample/Stability Validation — unlike ADR-0029's five real correlation formulas, none of these six is given a concrete formula in this instruction, and each is a substantial algorithmic procedure this platform already has real, working implementations of elsewhere (`research.walkforward`, `research.robustness`, `research.validation` itself) that this common-only foundation has no import path to and should not duplicate. This milestone's own job — the record model, lifecycle, and evidence grading — never needs to run any of the six itself; it only needs to accept whichever validator's already-computed output a caller supplies.

## Decision

### Module, schema, and import contract

Add `aurum_core.validation_evidence_engine` — new schema `validation_evidence_engine`, new least-privilege role `aurum_validation_evidence_engine` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine` already have.

One file beyond the instruction's own "suggested modules" list is added: `db.py` (engine/session-scope helper), matching every sibling module's shape (same disclosed precedent ADR-0029/ADR-0030 already set).

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `validations` — one immutable row per validation record: `validation_id`, `related_hypothesis_id`, `validation_type`, `created_at`, `notes`. Never updated.
- `validation_events` — a generic, append-only, `kind`-discriminated log (mirrors every other module's `*_events` table exactly). A validation's current `status`, `reviewer`, `evidence_grade`, `confidence_score`, `statistical_score`, `robustness_score`, `sample_size`, and `validation_timestamp` are always resolved fresh from this log at read time — never mutable columns.

### Lifecycle

```
pending  -> {running, archived}
running  -> {passed, failed, archived}
passed   -> {rejected, archived}
failed   -> {rejected, archived}
rejected -> {archived}
archived -> {}                        # terminal
```

`archived` is reachable from every non-terminal status via the *same* single `archive_validation()` operation — mirrors `research_scheduler.cancel()`/`relationship_discovery.retire_relationship()`/`hypothesis_engine.archive_hypothesis()`'s identical precedent. `rejected` is likewise reachable from both `passed` and `failed` via the *same* single `reject_validation()` operation, never two ambiguous ones — the exact discipline that avoids the shared-target-status bug class ADR-0028 had to fix once.

Seven event kinds: the six named (`STARTED`→running, `PASSED`→passed, `FAILED`→failed, `REJECTED`→rejected, `EVIDENCE_GRADE_ASSIGNED`→bookkeeping only, `ARCHIVED`→archived) plus one additive, disclosed kind not in the instruction's own list (same disclosure class every prior milestone's ADR used for its own additive vocabulary): `CREATED`, needed because none of the six named events reaches the *first* status (`pending`) — `create_validation()` needs an event of its own to register the row, exactly mirroring `research_scheduler`'s own `JOB_CREATED`/`relationship_discovery`'s own `DISCOVERED`/`hypothesis_engine`'s own `CREATED`.

**`status = "rejected"` and `evidence_grade = "rejected"` are deliberately independent, never auto-linked.** `assign_evidence_grade()` computing the worst grade band does **not** automatically transition `status` to `"rejected"` — an operator must call `reject_validation()` explicitly if they also want the record itself terminally rejected, not merely graded poorly. This mirrors the "no automatic recovery/demotion, every state change is an explicit decision" philosophy ADR-0029/ADR-0030 already established, applied here in the opposite (never *worsen* automatically either) direction.

### Interfaces (six `Protocol`s, zero concrete implementations)

```python
class StatisticalValidator(Protocol):
    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome: ...

class RobustnessValidator(Protocol):
    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome: ...

class WalkForwardValidator(Protocol):
    def validate(self, window_results: Sequence[Decimal]) -> ValidationOutcome: ...

class CrossValidator(Protocol):
    def validate(self, fold_results: Sequence[Decimal]) -> ValidationOutcome: ...

class OutOfSampleValidator(Protocol):
    def validate(self, in_sample: Sequence[Decimal], out_of_sample: Sequence[Decimal]) -> ValidationOutcome: ...

class StabilityValidator(Protocol):
    def validate(self, history: Sequence[Decimal]) -> ValidationOutcome: ...
```

Each returns the same `ValidationOutcome` shape (`passed`, and optional `statistical_score`/`robustness_score`/`confidence_score`/`sample_size`/`notes`) so `monitoring.pass_validation`/`fail_validation` can consume any of the six uniformly regardless of which one a future caller ran. Zero concrete implementations exist this milestone — the identical "inject an evaluator, ship the seam without the engine" shape `research_scheduler.executor.ResearchJobExecutor`/`relationship_discovery.statistics.CointegrationTest` already established.

### Evidence grading (the one real, closed-form, deterministic logic this module owns)

```
composite = min(statistical_score, robustness_score, confidence_score)   # weakest-link, not an average
grade_a  if composite >= VG-01 and sample_size >= VG-02
grade_b  if composite >= VG-03 and sample_size >= VG-04
grade_c  if composite >= VG-05 and sample_size >= VG-06
grade_d  if composite >= VG-07 and sample_size >= VG-08
rejected otherwise
```

`composite` is the **minimum**, not the average, of the three input scores — a single weak dimension cannot be masked by two strong ones. All eight thresholds (VG-01–08) are disclosed, reasoned, unvalidated research-default round numbers, plain dataclass fields, not routed through `aurum_core.registry` — the same precedent ADR-0028/0029/0030 already set for their own PS-xx/RD-xx/HP-xx registers.

### Explicitly out of scope (restated from the instruction, binding)

AI, machine learning, optimisation, trading signals, execution logic, any concrete implementation of the six validation types, a continuous worker.

## Consequences

1. **Two different "validation" concepts now exist in this codebase** (`research.validation`'s strategy-backtest promotion gates, and `validation_evidence_engine`'s hypothesis evidence grading) — disclosed and deliberately kept apart by package name; neither imports the other.
2. **`create_validation` never gates** — it always registers a `pending` record; the only real pass/fail decision this module makes is evidence grading against already-computed scores, never a decision about whether to run a validation at all.
3. **Evidence grade and record status are independent axes** — a `"rejected"` grade never auto-produces a `"rejected"` status.
4. **Zero changes to any existing module.** `validation_evidence_engine` imports only `common`; no existing module imports it back.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 29 completion report. No commit is made per instruction.
