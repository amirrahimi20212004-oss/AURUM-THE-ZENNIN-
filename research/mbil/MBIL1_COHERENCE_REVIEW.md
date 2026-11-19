# MBIL-1 Final Architecture Coherence Review (2026-11-19)

**Authority.** Owner message "MBIL-1 revision 1.1 reviewed … conduct one final architecture coherence review".

**Not done.**
* Nothing implemented; MTI-01 not executed.
* No protected data, no purchase, no frozen research altered.
* Inputs were code and documents only.

**Revision preservation.** The proposal was edited in place for v1.1, so v1.0 is now also kept as its own file,
`MBIL1_ARCHITECTURE_PROPOSAL_v1_0.md`, restored byte-for-byte from commit `7678f46`.

| File | Verified against |
|---|---|
| `MBIL1_ARCHITECTURE_PROPOSAL_v1_0.md` | Matches `FREEZE_RECORD_MBIL1.json` (v1.0) |
| `MBIL1_ARCHITECTURE_PROPOSAL.md` (current) | Matches `FREEZE_RECORD_MBIL1_v1_1.json` |

Neither record was modified.

## Verdict

**GO for a narrowly scoped first implementation; NO-GO for building the full seven-component architecture now.**

The seven components form one coherent system **only if four corrections are adopted before any code is written:**
* **C1** one factorised state ontology (§3);
* **C2** MTI as a distinct capability layered on state intelligence, not the existing `Transition` label (§2);
* **C3** single ownership of each concept and record type (§4–§5);
* **C4** structural leak barriers (§6).

The smallest useful first implementation is **SUI-1, the State & Transition Observatory** (§10). It demonstrates
value with no outcome data, using held data at $0. It needs separate authorisation, as does MTI-01.

---

## 1. Are the seven components one system?

**Mostly yes, with three overlaps that must be resolved.**

| Overlap | Problem | Resolution |
|---|---|---|
| BRE vs MSE (both describe "compression" and "expansion") | Two definitions of one market property | **BRE emits discrete events** (instants or intervals: breach, failure, displacement). **MSE emits continuous state** (a value per evaluation). A concept is owned by exactly one. Volatility contraction/expansion is MSE-owned; displacement is BRE-owned. Events may be **evidence** for transitions, never a second state definition |
| HDE vs EEE (both touch hypotheses) | Two writers of the hypothesis record | HDE writes **drafts** (status PROPOSED) only. EEE alone freezes, executes and writes the ledger |
| Market Memory vs EEE ledger vs `research_registry` vs `knowledge_graph(_engine)` | Four "memories" | **EEE ledger** = facts about tests (what was run, results, α spent). **Memory** = scoped findings that *cite* ledger rows. `research_registry` is the platform home of the ledger; the lab CSV is its current source. `knowledge_graph_engine` is the Memory store (`knowledge_graph` stays as is; not used by MBIL) |

**Unnecessary infrastructure, removed from the plan:**
* a new MBIL decision layer (reuse `decision_engine`, `decision_graph`, `risk`; the IDL is only an evidence-tier gate
  plus briefing);
* a new graph database (`GraphStore` seam);
* a new regime engine (reconcile instead);
* AI journal tagging now (wait for `ai_gateway`);
* online FDR before any confirmatory test exists (keep Bonferroni-K; build the online account when the first
  confirmatory family is frozen).

## 2. Market State Intelligence (MSI) vs Market Transition Intelligence (MTI)

| | `RegimeEngine` `Transition` state (existing) | MTI (proposed) |
|---|---|---|
| What it is | A **bookkeeping label**: the previous stable regime's exit fired and no successor is confirmed (DOC-17 §3.2 note (a), §7) | A **transition event** with its own lifecycle record |
| Granularity | One composite label | Per state dimension and timescale |
| Timing | One label per evaluation; no distinct first-signal time | **t₁** first detectable signal; **t₂** confirmation; **t₀** retrospective onset (labelled) |
| Evidence | `condition_trace` of the current evaluation | Evidence vector at t₁, kept with the event |
| Successor | Unknown until dwell is satisfied | Candidate successor at t₁ |
| Failure | Times out to `Uncertain` (RP-21) | FAILED_REVERTED / FAILED_OTHER / CENSORED classification |
| Quality measurement | Flap rate only | Detection delay, false-alarm rate, missed transitions, failed share |
| Status | Implemented, thresholds unvalidated | Not built |

