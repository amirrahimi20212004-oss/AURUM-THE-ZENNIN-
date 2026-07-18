alpha_discovery — the Alpha Discovery Engine foundation: manages the lifecycle of candidate alpha signals discovered from research (Milestone 35; ADR-0037; `docs/53`). Owns schema `alpha_discovery`. **Not a discovery algorithm, not statistical calculation, not ML/AI, not trading, not portfolio optimisation, not backtesting.** It imports nothing beyond `common` — the same strictest-leaf import contract every module since `research_scheduler` already has.

## Status (Milestone 35 — Alpha Discovery Engine foundation)

`alpha_discovery` is new this milestone.

- **Fulfils a promise made by three prior ADRs**: `market_universe` (ADR-0034), `research_registry` (ADR-0035), and `strategy_evolution` (ADR-0036) each named "Alpha Discovery" as a future consumer. **Not a duplicate of `discovery`** (Milestone 20, self-titled "Alpha Laboratory," which already runs real statistics) — see ADR-0037 Context.
- **Three entities**: `AlphaCandidate` (lifecycle-bearing, seven states) plus `AlphaEvidence` and `AlphaAssessment` (both lifecycle-less, one-to-many).
- **`AlphaEvidence` is the first genuinely separately-persisted evidence entity in this arc** — a structural change from the event-payload-only pattern every module from `hypothesis_engine` (M28) through `strategy_evolution` (M34) used, driven by the instruction's own explicit `EvidenceRepository`. `attach_evidence` inserts a real row *and* still records a bookkeeping `EVIDENCE_ATTACHED` event on the candidate's own timeline.
- **`lifecycle.py`**: `AlphaStatus` (7 values, closed `Literal`) with an explicit `_LEGAL_TRANSITIONS` table and `LifecycleError` (`discovered`→`candidate`→`under_review`→`validated`→`approved`/`rejected`→`archived`). `archived` reachable from every non-terminal status via the same single `archive_alpha()`.
- **All nine named events map cleanly, no dual-role trick needed** — unlike `strategy_evolution.REVISED`, a dedicated `AlphaReviewed` event and dedicated `candidate` status both already exist. Zero additive kinds needed, the fifth consecutive milestone with this property.
- **`record_assessment`/`attach_evidence` share one unrestricted "any time before `archived`" gate** — a disclosed divergence from `strategy_evolution.record_evaluation`'s stricter `under_review`-only gate, justified by this instruction's own different Repositories ordering (assessment/evidence come *before* "Submit for review" here).
- **`signal_type`/`assessment_result` are both fully open, unvalidated `str`s** with no published `KNOWN_*` set — the instruction names no illustrative values for either.
- **`models.py`, `db.py`**: `AlphaCandidateRow` (insert-only) + `AlphaCandidateEventRow` (append-only, `kind`-discriminated) + `AlphaEvidenceRow`/`AlphaAssessmentRow` (insert-only, no companion event tables) + engine/session.
- **`events.py`**: the low-level `record_event`/`list_events_for_candidate` primitives, plus the nine named domain-event dataclasses.
- **`evidence.py`**: `attach_evidence` — inserts a real `AlphaEvidence` row. Eight known evidence sources documented (adds `strategy_evolution` to a full running set).
- **`repository.py`**: `AlphaCandidate`/`AlphaEvidence`/`AlphaAssessment` — the assembled read models. Query functions: `list_by_status`, `list_by_strategy`, `list_by_hypothesis`, `list_by_relationship`, `list_recently_validated`, `list_approved`, `list_rejected`, `list_archived`, `list_awaiting_review`, `list_evidence_by_candidate`, `list_assessments_by_candidate`.
- **`candidates.py`**: `register_alpha_candidate` (reaches only `discovered` — always registers, no gate; all four origin pointers opaque, none validated — the first entity in this sub-arc with zero intra-context reference fields).
- **`assessments.py`**: `record_assessment` (legal any time before `archived`).
- **`monitoring.py`**: `review_alpha` (ADR-added name closing the `discovered`→`candidate` gap), `submit_for_review`, `validate_alpha`, `approve_alpha` (identity-gated), `reject_alpha`, `archive_alpha`, `summarize_monitoring`.

**Future integration** (`docs/53` §8): Decision Engine (future, first named in `behavioural_finance`'s own future-integration table), Market Universe, Relationship Discovery Engine, Hypothesis Engine, Validation & Evidence Engine, Monte Carlo & Scenario Engine, Behavioural Finance, Research Registry, Strategy Evolution, and `discovery` are each named future consumers/resolvers — none of this is wired up yet.

See the Milestone 35 completion report (root `README.md`) for the full file-by-file summary.

### Local setup

Requires `AURUM_ALPHA_DISCOVERY_DATABASE_URL` (defaults to the `aurum_alpha_discovery` role). `lifecycle.py`/`classification.py` are pure, in-memory — no database connection needed to use either directly.
