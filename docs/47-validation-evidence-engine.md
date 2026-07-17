# /docs/47-validation-evidence-engine.md

# Project Aurum — Validation & Evidence Engine Foundation (Milestone 29)

| Field | Value |
|---|---|
| Document ID | DOC-47 |
| Status | APPROVED-DRAFT (new, Milestone 29; ADR-0031) |
| Module home | `aurum_core.validation_evidence_engine` (not the bare `validation` — see ADR-0031 Context); owns schema `validation_evidence_engine`, role `aurum_validation_evidence_engine` |
| Amends | `docs/03` §2/§3/§4 (`validation_evidence_engine` added, implemented); `docs/41` §11 (M29 marked built) |

---

## 1. Purpose and Honesty Statement

The Validation & Evidence Engine (VEE) evaluates research hypotheses using objective statistical validation and produces evidence grades — its primary goal is to reject weak hypotheses before they reach strategy development. It is infrastructure, not a decision system: it generates no trading signal, executes no trade, and uses no AI, machine learning, or optimisation anywhere in its own code. It performs deterministic validation only.

## 2. Scope and Non-Goals

**In scope**: a deterministic validation-record model tied to a hypothesis, a six-state lifecycle, six named validation-type `Protocol` interfaces (zero concrete implementations), a closed-form evidence-grading cascade, and a persistent, queryable repository.

**Explicitly out of scope**: AI, ML, optimisation, randomness, trading signals, execution logic, any concrete implementation of Statistical/Robustness/Walk-Forward/Cross/Out-of-Sample/Stability validation (each is a named interface only — §6), a continuous worker.

## 3. Vocabulary

### 3.1 Validation domains (not a stored field — ADR-0031 Context)

No domain field exists in this module. A validation's implicit domain is already carried by whatever hypothesis its `related_hypothesis_id` points at (`hypothesis_engine`'s own open `research_domain`). Nothing here needs modification for a new domain, ever.

### 3.2 Validation types (closed)

`statistical`, `robustness`, `walk_forward`, `cross_validation`, `out_of_sample`, `stability`.

### 3.3 Validation statuses (closed)

`pending`, `running`, `passed`, `failed`, `rejected`, `archived`.

### 3.4 Evidence grades (closed)

`grade_a`, `grade_b`, `grade_c`, `grade_d`, `rejected`. Independent of validation status (ADR-0031 Decision) — a `"rejected"` grade never auto-produces a `"rejected"` status.

### 3.5 Event kinds (closed)

Six named domain events: `STARTED`, `PASSED`, `FAILED`, `REJECTED`, `EVIDENCE_GRADE_ASSIGNED`, `ARCHIVED`. One additive, disclosed kind (ADR-0031 Decision): `CREATED` (reaches the first status, `pending` — none of the six named events does).

## 4. Data Model

### 4.1 `validations` (insert-only)

`validation_id` (PK), `related_hypothesis_id` (opaque, stored, never dereferenced), `validation_type`, `created_at`, `notes`. Never updated.

### 4.2 `validation_events` (append-only, `kind`-discriminated)

`id`, `validation_id`, `kind`, `payload` (JSONB), `recorded_at`. A validation's `status`/`reviewer`/`evidence_grade`/`confidence_score`/`statistical_score`/`robustness_score`/`sample_size`/`validation_timestamp` are always resolved fresh from this log — never mutable columns (P-06).

### 4.3 The assembled `Validation` read model

Mirrors `hypothesis_engine.Hypothesis`/`relationship_discovery.Relationship`'s "row + derived fields" assembly exactly. `validation_timestamp` updates on every event (including `CREATED`) — the timestamp of the most recent touch, always present after creation.

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
pending  -> {running, archived}
running  -> {passed, failed, archived}
passed   -> {rejected, archived}
failed   -> {rejected, archived}
rejected -> {archived}
archived -> {}                        # terminal
```

`archived` reachable from every non-terminal status via one operation, `archive_validation()`. `rejected` reachable from both `passed` and `failed` via one operation, `reject_validation()` — never two ambiguous ones.

### 5.2 Pipeline

```
caller runs one of the six Protocol validators (future milestone) -> ValidationOutcome
    -> validation.create_validation             [-> pending]
    -> monitoring.start_validation               [STARTED, reviewer assigned, -> running]
    -> monitoring.pass_validation / fail_validation   [-> passed / failed, scores recorded]
    -> monitoring.assign_evidence_grade          [EVIDENCE_GRADE_ASSIGNED, bookkeeping only]
    -> monitoring.reject_validation / archive_validation   [-> rejected / archived]