**Relationship.** MTI is a **consumer** of MSI:
* t₁ comes from MSI's **raw, pre-hysteresis** dimension signals;
* t₂ comes from MSI's **post-hysteresis** confirmation (dwell).

So MSI must expose both layers. Today `RegimeEngine` exposes only the hysteresis-filtered label plus
`condition_trace`. **The existing `Transition` state is one input to MTI, never evidence that MTI exists.**

## 3. The three regime definitions and a canonical shared state ontology

### 3.1 What exists

| | `intelligence.RegimeEngine` (DOC-17 / DOC-10) | `analytics.regime` (docs/61, ADR-0045) | `mr1/conditions.py` (lab) |
|---|---|---|---|
| Output | One of 10 regimes (8 active): Bull/Bear Trend, Bull/Bear Expansion, Balanced Range, Compression, Transition, Uncertain (+ Tier-B disabled) | Per dimension: volatility high/low; trend trending/range_bound; momentum expansion/contraction. Plus a six-way priority composite | Governed raw label (no hysteresis) + long_trend up/down (252 sessions) + vol_state low/mid/high (1-year percentile) |
| Timescale | 15m primary + 1h EMA (written for XAU/USD) | One window per run | Session |
| Memory | Hysteresis, dwell, transition timeout, flap rate | None ("transition" = differs from the previous run) | None (stateless) |
| Thresholds | Research defaults, **unvalidated** | Hard-coded (2% volatility, 10% trend) | Governed defaults on a session scale, **unvalidated** |
| Strength to keep | Bookkeeping states; stability machinery; condition traces | **Separate dimensions** (vol vs trend vs momentum) | **Multiple timescales**; point-in-time percentile; roll handling |
| Weakness | Single label hides dimensions; priority order masks co-occurring properties | The composite discards dimensions (trend masks vol); run-to-run "transition"; not time-indexed | No stability layer |

### 3.2 Conflicting terms (resolved by renaming in the canonical ontology, not by editing the existing modules)

| Term | Existing meanings | Canonical treatment |
|---|---|---|
| "expansion" | (a) RegimeEngine Bull/Bear Expansion = violent *directional* repricing; (b) analytics `momentum_expansion` = rising mean absolute return; (c) TPI displacement | (a) → `directionality=strong` × `vol_level=high`. (b) → `vol_change=expanding`. (c) stays a BRE event |
| "transition" | (a) RegimeEngine bookkeeping state; (b) analytics run-to-run label change; (c) MTI event | (a) → `stability=transitioning`. (b) → not used. (c) → TransitionEvent |
| "range / balance" | Balanced Range (rotation between boundaries); `range_bound` (low slope); Compression (contracting range) | `directionality=balanced` is separate from `vol_change=contracting` |
| "confidence" | RegimeEngine `scores` (not a probability); analytics distance-from-threshold; MTI margin | Called **margin** everywhere unless calibrated and labelled as a probability |

### 3.3 Canonical ontology: a factorised state vector plus projections

A **StateVector** is evaluated per instrument × timescale ∈ {15m, session, multi-session (≈ 252)}. Every dimension is
computed point-in-time, with its own raw signal and its own hysteresis.

| Dimension | Values | Raw signal sources (reused) |
|---|---|---|
| `vol_level` | low / normal / high / insufficient | analytics volatility; mr1 1-year percentile; RegimeEngine expansion ratio (TR/ATR) |
| `vol_change` | contracting / stable / expanding | RegimeEngine compression ratio (rolling_range/ATR); analytics momentum ratio |
| `directionality` | up / down / balanced (with strength weak / strong) | RegimeEngine trend strength (\|close − EMA\|/ATR); analytics normalised slope; mr1 long_trend |
| `liquidity` | normal / stressed / **unavailable** | mbp-1 only (spread, top-of-book size); otherwise unavailable (a PROXY may be shown, labelled) |
| `stability` | stable / transitioning / uncertain / insufficient_data | RegimeEngine hysteresis and dwell machinery, applied per dimension |

