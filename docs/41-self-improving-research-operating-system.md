# /docs/41-self-improving-research-operating-system.md

# Project Aurum — Self-Improving Research Operating System: Definitive Architecture Specification

| Field | Value |
|---|---|
| Document ID | DOC-41 |
| Status | **ARCHITECTURE-APPROVED, ZERO SUBSYSTEMS IMPLEMENTED** — this document specifies `portfolio`, `knowledge_graph`, `meta_research`, and the Research AI Governor exactly as ADR-0025 decided them; none of the four exists in code as of this writing. Every table below marked PLANNED stays PLANNED until its own milestone's completion report says otherwise. |
| Version | 0.1.0 |
| Owners | Architecture lead |
| Change policy | Versioned; changes require an ADR reference; never edited silently (same policy as DOC-01) |
| Adopted by | ADR-0025 |

Conventions: P-xx (DOC-02), G-xx/NG-xx/PD-xx/B-xx (DOC-01), module map/import matrix/schema table (DOC-03 §2–§4), RSK-xx (DOC-09), FP-xx/registry parameters (ADR-0012). New ID registers introduced by this document: **PIE-xx** (Portfolio Intelligence Engine responsibilities), **KG-NODE-xx**/**KG-EDGE-xx** (Knowledge Graph vocabulary), **MRE-xx** (Meta-Research Engine functions), **RAG-xx** (Research AI Governor responsibilities).

---

## 1. Mission Reframe

Prior to this document, Aurum's mission (DOC-01 §1) was to be "an auditable, deterministic trading-signal platform for XAU/USD." That mission is not revoked — every principle, non-goal, and blocker in DOC-01/02/03 remains binding (§8 below). It is *subsumed* under a wider objective:

> Aurum's final mission is to continuously **discover, validate, deploy, monitor, retire, and replace statistical edges faster than they decay.**

The unit of value is no longer "a working strategy." It is **the research process that keeps producing working strategies after the current ones stop working.** A platform that publishes one great signal and then drifts into silent decay has not achieved this mission; a platform that reliably notices decay, retires the decayed edge, and already has a validated replacement queued has achieved it. This is why the four subsystems below are structural, not optional tooling: without them, "detect edge decay → retire → replace" (the back half of the loop in §2) has no owner.

## 2. The Permanent System Loop

```mermaid
flowchart LR
    R[Research] --> H[Hypothesis]
    H --> F[Feature]
    F --> E[Evidence]
    E --> S[Strategy]
    S --> P[Portfolio]
    P --> X[Execution]
    X --> O[Outcome]
    O --> L[Learning]
    L --> R
```

| Stage | Owning module(s) today | New/changed ownership |
|---|---|---|
| Research | `research`, `discovery`, `feature_mining` | Unchanged |
| Hypothesis | `discovery.hypotheses` (reuses `research.hypotheses`) | AI-proposed hypotheses additionally pass through the **Research AI Governor** (§5) before registration |
| Feature | `intelligence.features` (live), `feature_mining` (research-quarantined) | Unchanged; both remain the only two authoritative computation paths (§6.3 reconciles this with the Knowledge Graph) |
| Evidence | `edge`, `probability`, `execution_analysis`, `discovery.evidence` | Unchanged |
| Strategy | `strategies`, `challenger`, `registry` | Unchanged; promotion remains solely `challenger.promote_challenger` / `discovery.approve_research_unit`, human-gated (NG-06, unchanged, §8) |
| **Portfolio** | *(none — gap)* | **NEW: `portfolio` (M24, §3)** |
| Execution | `pipeline`, `risk`, `signals`, `paper`/`shadow` | `pipeline` gains one new call into `portfolio` (§3.6); `risk` unchanged |
| Outcome | `learning`, `edge` | Unchanged |
| Learning | `learning` (2×2, drift) | **NEW: Meta-Research Engine (`meta_research`, not yet built — §11 renumbering note below means this no longer sits at a fixed "M28," §4)** computes process-level yield/ROI/drift *above* `learning`'s existing per-strategy health/drift |
| → back to Research | *(none — gap)* | **NEW: Research AI Governor (`research_governance` or `ai_gateway`, not yet built — see §11, §5)** consumes Meta-Research's rankings to prioritise the next hypothesis batch, closing the loop |

Two structural gaps existed before this document: **Portfolio** had no owning module, and the **Learning → Research** return edge had no mechanism (outcomes were recorded but nothing fed them back into what gets researched next). §3–§6 close both. The Knowledge Graph (§6) is not a loop stage — it is a read-only projection *across* every stage, described separately.

## 3. Portfolio Intelligence Engine (`aurum_core.portfolio`, PLANNED — Milestone 24)

### 3.1 Position in the architecture

`portfolio` sits architecturally **above** `risk`, between `strategies`/`challenger` (which produce candidates and validated edges) and `pipeline`/`signals` (which execute and publish). It is first-class: its own schema, its own module, its own import contract — not a submodule of `risk`, because its concerns (cross-strategy correlation, aggregate exposure, capital allocation) are definitionally about *more than one* candidate/position at a time, which is outside `risk`'s existing per-trade charter (DOC-03 §3: `risk` = "sizing, limits, veto" for one candidate against one risk-state ledger).

### 3.2 Responsibilities (PIE register)

Every responsibility below is mapped to a **deterministic, closed-form mechanism** — no ML, no iterative black-box solver, no randomness — consistent with P-01 and with this platform's standing "closed-form or seeded-and-disclosed only" numerics discipline (ADR-0003/ADR-0010).

| ID | Responsibility | Mechanism | Precedent reused |
|---|---|---|---|
| PIE-01 | Strategy and asset correlation | Rolling exact-`Decimal` Pearson correlation matrix over `edge.observations`' realised return streams, windowed and versioned | New; matrix arithmetic is closed-form, not iterative |
| PIE-02 | Factor and currency exposure | Deterministic net exposure sums keyed by declared factor/currency tags on open positions (`PortfolioState`-shaped input, DOC-08 §5) | `risk.account.PortfolioState`'s existing `open_cash_risk_by_instrument` pattern, generalised |
| PIE-03 | Concentration risk | Herfindahl–Hirschman Index over exposure-by-strategy and exposure-by-instrument | New; closed-form sum-of-squares |
| PIE-04 | Capital allocation | Rule-based inverse-volatility / risk-parity weighting, versioned like RSK-xx/RP-xx via `registry.parameters` | ADR-0012's unified parameter registry |
| PIE-05 | Risk budgeting | `portfolio` assigns each strategy a `risk_budget_fraction`; `risk.DeterministicRiskEvaluator` sizes/vetoes each candidate against the budget it is given, exactly as it sizes against RSK-01 today — only the source of the fraction changes (§3.6) | `risk`'s existing sizing arithmetic, unmodified in mechanism |
| PIE-06 | Portfolio optimisation | Explicitly closed-form only (e.g. inverse-volatility weights, not mean-variance quadratic programming) until an ADR justifies otherwise — no solver dependency added on spec |
| PIE-07 | Aggregate VaR and Expected Shortfall | **Historical/empirical simulation**: empirical quantile of the realised, backtested portfolio-return distribution drawn from `edge.observations`. No parametric normality assumption, no Monte Carlo (no injected randomness) — see §3.3 |
| PIE-08 | Stress testing | Reuses `research.robustness`'s seeded-perturbation infrastructure, applied at the portfolio level instead of the single-strategy level |
| PIE-09 | Dynamic allocation | Recomputed only on explicit, logged triggers (regime change, new strategy promotion, correlation-regime break) — never continuously or silently, matching P-01's "no hidden state mutation" spirit |
| PIE-10 | Portfolio health | A composite score mirroring `edge.reports`'s Robustness/Edge-Stability pattern, one layer up (portfolio-of-strategies instead of single-strategy) |
| PIE-11 | Portfolio-level vetoes | A second, structurally un-overridable veto gate, distinct from and layered atop `risk`'s per-trade veto — see §3.4 |

### 3.3 VaR/ES methodology (resolves the open methodology question)

Aggregate VaR/ES at confidence level *c* is the empirical *(1−c)*-quantile of the realised P&L distribution assembled from `edge.observations`' already-persisted, already-terminal trade outcomes, aggregated to the portfolio level using the correlation matrix in PIE-01. This is chosen over:

- **Parametric (variance-covariance) VaR** — rejected: assumes joint normality, which XAU/USD tail behaviour (DOC-16) does not support and which this platform has never assumed elsewhere.
- **Monte Carlo VaR** — rejected: requires injected randomness at report-computation time, which is inconsistent with a report that must be bit-reproducible from the same inputs (P-01, P-07) without also recording and replaying a seed for a *report*, not a decision — an unjustified new surface for P-01's replay guarantee to cover.

Empirical/historical simulation requires no distributional assumption and is exactly reproducible from the same observation set, matching every other statistical method this platform has chosen (`probability`'s Beta-Binomial engine, `discovery`'s bootstrap/permutation methods). Confidence level(s) and lookback window are new parameters, not yet valued — recorded as **B-15** (§7, DOC-01 addendum).

### 3.4 Portfolio-level veto: precedence design

Today (DOC-02 P-05, DOC-03 §5.3/§8) the Risk Engine's veto is *the* structural, final, un-overridable gate before publication. `portfolio` introduces a **second** structural veto, and the two must be strictly ordered — never merged, never parallel:

```mermaid
sequenceDiagram
    participant ST as Strategy
    participant PF as Portfolio
    participant RK as RiskEngine
    participant SP as SignalPublisher

    ST-->>PF: SetupCandidate
    PF-->>PF: assign risk_budget_fraction (PIE-05)
    PF-->>RK: candidate + assigned budget
    alt risk vetoes (per-trade, unchanged)
        RK-->>PF: veto (reason codes)
    else risk approves
        RK-->>PF: approval record (hash-bound, unchanged)
        PF-->>PF: aggregate check: correlation-adjusted incremental risk, concentration (PIE-03), VaR/ES breach (PIE-07)
        alt portfolio vetoes (aggregate, NEW)
            PF-->>SP: (nothing — publication blocked)
        else portfolio approves
            PF-->>SP: publish
        end
    end
```

**Ordering, stated explicitly:** `portfolio` assigns budget *ex ante* → `risk` vetoes per-trade against that budget (existing mechanism, unmodified) → `portfolio` performs one final aggregate veto *ex post*, checking exactly the conditions invisible at the single-trade level. `portfolio`'s veto is strictly the last gate before publication.

**This changes the literal meaning of P-05** ("every candidate signal passes the deterministic Risk Engine last... a veto is final") **and of DOC-03 §5.3/§8's sequence** ("Runs last, after AI advisory, immediately before publication"). Under this design, `risk` no longer runs *last* — `portfolio` does. This is flagged, not silently resolved, as a required future amendment to P-05 and DOC-03 §5.3/§8, to be made by a dedicated ADR at Milestone 24 implementation time (§9, ADR-0025 Consequences). The enforcement *mechanism* P-05 already describes — publication structurally impossible without an approval-record hash — extends unchanged: publication now requires **both** the risk approval-record hash and a portfolio approval-record hash, or it is not just forbidden but structurally absent, exactly as P-05 requires today for the risk record alone.

### 3.5 Schema and ownership

New schema `portfolio`, new least-privilege DB role, following the exact pattern of every prior milestone (schema-per-module, P-10). Tables (illustrative, not migrated — no migration is added by this document): `portfolio_risk_budgets` (per-strategy assigned fractions, versioned), `portfolio_correlation_snapshots` (append-only), `portfolio_veto_records` (append-only, mirrors `risk`'s approval/veto record shape), `portfolio_health_reports`.

### 3.6 Import contract (planned; not yet in `pyproject.toml`)

| Module | May import | Forbidden |
|---|---|---|
| `portfolio` | `common`, `risk` (budget/profile types), `edge` (read-only, correlation/VaR inputs), `registry`, `audit` | `api`, `ai_gateway`, `strategies` internals, `signals`, `pipeline`, `knowledge_graph`, `meta_research`, `research_governance` |
| `pipeline` (amended) | *adds* `portfolio` to its existing import list | unchanged otherwise |

`portfolio` never imports `pipeline` back (asymmetric, same shape as `risk`/`signals` today) — `pipeline` calls `portfolio` exactly as it already calls `risk` and `signals`.

## 4. Knowledge Graph (`aurum_core.knowledge_graph`, IMPLEMENTED — Milestone 25, ADR-0027, `docs/43`)

**Amendment (ADR-0027, Milestone 25):** built as Milestone 25, ahead of the original M25/M26 slots below (§11 records the reordering). The sync mechanism is a **disclosed refinement** of §4.4's original design: rather than subscribing to lifecycle events `discovery`/`edge`/`challenger`/`portfolio` would need to be extended to publish (which would have required modifying those four modules, forbidden by Milestone 25's own instruction), the graph is populated by a **pull-based, read-only sync** that imports each of eight source modules' own already-existing public read interfaces directly (`research`, `discovery`, `feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`, `marketdata` — not `intelligence`; regime data the graph needs is already denormalised into `edge`/`research` records). The push/event-sourced design below remains the documented long-term target for a future milestone once those four modules actually publish lifecycle events; see `docs/43` for the as-built specification (13 node types, 13 edge types, both extending the 8/8 originally sketched here).

### 4.1 Nature: read-only, event-sourced, never a second source of truth

The Knowledge Graph is a **projection**, not a store of record. It subscribes to the existing EventBus (DOC-03 §5) plus new lifecycle events emitted by `discovery`, `edge`, `challenger`, `portfolio`, and `meta_research` (§4.4). It never receives a direct import from any producer, and — critically — **no module ever imports `knowledge_graph` for a decision.** It exists to be *read by humans and by the Meta-Research Engine/Governor for research purposes*, never to be consumed by `pipeline`, `risk`, `strategies`, or any live-decision path. This is the same structural guarantee P-04 gives AI outputs, applied to a different actor: a component may be maximally useful for understanding the system and structurally incapable of steering it.

This explicitly reconciles with DOC-18 §1's "the Feature Engine is the only authoritative source of engineered market features": the Knowledge Graph never *computes* a feature value — it stores a reference/edge to a feature definition and version that `intelligence.features`/`feature_mining` already computed and already own. Reading a fact about a feature is not calculating one. No second write path is created.

### 4.2 Node vocabulary (KG-NODE register)

| ID | Node type | Sourced from |
|---|---|---|
| KG-NODE-01 | Hypothesis | `discovery`/`research` |
| KG-NODE-02 | Feature | `intelligence.features` / `feature_mining` |
| KG-NODE-03 | Dataset | `marketdata` (dataset manifests) |
| KG-NODE-04 | Strategy | `registry`/`strategies` |
| KG-NODE-05 | Evidence Report | `edge`/`discovery` |
| KG-NODE-06 | Regime | `intelligence` (regime engine) |
| KG-NODE-07 | Portfolio Decision | `portfolio` |
| KG-NODE-08 | Research Agent | `meta_research` / Research AI Governor |

### 4.3 Edge vocabulary (KG-EDGE register)

| ID | Edge type | Meaning |
|---|---|---|
| KG-EDGE-01 | `tested_by` | Hypothesis → validation run |
| KG-EDGE-02 | `informed_by` | Feature/Evidence → prior research |
| KG-EDGE-03 | `validated_by` | Strategy → evidence report |
| KG-EDGE-04 | `superseded_by` | Any node → its replacement |
| KG-EDGE-05 | `correlated_with` | Strategy/asset ↔ strategy/asset (from PIE-01) |
| KG-EDGE-06 | `failed_because_of` | Hypothesis/Strategy → rejection reason |
| KG-EDGE-07 | `promoted_from` | Strategy → challenger record |
| KG-EDGE-08 | `allocated_to` | Portfolio Decision → strategy |

### 4.4 Storage and event catalogue consequence

Plain Postgres node/edge tables in a new schema `knowledge_graph` — not a graph-database dependency. This platform's own standing bar ("no dependency without evidence the simpler option fails first") is not met by relationship volumes this system will produce for years.

**Consequence flagged, not silently absorbed:** DOC-03 §5.2's event catalogue is currently pipeline/marketdata/signals-centric; none of `discovery`, `edge`, `challenger`, `portfolio`, or `meta_research` currently publish onto the EventBus. Making the Knowledge Graph real requires each of those modules to gain a new "publish a lifecycle event" responsibility — a multi-module change, scoped to Milestone 27, not designed field-by-field in this document.

### 4.5 Import contract (planned)

| Module | May import | Forbidden |
|---|---|---|
| `knowledge_graph` | `common` (EventBus interface) only, directly | everything else, directly |
| `api` (amended) | *may read* `knowledge_graph`'s public interface, read-only, for a research-explorer UI — same blanket rule §3 of DOC-03 already gives `api` over any module's public interface | — |

No module may import `knowledge_graph` to inform a decision; only `api` (display) and, read-only, the Meta-Research Engine/Governor (research-time context, §5) may.

## 5. Meta-Research Engine (`aurum_core.meta_research`, PLANNED — Milestone 28)

### 5.1 Purpose

`learning` already scores individual strategies (health, drift). Nothing scores **the research process itself**. The Meta-Research Engine is schema-light, mirroring `probability`/`execution_analysis`'s "pure computation over already-persisted data" shape, plus one minimal append-only table for longitudinal trend tracking that cannot be honestly recomputed from a single point-in-time query.

### 5.2 Functions (MRE register)

| ID | Function | Computation |
|---|---|---|
| MRE-01 | Research yield | Hypothesis → evidence → promotion conversion rates, by hypothesis category (`discovery`'s ten-category vocabulary), over `discovery`/`edge`/`challenger` records |
| MRE-02 | Research ROI | Validated edges produced per unit of recorded compute/time spent (compute cost sourced from Research AI Governor's budget ledger, §6.4) |
| MRE-03 | Process drift | Trend of MRE-01 over time — a declining promotion-conversion rate is a first-class, alertable signal, computed from successive `research_cycle_metrics` snapshots |
| MRE-04 | Productivity ranking | Ranks hypothesis categories/feature families by MRE-01/02, **recommends only** — never auto-rejects or auto-retires a research line (mirrors `edge`/`probability`'s "recommendation-free report" precedent; a human or the Governor's prioritisation step, not `meta_research` itself, acts on the ranking) |

### 5.3 Schema and ownership

New schema `meta_research` (a schema of its own, per P-10, even though it holds one table — precedent: every schema-owning module gets exactly one schema regardless of size). Single table: `research_cycle_metrics` (append-only, insert-only, never mutated — a new computation produces a new row, exactly as `registry`/`audit` never update in place).

### 5.4 Import contract (planned)

| Module | May import | Forbidden |
|---|---|---|
| `meta_research` | `common`, `discovery`, `edge`, `challenger`, `research` (direct; `allow_indirect_imports=True`, identical precedent to `discovery`'s own contract since `research`/`edge` transitively reach much of the platform) | `api`, `ai_gateway`/`research_governance`, `risk`, `strategies`, `pipeline`, `signals`, `portfolio`, `marketdata`, `intelligence` |

## 6. Research AI Governor (PLANNED — Milestone 29; module home is an OPEN QUESTION, §9)

### 6.1 Purpose

An AI system now sits in front of the research pipeline, proposing hypotheses and prioritising what gets researched next. The Governor exists to make every one of the risks that creates **structurally, not just procedurally, contained** — the same posture P-04 already takes toward AI in the live-decision path, extended to the research-time path.

### 6.2 Responsibilities (RAG register)

| ID | Responsibility | Mechanism / precedent |
|---|---|---|
| RAG-01 | Agent registry | Versioned registry of research-agent identities/model versions, mirroring `registry.strategies`'s existing versioning discipline |
| RAG-02 | Hallucination prevention | **The single load-bearing rule**, given the same structural weight as ADR-0003's "no float": no AI-generated claim enters `discovery` unless it resolves to a real Knowledge Graph node/evidence ID. An unresolvable claim is rejected at the gateway boundary, not softened, not logged-and-allowed |
| RAG-03 | Duplicate-research prevention | A Knowledge Graph query for an existing/superseded Hypothesis node before allowing registration |
| RAG-04 | Compute budgeting | A hard-capped ledger — over-budget requests are **refused**, never silently throttled or queued past the cap |
| RAG-05 | Research prioritisation | Consumes Meta-Research's MRE-04 productivity ranking — the literal mechanism that closes Learning → Research in §2's loop |
| RAG-06 | Evidence enforcement | Reuses `edge.evidence`/`discovery`'s existing SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE grading vocabulary — no new grading scale invented |
| RAG-07 | Human approval gates | Unifies `challenger.promote_challenger`, `discovery.approve_research_unit`, and `research.holdout_unlock` into one shared, audited approval primitive — the Governor calls this primitive, it never gains a second, competing path to any of the three |

### 6.3 What the Governor never does (restates and extends P-04/NG-06)

The Governor proposes and prioritises research. It never registers a strategy version, never promotes a challenger, never unlocks a holdout, never assigns portfolio capital, never approves a trade. RAG-01–RAG-07 are read/propose/rank/refuse operations only; every state-changing operation they touch already has a human-gated primitive (RAG-07), and the Governor is a caller of that primitive, never a replacement for it.

### 6.4 Import contract (planned, pending §9's module-home resolution)

Whichever module hosts the Governor, its contract is: may import `common`, `registry`, `discovery`, `edge`, `feature_mining`, `knowledge_graph`, `meta_research` (read-only, research-time context) — and must **never** import `risk`, `strategies`, `pipeline`, or `signals`, exactly as `ai_gateway`'s existing contract already forbids for the live path (DOC-03 §4). This is the same P-04 boundary, restated for a research-time actor instead of a live-advisory one.

## 7. Lifecycle Automation and the Outcome → Learning Link

Two mechanisms are new, not previously designed anywhere in DOC-01–DOC-40:

1. **Lifecycle automation**: `learning`'s existing health/drift detection gains a new consequence — a breach automatically **opens** a new challenger validation cycle (`challenger`'s existing lifecycle, unmodified in its own rules) for a candidate replacement. It never automatically promotes one; RAG-07/NG-06 remain the only path to promotion. This is the mechanism that makes "detect edge decay → retire → replace" (§1's mission statement) actually fire without a human remembering to start it — the human still approves the outcome, but no longer has to notice the need.
2. **Outcome → Learning**: `learning`'s 2×2 classifications and `edge`'s realised evidence grades become an explicit input to `meta_research`'s MRE-01 (a promotion that later fails live is a yield-relevant fact about the hypothesis category that produced it, not just about that one strategy) — the mechanism by which "compound research knowledge over years" (§1) is more than a slogan.

Both are scoped to a not-yet-built, deliberately-last item (§11) — since both depend on `portfolio` (M24), `meta_research`, and the Governor already existing, and neither `meta_research` nor the Governor sits at a fixed milestone number any longer (§11's renumbering note).

## 8. Preserved Invariants (explicit, non-negotiable)

| Invariant | Existing anchor | How the four new subsystems relate |
|---|---|---|
| Deterministic calculations | P-01 | Every PIE/MRE mechanism in §3/§5 is closed-form or reused-seeded; no ML anywhere in `portfolio`, `knowledge_graph`, `meta_research` |
| Immutable evidence | P-06, P-07 | `portfolio_veto_records`, `research_cycle_metrics`, Knowledge Graph rows are all append-only/insert-only, same discipline as every existing schema |
| No autonomous strategy promotion | NG-06 | RAG-07 unifies but does not bypass the three existing human-gated promotion primitives; lifecycle automation (§7) opens validation cycles, never promotes |
| No AI trade execution | NG-01, P-04 | Unchanged; the Governor's read contract (§6.4) never reaches `risk`/`strategies`/`pipeline`/`signals`, exactly like `ai_gateway` today |
| "AI proposes, statistics validate, humans approve" | P-04's may/never lists | The Governor produces `HypothesisDocument`-shaped candidates only (already an AI-writable type, DOC-03 §7.3); every statistical validation gate (walk-forward, bootstrap, VG-xx gates) and every promotion gate is untouched |
| Module and database-role isolation | P-09, P-10 | `portfolio`/`knowledge_graph`/`meta_research` each get exactly one schema and one least-privilege role, per the pattern every prior milestone followed; import contracts in §3.6/§4.5/§5.4/§6.4 are additive to, never a relaxation of, DOC-03 §4 |

## 9. Reconciliation Log

Per instruction, contradictions are identified, not silently overridden. Full detail and resolution status is authoritative in ADR-0025; summarised here for this document's own completeness.

| # | Candidate contradiction | Finding | Status |
|---|---|---|---|
| 1 | PD-12 ("one open position") / RSK-06 (`max_simultaneous_positions = 1`) vs. Portfolio Intelligence Engine's inherently multi-strategy premise | **Genuine, load-bearing.** DOC-09's own derivation note states portfolio-level ceilings are *derived from* the single-position assumption ("no portfolio-level ceiling can mathematically exceed the per-trade ceiling... with only one position ever allowed open"). `portfolio`'s correlation/concentration/VaR responsibilities (PIE-01, 03, 07) are structurally inert while RSK-06 = 1 holds — building `portfolio` now is foundation-laying, not activation. | **Unresolved — recorded as B-15 (DOC-01 addendum, §7 below)** |
| 2 | Research AI Governor's needed research-time reads vs. `ai_gateway`'s existing import contract | Not a contradiction — a silence. `ai_gateway`'s contract (DOC-03 §4/§7) governs live-advisory context only; it says nothing about research-time access to `discovery`/`edge`/`feature_mining`/`knowledge_graph` because that need did not exist before this document. | **Open question — module home (§6, this doc) not yet decided** |
| 3 | DOC-18 §1 "only authoritative source of engineered market features" vs. Knowledge Graph reading feature definitions | Not a contradiction. KG stores references/versions, never computes a value; no second write path. | **Resolved — reconciling note added (§4.1)** |
| 4 | NG-06 / human-promotion-gate pattern vs. Governor's automatic duplicate-rejection (RAG-03) and prioritisation (RAG-05) | Not a contradiction. NG-06 concerns *promotion*; automatic deprioritisation/rejection of weak or duplicate research already happens today via `research.validation`'s deterministic verdicts. RAG-03/05 rank and refuse; they do not promote. | **Resolved** |
| 5 | P-05 / DOC-03 §5.3, §8 "Risk Engine veto runs last" vs. the portfolio-level veto (§3.4) strictly following it | **Genuine wording conflict**, not a design conflict — the *mechanism* (structural, hash-bound, un-overridable) is preserved and extended; the *sequence claim* ("risk runs last") becomes false the day `portfolio` ships. | **Unresolved — flagged for a dedicated future ADR at Milestone 24 implementation, not amended in this pass** |
| 6 | M25 "real multi-year dataset acquisition" vs. existing roadmap | Aligned. DOC-40's First Real-Data Validation Plan already anticipates exactly this precondition. | **Resolved — no conflict** |
| 7 | "Continuous worker and scheduler" — new capability | No existing prohibition, no existing design (DOC-05's roadmap has no scheduler concept; Temporal is deferred to Phase 7, PD-11, and is a different, heavier mechanism). | **Resolved by ADR-0028 (Milestone 26, `docs/44`): a new, common-only thin module (`research_scheduler`), not a `pipeline` extension.** Builds the deterministic single tick (`run_once()`) only; the repeating daemon *loop* around it remains a separate, not-yet-built item (§11). |

## 10. Ownership and Dependency Boundaries — Master Table (planned additions to DOC-03 §3/§4)

| Module | Schema | May import | Forbidden | Status |
|---|---|---|---|---|
| `portfolio` | `portfolio` | `common`, `risk`, `edge`, `registry`, `audit` | `api`, `ai_gateway`, `strategies` internals, `signals`, `pipeline`, `knowledge_graph`, `meta_research`, `research_governance` | PLANNED, M24 |
| `knowledge_graph` | `knowledge_graph` | `common`, `research`, `discovery`, `feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`, `marketdata` (pull-based sync, ADR-0027) | everything else, directly | **IMPLEMENTED, M25** (ADR-0027; refines the original `common`-only push design — see §4) |
| `meta_research` | `meta_research` | `common`, `discovery`, `edge`, `challenger`, `research` (`allow_indirect_imports`) | `api`, `ai_gateway`/`research_governance`, `risk`, `strategies`, `pipeline`, `signals`, `portfolio`, `marketdata`, `intelligence` | PLANNED, not yet built (§11 — "M28" is now `hypothesis_engine`, ADR-0030; this item no longer sits at a fixed number) |
| Research AI Governor (`research_governance` or `ai_gateway`) | TBD (§9 open question) | `common`, `registry`, `discovery`, `edge`, `feature_mining`, `knowledge_graph`, `meta_research` | `risk`, `strategies`, `pipeline`, `signals` | PLANNED, not yet built; **home undecided** (§11 — "M29" is now `validation_evidence_engine`, ADR-0031; this item no longer sits at a fixed number) |

Full DOC-03 §2/§3/§4 text amendments (module-map diagram, responsibility table rows, import matrix rows) are applied in the same pass as this document — see task tracking; DOC-03 itself is marked PLANNED for these rows until each module's own milestone lands.

## 11. Revised Milestone Roadmap (authoritative; overrides any prior proposed ordering)

**Amendment (ADR-0027, Milestone 25; ADR-0028, Milestone 26; ADR-0029, Milestone 27; ADR-0030, Milestone 28; ADR-0031, Milestone 29; ADR-0032, Milestone 30; ADR-0033, Milestone 31; ADR-0034, Milestone 32; ADR-0035, Milestone 33; ADR-0036, Milestone 34; ADR-0037, Milestone 35; ADR-0038, Milestone 36; ADR-0039, Milestone 37; ADR-0040, Milestone 38; ADR-0041, Milestone 39; ADR-0042, Milestone 40; ADR-0043, Milestone 41; ADR-0044, Milestone 42; ADR-0045, Milestone 43; ADR-0046, Milestone 44; ADR-0047, Milestone 45; ADR-0048, Milestone 46):** twenty-two reorderings/insertions have now happened in a row (Knowledge Graph built ahead of dataset acquisition; the Research Scheduler built ahead of it again; Relationship Discovery built next; the Hypothesis Engine built after that; the Validation & Evidence Engine built after that; the Monte Carlo & Scenario Engine built after that; the Behavioural Finance Engine built after that; the Market Universe & Cross-Market Intelligence foundation built after that; the Research Experiment Registry built after that; the Strategy Evolution Engine built after that; the Alpha Discovery Engine built after that; the Research Orchestrator — a second "orchestrator"-shaped module alongside `research_scheduler`, built next; the Portfolio Intelligence *foundation* module (`portfolio_intelligence`) — a second, unrelated module sharing M24's own "Portfolio Intelligence" name, built next; the Decision Engine built next; the Analytics Framework built next; Correlation Analysis — the Analytics Framework's own first real quantitative capability, extending M39 rather than founding a new module — built next; Cointegration Analysis — the Analytics Framework's second real quantitative capability, extending M39 again — built next; Lead/Lag Analysis — the Analytics Framework's third real quantitative capability, extending M39 a third time and introducing temporal ordering for the first time — built next; Regime Detection — the Analytics Framework's fourth real quantitative capability, extending M39 a fourth time and the first to classify a single series rather than a pairwise relationship — built next; the Edge Lifecycle Manager — the first milestone in this run to extend `research` itself rather than `analytics`, and a second, severe naming collision against the already-existing `aurum_core.edge` module — built next; the Opportunity Ranking Engine — a second `research` subpackage alongside `edge_lifecycle`, and the most literal naming collision this arc has produced (the exact phrase "Opportunity Ranking Engine" is `pipeline.ranking`'s own, pre-existing Milestone 5 self-description) — built next; the Autonomous Research Orchestrator — a third `research` subpackage, and a genuine three-way naming/conceptual disambiguation against `research_scheduler` (M26) and `research_orchestrator` (M36), the first subpackage in this run to integrate with two sibling subpackages at once — built last). **`portfolio_intelligence` (M37) is not a rename or successor of M24's `portfolio`** — see the M37 row below and ADR-0039 Context for the full disambiguation. **`decision_engine` (M38) is not a rename or successor of `pipeline`'s own `decisions` schema** — see the M38 row below and ADR-0040 Context for the full disambiguation. **`analytics` (M39) implements no statistical algorithm at all** — not a duplicate of `feature_mining`/`execution_analysis`/any `*.metrics` module, each of which computes real numbers this module never does — see the M39 row below and ADR-0041 Context for the full disambiguation. **`analytics.correlation` (M40) is the first milestone in this run of fifteen/sixteen to extend an existing module rather than found a new one** — no new schema, no new role, no new import contract; see the M40 row below and ADR-0042 Context for the full disambiguation against `relationship_discovery`'s own Pearson/Spearman implementation. **`analytics.cointegration` (M41) is the second consecutive milestone to extend `analytics` rather than found a new one**, and tests a long-run equilibrium relationship rather than a contemporaneous one — no new schema, no new role, no new import contract; see the M41 row below and ADR-0043 Context for the full disambiguation against `relationship_discovery`'s own unfulfilled `CointegrationTest` Protocol. **`analytics.lead_lag` (M42) is the third consecutive milestone to extend `analytics` rather than found a new one**, and is the first in this arc where the direction of time is itself a first-class output — no new schema, no new role, no new import contract; see the M42 row below and ADR-0044 Context for the full disclosure that its three named methods share one underlying computation. **`analytics.regime` (M43) is the fourth consecutive milestone to extend `analytics` rather than found a new one**, and is the first in this arc to classify a single caller-supplied series rather than a pairwise relationship — no new schema, no new role, no new import contract; see the M43 row below and ADR-0045 Context for the full disambiguation against `intelligence.RegimeEngine`, the real, unrelated live-pipeline classifier. **`research.edge_lifecycle` (M44) extends `research` itself for the first time in this run** — no new schema, no new role, no new import contract; see the M44 row below and ADR-0046 Context for the full disambiguation against `aurum_core.edge`, a structurally unrelated, already-existing module whose own import contract makes a reverse import path a genuine cycle, not merely a naming confusion. **`research.opportunity_ranking` (M45) extends `research` a second time, alongside `edge_lifecycle`** — no new schema, no new role, no new import contract; see the M45 row below and ADR-0047 Context for the full disambiguation against `pipeline.ranking`, a structurally unrelated, already-existing live single-cycle decision function sharing the exact phrase "Opportunity Ranking Engine." **`research.autonomous_orchestrator` (M46) extends `research` a third time, alongside `edge_lifecycle`/`opportunity_ranking`, and is the first subpackage in this run to integrate with two sibling subpackages at once** — no new schema, no new role, no new import contract; see the M46 row below and ADR-0048 Context for the full three-way disambiguation against `research_scheduler` (M26) and `research_orchestrator` (M36). Renumbering the *not-yet-built* tail of this table every time proved to be pure churn — from here on, **built** milestones keep a permanent number; **not-yet-built** items are listed in proposed relative order only, with no number reserved, since experience shows the user reorders this list freely and a pre-assigned number is never honoured by the time it's reached. Nothing below is abandoned by not having a number. **Note**: §2 and §9's original tables still cited fixed numbers ("M28" for `meta_research`, "M29" for the Research AI Governor) from before this renumbering discipline existed — both are now corrected to point here instead of to a specific number, since those numbers are now taken by different, already-built modules.

| Milestone | Scope | Depends on |
|---|---|---|
| **M24** (built) | Portfolio Intelligence foundation: `portfolio` module/schema, PIE-01–06/08–10 (correlation, exposure, concentration, allocation, optimisation, stress test, health), `risk` budget-source change (§3.6), **not** PIE-07/11 (VaR/ES, aggregate veto) until B-15's thresholds exist and the P-05 sequence amendment (§9 item 5) is separately ADR'd | None (foundation) |
| **M25** (built, reordered — ADR-0027) | Knowledge Graph foundation: `knowledge_graph` schema, 13 node/13 edge types, pull-based sync over `research`/`discovery`/`feature_mining`/`challenger`/`edge`/`execution_analysis`/`portfolio`/`marketdata` (`docs/43`) | M24 (reads `portfolio`'s correlation/allocation events); existing `research`/`discovery`/`edge`/`challenger`/`marketdata`/`feature_mining` |
| **M26** (built, reordered — ADR-0028) | Research Scheduler & Orchestrator foundation: `research_scheduler` schema, five research domains, deterministic priority/queue/lifecycle model, `ResearchJobExecutor` Protocol seam for future engines (`docs/44`). Resolves §9 item 7's "module-home" open question: a new, common-only thin module, not a `pipeline` extension. Builds the deterministic *tick*, not the continuous-worker *loop* (still not-yet-built, below) | None beyond `common` (self-contained) |
| **M27** (built, inserted — ADR-0029) | Relationship Discovery Engine foundation: `relationship_discovery` schema, six-state lifecycle (`candidate`→`validated`→`active`→`weakening`→`decayed`→`retired`), deterministic statistics (Pearson/Spearman/rolling/lagged correlation, z-score, spread statistics), `CointegrationTest`/`HalfLifeEstimator` interfaces with zero concrete implementations (`docs/45`) | None beyond `common` (self-contained) |
| **M28** (built, inserted — ADR-0030) | Hypothesis Engine foundation: `hypothesis_engine` schema (named to avoid colliding with the pre-existing `research.hypotheses`), six-state lifecycle (`proposed`→`accepted`→`under_validation`→`confirmed`/`rejected`→`archived`), evidence references stored/never dereferenced, closed-form priority engine (`docs/46`) | None beyond `common` (self-contained) |
| **M29** (built, inserted — ADR-0031) | Validation & Evidence Engine foundation: `validation_evidence_engine` schema (named to avoid colliding with the pre-existing `research.validation`), six-state lifecycle (`pending`→`running`→`passed`/`failed`→`rejected`→`archived`), six validation-type `Protocol` interfaces with zero concrete implementations, closed-form weakest-link evidence-grading cascade (`docs/47`) | None beyond `common` (self-contained) |
| **M30** (built, inserted — ADR-0032) | Monte Carlo & Scenario Engine foundation: `monte_carlo_scenario_engine` schema, a Simulation record model (five-state lifecycle) plus a Scenario Library (two-state lifecycle), seven simulation-type `Protocol` interfaces with zero concrete implementations, closed-form Decimal statistics (mean/median/stdev/percentile/drawdown/VaR/CVaR) — named fully to avoid conceptual confusion with the pre-existing `research.robustness`/`research.metrics.max_drawdown` (`docs/48`) | None beyond `common` (self-contained) |
| **M31** (built, inserted — ADR-0033) | Behavioural Finance Engine foundation: `behavioural_finance` schema, a five-state observation lifecycle with a mandatory review step before any verdict, evidence references (six kinds, extends `hypothesis_engine`'s five with `validation_record`) stored/never dereferenced, `observation_type`/`market_regime` both open strings — no naming collision, bare name kept (`docs/49`) | None beyond `common` (self-contained) |
| **M32** (built, inserted — ADR-0034) | Market Universe & Cross-Market Intelligence foundation: `market_universe` schema, a `Market` metadata registry plus a `Relationship` catalog through the same six-state lifecycle `relationship_discovery` uses (`discovered`→`validated`→`active`→`weakening`→`decayed`→`retired`), open `relationship_type`/evidence-`kind` vocabularies, no correlation/cointegration calculation or strength/sample-size gate — a deliberately separate entity from `relationship_discovery.Relationship` and from `marketdata.instrument_registry` (`docs/50`) | None beyond `common` (self-contained) |
| **M33** (built, inserted — ADR-0035) | Research Experiment Registry foundation: `research_registry` schema, the platform's first module-agnostic cross-cutting research ledger — a `ResearchExperiment` seven-state lifecycle (`created`→`running`→`completed`→`reviewed`→`approved`/`rejected`→`archived`, `archived` reachable from every non-terminal status) plus a separate one-to-many `ExperimentResult` entity with no lifecycle or event log of its own, open `source_module`/`outcome`/`validation_status`/`experiment_type` strings, opaque related-entity pointers never dereferenced — deliberately separate from `research.experiments` and `registry` (`docs/51`) | None beyond `common` (self-contained) |
| **M34** (built, inserted — ADR-0036) | Strategy Evolution Engine foundation: `strategy_evolution` schema, a `Strategy` seven-state lifecycle (`candidate`→`draft`→`under_review`→`validated`→`promoted`/`rejected`→`archived`, `archived` reachable from every non-terminal status) plus separate one-to-many `StrategyRevision` (module-computed revision numbers) and `StrategyEvaluation` entities, neither with a lifecycle of its own; open `result` string, opaque related-entity pointers never dereferenced except `parent_strategy_id` (validated to exist within the same schema) — deliberately separate from `strategies`, `registry.strategies`, `challenger`, and `discovery` (`docs/52`) | None beyond `common` (self-contained) |
| **M35** (built, inserted — ADR-0037) | Alpha Discovery Engine foundation: `alpha_discovery` schema, an `AlphaCandidate` seven-state lifecycle (`discovered`→`candidate`→`under_review`→`validated`→`approved`/`rejected`→`archived`, `archived` reachable from every non-terminal status) plus a separate, first-class `AlphaEvidence` entity (its own `EvidenceRepository`, the first evidence design in this arc not confined to an event payload) and a separate `AlphaAssessment` entity, neither with a lifecycle of its own; open `signal_type`/`assessment_result` strings, all four origin pointers opaque, never dereferenced — fulfils a future-consumer promise `market_universe`/`research_registry`/`strategy_evolution` each made; deliberately separate from `discovery` ("Alpha Laboratory") (`docs/53`) | None beyond `common` (self-contained) |
| **M36** (built, inserted — ADR-0038) | Research Orchestrator foundation: `research_orchestrator` schema, a `ResearchWorkflow` seven-state lifecycle (`created`→`queued`→`running`→`paused`→`completed`/`failed`→`archived`, `paused`→`running` an ADR-added resumable edge, `archived` reachable from every non-terminal status) plus a separate `WorkflowStep` entity (event-derived `pending`/`running`/`completed` status read from the parent workflow's shared event log — a first for a secondary entity in this arc) and a separate, purely declarative `WorkflowDependency` entity (queried via `list_outstanding_dependencies`, never automatically enforced); open `workflow_type`/`current_stage`/`step_name`/`source_module` strings — deliberately separate from `research_scheduler` ("Research Scheduler & Orchestrator Foundation," a flat job-priority queue) and `challenger.run_challenger_validation` (`docs/54`) | None beyond `common` (self-contained) |
| **M37** (built, inserted — ADR-0039) | Portfolio Intelligence *foundation* module (`portfolio_intelligence` schema — not to be confused with M24's own "Portfolio Intelligence foundation" `portfolio` schema, above; see ADR-0039 Context): a `Portfolio` five-state lifecycle (`created`→`active`→`under_review`→`approved`→`archived`, `archived` reachable from every non-terminal status) plus a separate `PortfolioPosition` entity (event-derived `active`/`removed` status read from the parent's shared event log — the second consecutive milestone with this pattern, after M36's `WorkflowStep`) and a separate `PortfolioRecommendation` entity (event-derived `generated`/`reviewed`/`accepted`/`rejected`/`archived` status); a cross-entity extension of M34's dual-role event pattern resolves two lifecycle gaps with zero additive event kinds — `RecommendationGenerated`/`RecommendationAccepted` conditionally advance the parent portfolio's own status, and `PortfolioArchived` sweeps every recommendation (never positions) to `archived`; open `asset_symbol`/`recommendation_type` strings, opaque `alpha_candidate_id`/`strategy_id` pointers never dereferenced — deliberately separate from `aurum_core.portfolio` (M24, real computed allocation/budgeting/exposure/correlation/concentration/health/stress/performance analytics for one implicit portfolio) (`docs/55`) | None beyond `common` (self-contained) |
| **M38** (built, inserted — ADR-0040) | Decision Engine foundation (`decision_engine` schema — not to be confused with `pipeline`'s own, unrelated `decisions` schema; see ADR-0040 Context): a `Decision` six-state lifecycle (`created`→`evaluating`→`recommended`→`approved`/`rejected`→`archived`, `archived` reachable from every non-terminal status) plus a separate `DecisionEvidence` entity (a fixed, single-value `attached` status, event-sourced from one event, no lifecycle diagram of its own — mirrors M32's `Market` precedent) and a separate `DecisionRecommendation` entity (event-derived `generated`/`reviewed`/`accepted`/`declined`/`archived` status); a cross-entity extension of M37's dual-role event pattern resolves the one lifecycle gap with zero additive event kinds — `RecommendationGenerated` conditionally advances `evaluating`→`recommended`, and `DecisionArchived` sweeps every recommendation (never evidence) to `archived`; unlike M37's `Portfolio.approved`, `DecisionApproved`/`DecisionRejected` are direct, dedicated operations; open `decision_type`/`evidence_type`/`recommendation` strings, caller-supplied `overall_confidence`/`evidence_grade` (never computed from evidence weight) — deliberately separate from `pipeline`'s `decisions` schema, `research.promotion.recommend_promotion`, `challenger`'s binary promotion verdict, and M37's `PortfolioRecommendation` (`docs/56`) | None beyond `common` (self-contained) |
| **M39** (built, inserted — ADR-0041) | Analytics Framework foundation (`analytics` schema — implements no statistical algorithm; see ADR-0041 Context): an `Analysis` five-state, strictly linear lifecycle (`created`→`registered`→`active`→`deprecated`→`archived`, `archived` reachable from every non-terminal status, no `OR` branch anywhere in its own diagram) plus a separate `AnalysisExecution` entity (event-derived `running`/`completed`/`failed`/`archived` status — the first secondary entity in this arc with no separate creation operation or `created_at` field, since `start_execution` both creates the row and fires its first event in one call) and a separate `AnalysisResult` entity (a fixed, single-value `recorded` status, event-sourced from one event, no lifecycle diagram of its own — mirrors M38's `DecisionEvidence` precedent); all nine named events map with zero additive kinds and no cross-entity dual-role logic needed at all — the second milestone with that property, after M36; `AnalysisArchived` sweeps every execution (never results) to `archived`, the third consecutive milestone with this exact asymmetry; `record_result` requires the parent execution already `completed`/`failed`; no operation is identity-gated — deliberately separate from `feature_mining`, `execution_analysis`, and every independently-reimplemented `*.metrics` module (`docs/57`) | None beyond `common` (self-contained) |
| **M40** (built, extends M39 — ADR-0042) | Correlation Analysis Engine: `analytics.correlation` subpackage, no new schema/role/import contract — real, deterministic Pearson/Spearman/Kendall-tau-b correlation; a `CorrelationAnalysis` five-state linear lifecycle (`pending`→`running`→`completed`→`superseded`→`archived`, `archived` reachable from every non-terminal status) reusing M39's `Analysis`/`AnalysisExecution`/`AnalysisResult` directly, plus a separate `CorrelationResult` and a separate `CorrelationHistory` supersession-lineage record (neither with a lifecycle of its own); p-value via seeded permutation test (extends `discovery.validation.run_permutation_test`'s pattern), confidence interval via seeded bootstrap resampling (extends `research.robustness.bootstrap_confidence_interval`'s pattern) — no closed-form special function (`erf`/t-distribution/hyperbolic-trig) exists anywhere in this codebase; `run_correlation` is the sole write operation, both creating and re-running a `CorrelationAnalysis`, advancing `completed`→`superseded` (sticky) on a second-or-later call and recording a `CorrelationHistory` link; five ADR-invented event kinds (no Events section given this milestone — first such gap since M26) — deliberately separate from `relationship_discovery`'s own Pearson/Spearman implementation (`docs/58`) | M39 (extends it directly) |
| **M41** (built, extends M39 — ADR-0043) | Cointegration Analysis Engine: `analytics.cointegration` subpackage, no new schema/role/import contract — real, deterministic Engle–Granger two-step test (OLS regression + Dickey–Fuller statistic on residuals) and a real, deterministic standalone Residual Stationarity Assessment (the same Dickey–Fuller statistic on a caller-supplied series directly, no regression step), plus a named, zero-implementation `PhillipsOuliarisTest` Protocol; a `CointegrationAnalysis` five-state linear lifecycle (`pending`→`running`→`completed`→`superseded`→`archived`, `archived` reachable from every non-terminal status, same monotonic-status-index derivation M40 introduced) reusing M39's `Analysis`/`AnalysisExecution`/`AnalysisResult` directly, plus a separate `CointegrationResult` and a separate `CointegrationHistory` supersession-lineage record that additionally denormalizes both sides' own `cointegration_detected` boolean (whether the verdict itself flipped, a genuine extension beyond `CorrelationHistory`'s shape); critical values and p-value via seeded Monte Carlo simulation of each test's own null distribution using Rademacher (±1) innovations — a two-independent-random-walk spurious-regression null for `engle_granger`, a single-random-walk unit-root null for `residual_stationarity` — rather than a hardcoded MacKinnon table, extending M40's own "no closed-form special function exists anywhere in this codebase" resolution; the Engle–Granger cointegrating coefficient's confidence interval is seeded bootstrap resampling (`None` for the other two methods); `run_cointegration_analysis` is the sole write operation, both creating and re-running a `CointegrationAnalysis`, advancing `completed`→`superseded` (sticky) on a second-or-later call and recording a `CointegrationHistory` link; five ADR-invented event kinds (no Events section given this milestone, mirrors M40); deliberately separate from `relationship_discovery`'s own unfulfilled `CointegrationTest` Protocol and independently reimplemented from `analytics.correlation`'s own statistics despite sharing a schema (`docs/59`) | M39 (extends it directly) |
| **M42** (built, extends M39 — ADR-0044) | Lead/Lag Analysis Engine: `analytics.lead_lag` subpackage, no new schema/role/import contract — a real, deterministic Cross-Correlation Function (bidirectional lag sweep), a directional Lag Sweep Analysis (non-negative-lag-only sweep), and Maximum Correlation Lag Detection, disclosed as sharing one underlying CCF computation rather than three distinct algorithms; a `LeadLagAnalysis` five-state linear lifecycle (`pending`→`running`→`completed`→`superseded`→`archived`, `archived` reachable from every non-terminal status, same monotonic-status-index derivation M40/M41 introduced) reusing M39's `Analysis`/`AnalysisExecution`/`AnalysisResult` directly, plus a separate `LeadLagResult` and a separate `LeadLagHistory` supersession-lineage record that denormalizes both sides' own `best_lag` and `correlation_at_best_lag`; statistical significance (p-value) via seeded permutation test and confidence interval via seeded bootstrap resampling, both computed on the paired subset at the identified best lag — extending M40's own "no closed-form special function exists anywhere in this codebase" resolution a second time; a fixed, documented lead/lag sign convention (`lag ≥ 0` ⇒ series A leads, `lag < 0` ⇒ series B leads, deterministic tie-break); `run_lead_lag_analysis` is the sole write operation, both creating and re-running a `LeadLagAnalysis`, advancing `completed`→`superseded` (sticky) on a second-or-later call and recording a `LeadLagHistory` link; five ADR-invented event kinds (no Events section given this milestone, mirrors M40/M41); the first milestone in this arc where the direction of time is itself a first-class output; independently reimplemented from `analytics.correlation`'s/`analytics.cointegration`'s own statistics despite sharing a schema; Granger causality/transfer entropy/dynamic time warping named only as future extension seams, not implemented (`docs/60`) | M39 (extends it directly) |
| **M43** (built, extends M39 — ADR-0045) | Regime Detection Engine: `analytics.regime` subpackage, no new schema/role/import contract — real, deterministic Volatility/Trend/Momentum Regime Detection plus a composite Market State Classification (all four independently reimplemented `Decimal`-only statistics — sample stdev of simple returns, a normalized OLS slope, a first-half/second-half average-absolute-return ratio), disclosed as sharing the composite's own priority-ordered decision tree with the separately-named Regime Transition Detection method rather than a sixth distinct algorithm; a `RegimeAnalysis` five-state linear lifecycle (`pending`→`running`→`completed`→`superseded`→`archived`, `archived` reachable from every non-terminal status, same monotonic-status-index derivation M40/M41/M42 introduced) reusing M39's `Analysis`/`AnalysisExecution`/`AnalysisResult` directly, plus a separate `RegimeResult` and a separate `RegimeHistory` supersession-lineage record that denormalizes both sides' own `regime_classification` and `confidence`; unlike M40/M41/M42, `RegimeAnalysis` classifies one single caller-supplied `dataset_reference`/series rather than a pair, since regime detection is inherently about one series' own state, not a relationship between two; `transition_detected`/`transition_strength` are derived purely by comparing this run's classification/confidence against the previous run's own (`0`/`False` on a first run) rather than an internally split window, needing no seeded permutation test or bootstrap resampling at all this milestone, since `Confidence` is a closed-form distance-from-threshold computation, not a resampled statistic — the first quantitative `analytics.*` subpackage with this property; `run_regime_analysis` is the sole write operation, both creating and re-running a `RegimeAnalysis`, advancing `completed`→`superseded` (sticky) on a second-or-later call and recording a `RegimeHistory` link; five ADR-invented event kinds (no Events section given this milestone, mirrors M40/M41/M42); deliberately separate from `intelligence.RegimeEngine` (M3/M9, the real, unrelated live-pipeline classifier using ADR-0002's own, different ten-regime two-tier taxonomy, feeding `pipeline`/`strategies` via `aurum_contracts.RegimeRecord`) — neither module imports the other (`docs/61`) | M39 (extends it directly) |
| **M44** (built, extends `research` — ADR-0046) | Edge Lifecycle Manager: `research.edge_lifecycle` subpackage, no new schema/role/import contract (extends `research`'s own existing schema/role since Milestone 3, not `analytics`) — a deterministic `Edge` seven-state, strictly linear lifecycle (`candidate`→`validated`→`active`→`monitoring`→`weakening`→`under_review`→`retired`, `retired` reachable from every non-terminal status via one universal `retire_edge()`, filling the role `archived` played in every M40-43 precedent since the instruction's own terminal state already serves that purpose) plus a separate `EdgeEvidence` entity (immutable, opaque `analysis_type`/`analysis_reference` pointers into `analytics.correlation`/`.cointegration`/`.lead_lag`/`.regime` or any future analysis type, never dereferenced — genuinely required, not just conventional, since `research` importing `analytics` risks no cycle but importing `aurum_core.edge` would, and the design keeps both out equally) and a separate `EdgeHealth` entity (immutable, versioned snapshots: caller-supplied confidence/stability/regime-consistency — mirroring `decision_engine.DecisionEvidence`'s own "caller-supplied, never computed from evidence" precedent — plus an internally-derived `durability` blend of `validation_success` (a saturating function of accumulated evidence count) and `historical_persistence` (a saturating function of edge age), combined via configurable weights summing to exactly 1 into the overall `health_score`); all nine named events map directly from the instruction's own Events section, the first fully-specified Events list since Milestone 39; `Active → Monitoring` is the one ADR-invented promotion rule, resolving the sole gap in the instruction's own five stated Promotion Rules (the first health evaluation recorded against an Active edge automatically starts monitoring); deliberately, structurally separate from `aurum_core.edge` (Milestone 16/17, a raw per-trade-outcome observation fact table) — no import path either direction, since that module already imports `research` and the reverse would cycle (`docs/62`) | None beyond `research` itself (self-contained) |
| **M45** (built, extends `research` — ADR-0047) | Opportunity Ranking Engine: `research.opportunity_ranking` subpackage, no new schema/role/import contract (a second `research` subpackage alongside `edge_lifecycle`) — a deterministic `Opportunity` five-state lifecycle (`pending`→`evaluated`→`ranked`→`superseded`→`archived`, `archived` reachable from every non-terminal status via one universal `archive_opportunity()`, `evaluated`→`superseded` a legal direct skip when a newer sibling evaluation arrives before the older one was ever ranked) plus a separate `OpportunityScore` entity (immutable, one weighted composite score per opportunity — six of seven named ranking inputs read directly from `edge_lifecycle`'s own already-computed `EdgeHealth`/`EdgeEvidence` facts rather than re-demanded from a caller, the seventh — Regime Compatibility — caller-supplied since no live "current regime" query exists anywhere in this platform; every component/weight stored in an open, JSONB-backed map, genuinely schema-modification-free for future inputs) and separate `OpportunityRanking`/`OpportunityRankingHistory` entities (immutable per-batch-ranking-pass snapshots, `rank`/`overall_score`/`confidence`/`ranking_version` — repeatable `OpportunityRanked` firing across passes — plus a dedicated denormalized rank/score-delta log, the one structural addition beyond M44's own event-log-suffices precedent); all five named events map directly from the instruction's own Events section; deliberately, structurally separate from `aurum_core.pipeline.ranking` (Milestone 5, also self-titled "Opportunity Ranking Engine" — a live, single-cycle, explicitly-unweighted lexicographic tie-break ranking of trade setups, never persisted) — no import path either direction (`docs/63`) | None beyond `research` itself (self-contained, reuses its own sibling `edge_lifecycle`) |
| **M46** (built, extends `research` — ADR-0048) | Autonomous Research Orchestrator: `research.autonomous_orchestrator` subpackage, no new schema/role/import contract (a third `research` subpackage alongside `edge_lifecycle`/`opportunity_ranking`) — a deterministic `ResearchTask` six-state lifecycle (`queued`→`scheduled`→`running`→`completed`→`superseded`→`archived`, `archived` reachable from every non-terminal status via one universal `archive_task()`, `scheduled`→`superseded` a legal direct skip) plus a separate `ResearchQueue` entity (immutable per-queue-computation-pass snapshots, mirrors `OpportunityRanking`'s shape) and separate `ResearchSchedule`/`ResearchExecution` entities (each immutable, exactly one per task — `ResearchExecution.outcome` carries the success/failure verdict the six-state lifecycle itself has no room for); the first subpackage in this arc to integrate with two sibling subpackages simultaneously, computing a bounded `[0, 1]` weighted priority score from real Edge Health/Opportunity Rank/Validation Age/Evidence Freshness facts (read directly from `edge_lifecycle`/`opportunity_ranking`) plus a caller-supplied Regime Change signal (reusing `research_scheduler`'s own identical precedent) and an internally-computed Historical Failure Count; all six named events map directly from the instruction's own Events section; this module never imports `aurum_core.analytics` and defines no injectable execution `Protocol` — execution is reported back via `start_task_execution`/`complete_task_execution`, never invoked, per the instruction's own "what/when/why, never how" scheduling philosophy; deliberately, structurally separate from `aurum_core.research_scheduler` (Milestone 26, a flat unbounded-additive-score domain queue) and `aurum_core.research_orchestrator` (Milestone 36, a generic dependency-aware multi-step workflow coordinator) — no import path to or from either (`docs/64`) | None beyond `research` itself (self-contained, reuses its own siblings `edge_lifecycle`/`opportunity_ranking`) |
| *(not yet built)* | Real multi-year dataset acquisition and end-to-end research run (activates DOC-40's plan against genuine data) | B-01 (materially informed, not resolved, by ADR-0024) |
| *(not yet built)* | Continuous worker/scheduler *loop* — repeatedly calls `research_scheduler.ResearchScheduler.run_once()` (M26) on an interval; can also drive scheduled Knowledge Graph sync runs | M25, M26 |
| *(not yet built)* | EventBus lifecycle-event producers added to `discovery`/`edge`/`challenger`/`portfolio`/`meta_research`, converting the Knowledge Graph's sync from pull-based (M25) to genuinely event-sourced, per `docs/41` §4's original design | M25, continuous worker |
| *(not yet built)* | Meta-Research Engine: `meta_research` schema, MRE-01–04 | Reads KG for context; strictly only needs `discovery`/`edge`/`challenger`/`research` directly — KG is a convenience, not a hard dependency |
| *(not yet built)* | Research AI Governor: RAG-01–07, module-home decision resolved. Natural first consumer of `research_scheduler.inspect_queue()`/`enqueue()` (`docs/44` §7) | Meta-Research Engine |
| *(not yet built)* | First governed AI research pilot: one hypothesis proposed by the Governor, run end-to-end through the existing human-gated pipeline | Research AI Governor |
| *(not yet built)* | Outcome-to-learning loop: lifecycle automation + outcome→learning link (§7) | M24, Meta-Research Engine, Governor |
| *(later)* | Microstructure, execution optimisation, cross-market expansion, UI, live broker execution | Unchanged from DOC-05's existing Phase 9 and beyond |

## 12. Acceptance Criteria for This Document

- [ ] AC-41-1: Every PIE/MRE/RAG responsibility maps to a named deterministic mechanism — no entry says "ML" or "the AI decides."
- [ ] AC-41-2: Every new module's import contract (§3.6, §4.5, §5.4, §6.4) is stated as an addition to, never a contradiction of, DOC-03 §4.
- [ ] AC-41-3: Every contradiction in §9 is labelled Resolved or Unresolved — none silently dropped.
- [ ] AC-41-4: No subsystem in this document has a migration, a schema, or an import-linter contract actually present in the repository as of Milestone 23's completion — verified by `find apps/core/src/aurum_core -maxdepth 1 -type d` showing no `portfolio`/`knowledge_graph`/`meta_research` directory.
- [ ] AC-41-5: §11's milestone order matches ADR-0025 verbatim.

## 13. Traceability

| Section | Amends/creates | Tests (future) |
|---|---|---|
| §3 Portfolio | New DOC-03 §2/§3/§4 rows (§10) | T-SCHEMA, T-VETO (extended), new T-PORTFOLIO class |
| §4 Knowledge Graph | New DOC-03 §5.2 event producers | T-LINEAGE (extended: KG rows trace to source events) |
| §5 Meta-Research | New DOC-03 §3/§4 rows | T-INT (research-cycle metrics completeness) |
| §6 Governor | New DOC-03 §4 row (home TBD) | T-SCHEMA (RAG-02 hallucination-prevention contract test, mirroring P-04's T-SCHEMA) |
| §9 Reconciliation | DOC-01 §7 (B-15), future P-05/§5.3/§8 amendment ADR | — |

---
*End of DOC-41.*