```

### 5.3 Module split (mirrors `relationship_discovery`/`hypothesis_engine`)

`validation.py` reaches only `pending` (`create_validation`). `monitoring.py` owns every transition from `running` onward, plus `assign_evidence_grade`/`summarize_monitoring`.

## 6. Validation Type Interfaces (zero concrete implementations)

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

All six return `ValidationOutcome(passed, statistical_score, robustness_score, confidence_score, sample_size, notes)`. A future milestone supplies a concrete implementation for any of the six without changing any call site — this module's `monitoring.pass_validation`/`fail_validation` never call a validator themselves, they only accept an already-produced `ValidationOutcome`'s fields.

## 7. Evidence Grading (VG register — new parameters, disclosed research defaults)

| ID | Parameter | Default | Meaning |
|---|---|---|---|
| VG-01 | `grade_a_min_score` | 0.9 | Minimum `min(statistical, robustness, confidence)` for Grade A |
| VG-02 | `grade_a_min_sample_size` | 200 | Minimum sample size for Grade A |
| VG-03 | `grade_b_min_score` | 0.75 | Minimum composite for Grade B |
| VG-04 | `grade_b_min_sample_size` | 100 | Minimum sample size for Grade B |
| VG-05 | `grade_c_min_score` | 0.6 | Minimum composite for Grade C |
| VG-06 | `grade_c_min_sample_size` | 50 | Minimum sample size for Grade C |
| VG-07 | `grade_d_min_score` | 0.4 | Minimum composite for Grade D |
| VG-08 | `grade_d_min_sample_size` | 30 | Minimum sample size for Grade D |

```
composite = min(statistical_score, robustness_score, confidence_score)
grade_a  if composite >= VG-01 and sample_size >= VG-02
grade_b  if composite >= VG-03 and sample_size >= VG-04
grade_c  if composite >= VG-05 and sample_size >= VG-06
grade_d  if composite >= VG-07 and sample_size >= VG-08
rejected otherwise
```

`composite` is the **minimum**, not the average — a weak dimension cannot be masked by two strong ones (ADR-0031 Decision). Disclosed, reasoned, unvalidated research defaults — plain dataclass fields, not routed through `aurum_core.registry`, the same precedent `research_scheduler`'s PS-xx/`relationship_discovery`'s RD-xx/`hypothesis_engine`'s HP-xx already set.

## 8. Repository Operations

`create` (insert + `CREATED`), `list_by_hypothesis`, `list_by_status`, `list_by_evidence_grade`, `list_by_validation_type`, and a generic `list_validations(related_hypothesis_id=, status=, evidence_grade=, validation_type=)` the four named queries are built from. "Update"/"Archive," per the instruction's own repository responsibilities, are interpreted as the lifecycle-state-changing operations in `monitoring.py`, not a raw field-level edit (same interpretation ADR-0029/ADR-0030 already gave).

## 9. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Hypothesis Engine (M28) | Supplies `related_hypothesis_id` as a plain caller-supplied value — never imported |
| Monte Carlo Engine | A future concrete `RobustnessValidator`/`StabilityValidator` implementation |
| Portfolio Intelligence (M24) | A future consumer of `grade_a`/`grade_b` validations as allocation-eligibility input |
| Decision Engine | A future, much later consumer of confirmed evidence grades |
| Research Scheduler (M26) | A future `ResearchJobExecutor` implementation for a validation-running research domain would call into this module's public interface |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 10. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future\nvalidator implementations] -->|related_hypothesis_id,\nvalidation_type| VAL[validation.py\ncreate_validation]
    VAL --> REPO[repository.py]
    REPO --> DB[(validation_evidence_engine schema)]
    MON[monitoring.py\nstart / pass / fail /\nreject / archive /\nassign_evidence_grade] --> REPO
    MON --> GRADE[grading.py\ncompute_evidence_grade]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    IFACE[interfaces.py\nsix Protocol validators,\nzero implementations] -.injected by future caller.-> MON
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 11. Sequence Diagram — creation through evidence grading

```mermaid
sequenceDiagram
    participant C as Caller
    participant V as validation.py
    participant M as monitoring.py
    participant G as grading.py
    participant R as repository.py

    C->>V: create_validation(related_hypothesis_id, validation_type)
    V->>R: insert + CREATED (-> pending)
    R-->>C: Validation

    C->>M: start_validation(validation_id, reviewer)
    M->>R: STARTED (-> running)

    Note over C: caller runs a validator (future milestone),\nproduces a ValidationOutcome

    C->>M: pass_validation(validation_id, statistical_score, robustness_score, confidence_score, sample_size)
    M->>R: PASSED (-> passed)

    C->>M: assign_evidence_grade(validation_id)
    M->>G: compute_evidence_grade(scores)
    M->>R: EVIDENCE_GRADE_ASSIGNED
```

## 12. Validation Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> pending: CREATED
    pending --> running: STARTED
    running --> passed: PASSED
    running --> failed: FAILED
    passed --> rejected: REJECTED
    failed --> rejected: REJECTED
    pending --> archived: ARCHIVED
    running --> archived: ARCHIVED
    passed --> archived: ARCHIVED
    failed --> archived: ARCHIVED
    rejected --> archived: ARCHIVED
    archived --> [*]
```

## 13. Import Contract

`validation_evidence_engine` may import (direct): `common` only — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine` already have. No module imports `validation_evidence_engine` back.

## 14. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal transition), evidence-grading cascade (every grade boundary, weakest-link composite behaviour), Protocol structural conformance for all six validator interfaces (zero concrete implementations shipped, stub conformance proven in tests only), repository queries (by hypothesis, by status, by evidence grade, by validation type), validation creation, monitoring transitions (start/pass/fail/reject/archive/assign_evidence_grade, including every illegal-transition case), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 15. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0031` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New event-kind register (this doc) | Legality unit tests |
| §7 Grading | New VG-xx register (this doc) | Cascade boundary unit tests |

---
*End of DOC-47.*