**Projections** are deterministic, versioned mappings of the StateVector. They keep every existing consumer working:

| Projection | Mapping (examples) | Lossy? |
|---|---|---|
| Governed 10-regime label | up/strong + vol normal → Bull Trend; up/strong + vol high + expanding → Bull Expansion; contracting + low/normal vol + balanced → Compression; balanced + stable → Balanced Range; stability=transitioning → Transition; uncertain → Uncertain | Yes (dimensions collapse). Disclosed per projection version |
| analytics six-way | Same priority tree as docs/61, applied to the vector | Yes |
| mr1 labels | long_trend = directionality @ multi-session; vol_state = vol_level @ session | No |

Nothing is discarded. The existing modules keep running unchanged. The canonical vector is new. Equivalence tests
(projection vs existing output on the same inputs, §8) show where they agree and why they differ. Adopting this needs
**one ADR** (a canonical state contract) before implementation.

## 4. Boundaries and interfaces: TPI, Behaviour Recognition, Market Memory, Hypothesis Discovery

```
                 detectors registered (frozen)            cohort annotations (INFERRED)
TPI programme ──────────────────────────► BRE ◄──────────── TPI inference module
     │  studies (frozen specs)              │ events, relations, episodes (as_of)
     └──────────────► EEE ◄─────────────────┘
                       │ ledger rows (facts about tests)
                       ▼
                 Market Memory ──(scoped findings, as_of, advisory)──► HDE ──(drafts only)──► EEE
```

| Interface | Direction | Contract |
|---|---|---|
| `BRE.register_detector(spec, freeze_record)` | TPI → BRE | TPI v1 detectors registered **unchanged** (hash = Stage I catalogue). A change = a new version |
| `BRE.events(detector@ver, instrument, as_of, filters)` | BRE → all | Returns events with `t_event ≤ as_of`. Labels attached |
| `TPI.annotate(event_id) → CohortAnnotation` | TPI → own store | INFERRED fields (cohort, tv proxies) live in a TPI-owned table referencing `event_id`. **TPI never writes BRE tables** |
| `EEE.freeze / run / record` | TPI, HDE → EEE | Only EEE writes ledger rows and outcome-evaluation results |
| `Memory.record_finding(ledger_refs, scope, learned_at, limits, revisit)` | EEE → Memory | A finding must cite ledger rows. Memory never cites a run that is not in the ledger |
| `Memory.query(context, as_of)` | Memory → HDE, IDL | Advisory only; invisible before `learned_at`; scope rules |
| `HDE.propose(...) → HypothesisDraft` | HDE → EEE | Must reference detectors by `id@version`, declare mechanism, cohort, controls, falsification and exposure. **HDE cannot change detectors or memory** |

**Forbidden edges** (enforced by import contracts):
* Memory → BRE;
* HDE → BRE parameter changes;
* any component → the outcome store, except the EEE evaluator;
* TPI → MSE thresholds.

## 5. Duplications, conflicts, unnecessary infrastructure, missing dependencies

**Duplicated functionality in the existing code.** Each was deliberately disambiguated by ADR. MBIL **chooses one per
role and deletes nothing.**

| Role | Existing candidates | MBIL canonical choice |
|---|---|---|
| State / regime | `intelligence.RegimeEngine`, `analytics.regime`, `mr1.conditions` | New StateVector + projections (§3) |
| Knowledge store | `knowledge_graph`, `knowledge_graph_engine`, `mr1/knowledge.py` | `knowledge_graph_engine` (store) + `mr1` rules (visibility, scope) |
| Hypotheses | `hypothesis_engine`, `research.hypotheses` (data gate), `hypothesis_generation` | `hypothesis_engine` (records); `research.hypotheses` gate kept; generation = HDE drafts |
| Validation | `validation_science`, `validation_evidence_engine`, `research.validation`, `validation_intelligence` | `validation_science` (statistics) + `validation_evidence_engine` (grades); others untouched |
| Ledger | Lab `EXPERIMENT_REGISTRY.csv`, `research_registry` | The CSV stays the append-only source until registry v2; `research_registry` is the promotion target |
| Edge health / decay | `edge`, `edge_intelligence`, `research.edge_lifecycle`, `validation_science.monitoring` | `edge_intelligence` decay/health + `validation_science` decay for the reliability monitor |
| Point-in-time data | `marketdata` (L0–L3), `mr1/pit_store` | `marketdata` extended with availability time. `mr1` is the prototype, **not a third store** |

**Conflicting definitions** (beyond §3.2):
* Two value-area definitions: separate families, canonical TPI episode definition.
* Session definitions: docs/07 FX/XAU sessions vs futures RTH/Globex; MBIL needs a futures session contract.
* Volatility units: TPI u30/u1 vs ATR(14); declared as distinct measures, not interchangeable.

**Missing dependencies** (must exist before the components that need them):

| Dependency | Needed by |
|---|---|
| D1 futures session/roll contract | MOE, every component |
| D2 availability-time stamping in MOE | All `as_of` queries |
| D3 a separate outcome store with an evaluator-only writer | Any P-stage work, Memory episode outcomes |
| D4 the canonical state ADR | MSE, MTI |
| D5 a synthetic regime-switch generator | MTI tests |
| D6 the exposure ledger | EEE, MTI |
| D7 a point-in-time news calendar | News-conditioned work (**not held**) |
| D8 order-flow coverage at scale | Liquidity dimension, TPI footprints (**not held**) |

## 6. Leak analysis: retrospective onsets, outcomes and confirmations

| Leak path | Risk | Structural barrier | Test |
|---|---|---|---|
| **t₀ retrospective onset** → features / state / detectors | Real-time claims built on full-window knowledge | Stored in a separate `retro_labels` store. Its `available_time` = actual computation time (always later than the window), so `as_of(T)` for any historical T excludes it by construction. Readable only by the detection-quality evaluator (import contract) | AST import ban; `as_of` returns zero retro rows for T < computation time; a mutation test injects t₀ and checks no feature changes |
| **Confirmation t₂** leaking to t ∈ [t₁, t₂) | An earlier record that "knows" it will be confirmed | TransitionEvents are **versioned per status change**: CANDIDATE at t₁, then CONFIRMED / FAILED appended at t₂ / t_fail with their own `available_time`. No denormalised final status on earlier versions | `as_of(t₁ + δ)` returns CANDIDATE; truncation test on t₁ < T < t₂ |
| **Future outcomes** → inputs | Classic look-ahead | Outcome store written only by the evaluator, `available_time` = horizon end. Inputs may read only outcomes of **earlier** events with `available_time ≤ T` (e.g. memory of past episodes) | Import contract; `as_of` tests; perturbing future outcomes leaves inputs unchanged |
| **Full-sample cut-points** (terciles) | Real-time strata built from full-sample quantiles. **Existing case:** R1 Stage 0 vol terciles and TPI Stage I.5 / II stratification used sample-wide cut-points (valid for outcome-blind counting, invalid as real-time inputs) | Any quantile used as an input must be point-in-time (trailing). Full-sample cut-points carry the RETROSPECTIVE label | Label CI; trailing-quantile unit tests |
| **Hysteresis / dwell** using future bars | Smoothing with look-ahead | Dwell counts only past evaluations (as RegimeEngine) | Truncation test |
| **Episode / control selection** on future events | Selection bias | Causal clustering (done) and causal control eligibility (Stage II) | Prefix-stability tests (exist) |
| **Detector tuning on evaluation results** | Process leakage (delay stats used to retune) | Thresholds frozen per version. A revision is a new version, evaluated on a different, pre-declared segment | Ledger entry per version |
| **Data revisions** | Replays reading later builds | `as_of` on build version (L1/L2 versions) | Replay parity |
| **LLM / journal hindsight** | Contaminated or retrospective judgement | AI = text only; journal RETRO entries excluded | Existing rules |

## 7. End-to-end architecture

```mermaid
flowchart LR
  subgraph SRC[Sources - held, gated]
    CME[CME 1m / mbp-1] --> MOE
    LSE[LSE 1m] --> MOE
    CAL[(PIT calendar - NOT HELD)] -.-> MOE
  end
  MOE[Market Observation Engine<br/>marketdata L0-L3 + availability time<br/>futures sessions/rolls, capability registry] -->|as_of| MSE
  MOE -->|as_of| BRE
  BRE[Behaviour Recognition<br/>frozen detectors, events, relations, episodes] -->|events as evidence| MTI
  MSE[Market State Intelligence<br/>StateVector raw + hysteresis, projections] -->|raw signals t1 / dwell t2| MTI
  MTI[Transition Intelligence<br/>versioned TransitionEvents] --> CTX[(Context records<br/>state, transition, episode)]
  MSE --> CTX
  BRE --> CTX
  TPI[TPI programme<br/>cohort annotations INFERRED] --- BRE
  CTX --> EEE[Evidence and Experiment Engine<br/>freeze, ledger, exposure, stats]
  EVAL[Evaluator - sole outcome writer] --> OUT[(Outcome store)]
  OUT --> EEE
  RETRO[Retrospective segmentation] --> RL[(retro_labels)]
  RL --> DQ[Detection-quality evaluator] --> EEE
  EEE --> MEM[Market Memory<br/>scoped findings as_of]
  MEM --> HDE[Hypothesis Discovery<br/>drafts only] --> EEE
  MEM --> IDL[Intelligence and Decision Layer<br/>evidence-tier gate, briefing]
  CTX --> IDL
  REL[Reliability monitor - flags only] --> IDL
  EEE --> REL
  J[Human journal] --> HDE
```

Barriers: dashed lines are not yet available. `retro_labels` and the outcome store have **no edge into MOE, MSE, MTI
or BRE**.

## 8. Dependency-ordered roadmap with acceptance criteria

| Stage | Depends on | Content | Acceptance criteria (all required) |
|---|---|---|---|
| **S0 Governance minimum** | — | Shared guard library: protected/contaminated refusal, exposure ledger v0 (from §2.8 of the proposal), label-presence CI, outcome-blind static check, write-once/freeze helpers | Guard tests refuse the 18 protected files, 2022+ dates and contaminated windows; static check fails a fixture importing the outcome store; no existing artefact modified |
| **S1 Observation core** | S0 | Futures session/roll contract (extracted from `two_model`, `jdata`, `tpi/framework`); bitemporal Parquet store with `as_of`; capability registry; CME NQ 1m 2010–2021 loaded | Byte-identical rebuild; DST, roll and half-day fixtures; prefix invariance; session counts reproduce TPI Stage I session audit (1,571 / 1,143 included) |
| **S2 Canonical state** | S1, ADR (D4) | StateVector (vol_level, vol_change, directionality, stability; liquidity = unavailable outside mbp-1) at session and 30-min scale; projections to the governed and analytics labels | Truncation 0 mismatches; equivalence report vs `RegimeEngine` raw conditions and `mr1.conditions` on identical inputs (agreement rates reported; differences explained); no full-sample statistic in any input (CI) |
| **S3 Transition layer (MTI-01)** | S2, D5 | TransitionEvents (versioned), synthetic generator, retro segmentation + `retro_labels`, detection-quality evaluator | Synthetic recovery inside pre-declared delay and false-alarm bounds; leak tests §6 all pass; real-data catalogue with delay, false-alarm, flap and failed-share CIs; no outcome store present in the run |
| **S4 Behaviour registry** | S1 | TPI v1 detectors registered unchanged; generic truncation harness; relations and episodes store | Reproduces the Stage I content hash `dc225a13…`; 0 truncation mismatches |
| **S5 Context integration** | S3, S4 | Context records (state, transition, episode) available `as_of` | Replay parity SimulatedClock vs RealClock-shadow fixtures |
| **S6 Evidence upgrades** | S0, S5 | Ledger v2 (typed), outcome store + evaluator, reliability monitor (flags only) on AP-H23 / MMF forecasts in observation mode | Ledger reproduces the 113-row history and the K count; monitor flags reproducible and never alter models |
| **S7 Memory** | S6 | Finding records for registry results; episode index `as_of` | Invisibility before `learned_at`; advisory-injection invariance |
| **S8 HDE, journal, IDL gate** | S7 | Draft checks (repackaging, mandatory fields); journal; evidence-tier gate | No decision path below E5; RETRO journal entries excluded from predictive tests |
| **Promotion** | Each stage | ADRs to move stable layers into `aurum_core` | Import-linter green; outputs identical to lab |

## 9. Reusable as-is vs needs modification

| Capability | Status | Note |
|---|---|---|
| `MarketView`, dual clock, ADR-0007, docs/04 fingerprint | **Reuse as-is** | Fingerprint gains version fields (additive) |
| `marketdata` L0–L2, certification | **Modify (additive)** | Availability time; futures/roll layer; mbp-1 path |
| `intelligence.RegimeEngine` | **Reuse as-is** (kept running) | Its condition table is a raw-signal source; its label becomes a projection target |
| `analytics.regime` | **Reuse as-is** (descriptive) | Dimension statistics reused; "transition" alias not used |
| `mr1` PIT store, replay clock, knowledge rules | **Modify** | Promote into `marketdata` / Memory; generalise beyond session-close observations |
| TPI Stage I / I.5 code | **Reuse as-is** (frozen) | Registered as BRE detectors; full-sample strata relabelled RETROSPECTIVE for any reuse |
| TPI Stage II matching / footprint code | **Reuse as-is** | Locked; future studies only |
| `two_model` sessions, rolls, costs; `jdata`; `mech` | **Modify (extract to a library)** | Behaviour unchanged; tests carried over |
| `research_registry`, `hypothesis_engine`, `validation_science`, `validation_evidence_engine`, `knowledge_graph_engine`, `decision_graph`, `decision_engine`, `risk` | **Reuse as-is** | Through their seams |
| `edge_intelligence` decay/health, `edge.calibration` drift | **Reuse as-is** | Inputs to the reliability monitor |
| `learning` | **Replace stub** | Only the reliability-monitor part, flags only |
| `ai_gateway` | **Not needed** for S0–S7 | — |
| Lab registry CSV | **Keep append-only**; migrate a copy | — |

## 10. Smallest useful first implementation: SUI-1, the State & Transition Observatory

| Item | Content |
|---|---|
| Scope | S0 (guard minimum) + S1 (CME NQ 1m 2010–2021 only) + S2 (two dimensions: `vol_change`, `directionality`; one timescale: 30-min within RTH; `stability` from per-dimension hysteresis) + the S3 core for **two** transition types (compression → expansion; balanced → directional) and failed transitions |
| Excludes | BRE registry, Memory, HDE, journal, IDL, ledger v2, liquidity dimension, outcomes, any return |
| Value demonstrated | (1) Aurum's first **measured** answer to "can transitions be detected in real time": delay, false alarms, failed share, on synthetic and real data. (2) A **point-in-time context record** that TPI and the volatility studies can use instead of full-sample terciles. This closes a known leak class. (3) A reconciled state definition that resolves three conflicting regime notions with a measured agreement report |
| Cost / data | $0; held CME 1m only; no protected or contaminated data; no outcomes |
| Acceptance | S0–S2 criteria, plus the S3 criteria restricted to the two transition types |
| Effort | Small relative to the full architecture: one shared library, one store, two state dimensions, two detectors, one evaluator |

## 11. Recommendation

| Item | Verdict |
|---|---|
| Implementation of SUI-1 | **GO**, subject to owner authorisation, the canonical-state ADR (D4) approved first, and thresholds frozen before data |
| MTI-01 | Executes as the S3 part of SUI-1, under its own preregistration; **not authorised by this review** |
| The remaining stages (S4–S8, promotion) | **NO-GO now**. Each is gated on the previous stage's acceptance |
| Anything outcome-based, purchased or protected | **NO-GO** (unchanged) |
