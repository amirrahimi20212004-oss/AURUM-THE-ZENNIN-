# Aurum Market Intelligence Blueprint (2026-11-09)

**Status: DESIGN ONLY — awaiting owner authorisation. Nothing in this packet has been built, purchased, unlocked
or executed.**

Companion documents in this folder:
* `AURUM_DYNAMIC_RELEVANCE_DESIGN.md`
* `AURUM_HISTORICAL_REPLAY_DESIGN.md`
* `AURUM_FAILURE_LEARNING_DESIGN.md`
* `AURUM_IMPLEMENTATION_ROADMAP.md`
* `AURUM_MINIMAL_DEMONSTRATION.md`

---

## 0. Starting premise (from the audit)

**Aurum's bottleneck is not infrastructure.** The repository already contains:
* a 40-module governed platform (`apps/core/aurum_core`, 1,527 Python files, 692 test files, about 69
  milestones);
* a disciplined research lab (`research/two_model`) that has tested **37 preregistered outcome hypotheses and
  found zero edges**.

The new system must therefore be judged by one thing: **whether it produces forecasts and decisions that beat
simple baselines on genuinely independent data.** The blueprint is deliberately built around the *smallest loop
that can show that*, reusing what exists.

## 1. Audit — what exists and can be reused

| Capability | Where | State | Reuse |
|---|---|---|---|
| Deterministic/AI two-plane rule: numbers never come from an LLM; `ai_gateway` is the sole LLM egress | `ARCHITECTURE.md` §2, docs/02 P-01/P-04 | Enforced by import-linter; `ai_gateway` is a README-only stub | **Adopt as the governing rule** |
| Market data import, certification, fingerprinting, lineage, integrity | `aurum_core.marketdata` (docs/36–38) | Implemented for XAU/USD, EUR/USD, NAS100 (LSE vendor) | Pattern reuse; extend instruments |
| Fail-closed news context ("unavailable" ≠ "clear") | `aurum_core.intelligence.news` | Interface only; no calendar vendor | **Reuse the semantics** for every point-in-time source |
| Regime, sessions, feature engine with snapshots | `aurum_core.intelligence` | Implemented (XAU/USD-oriented) | Reference; reimplement for futures horizons |
| Risk veto, sizing | `aurum_core.risk` | Implemented | Reuse in the decision layer |
| Paper/shadow execution, append-only ledger | `aurum_core.paper`, `shadow` | Implemented | Reuse for the forward-shadow stage |
| Probability calibration (Beta-Binomial), evidence status | `aurum_core.probability`, `edge` | Implemented | Reuse for win-rate calibration; add continuous calibration |
| Decision records with lifecycle and event log | `aurum_core.decision_engine` | Implemented (caller-supplied confidence) | **Reuse as the decision-record store** |
| Research registry, hypotheses, validation gates, holdout-unlock governance (ADR-0016) | `discovery`, `research_registry`, `challenger`, `validation_*` | Implemented | Reuse for registration and promotion |
| Futures engine: sessions, DST, rolls, causal bracket simulator, cost model | `research/two_model/src` | Validated by tests and audits | **Primary reuse for NQ/ES research** |
| Causal order-book library, prefix-invariance and future-perturbation tests, locked analysis modules | `research/two_model/mech` | 34 tests | **Reuse the leakage-test patterns** |
| Gated, cap-safe Databento fetchers; free quote client | `research/two_model/e1`, `mech` | Proven in 3 purchases | Reuse unchanged |
| Experiment registry (ledger of all tested hypotheses) | `research/two_model/EXPERIMENT_REGISTRY.csv` | 37 tested entries | **The multiplicity ledger** |
| Protected data | VAL 2022–2023; holdout 2024–2026 | Locked (sentinel, guards) | Preserved |

**Missing:**
1. A **bitemporal point-in-time store** that knows when each fact became available.
2. **Macro, calendar and cross-asset data** with availability timestamps.
3. A **replay clock** that enforces information availability.
4. **Calibrated distributional forecasters** at the overnight, daily and multi-day horizons.
5. An **expected-net-value decision layer** with abstention.
6. A **statistical relevance engine**.
7. The **LLM interpretation layer** (ai_gateway).
8. **Failure investigation.**
9. A **verified prop-firm rulebook**.

## 2. Governing principles (binding)

1. **Two planes.** Every number (feature, weight, probability, size, P&L) is computed by versioned deterministic
   code. The LLM writes text plus enumerations only: hypotheses, questions, contradictions, explanations. LLM output
   reaches a decision only after it has become a registered hypothesis tested on independent data.
2. **Point-in-time or nothing.** Every datum carries an `available_time`. If availability cannot be reconstructed,
   the datum is `UNAVAILABLE` (fail-closed), never back-filled.
3. **LLM knowledge contamination.** A language model has read about past market outcomes in its training data. Any
   LLM-dependent component replayed over periods before the model's training cutoff is **contaminated**. Such a
   replay demonstrates mechanics, never predictive skill. **LLM value is validated only in forward or shadow
   operation after the cutoff**, or in prespecified masked tests clearly flagged as weak evidence.
4. **Abstention is a first-class decision.** WAIT is the default. A trade requires a predicted net value that
   exceeds zero after costs and uncertainty.
5. **Evidence ledger.** Every tested idea enters the multiplicity ledger (currently m = 37). Holm control applies to
   new primaries. Rejected ideas are not retried in cosmetic variants.
6. **Chronology.** Discovery → development → validation → untouched confirmation. A period that generated or revised
   a hypothesis never confirms it.

## 3. Architecture

```mermaid
flowchart TB
  subgraph DATA[Point-in-time data plane]
    S1[Futures bars and quotes<br/>Databento] --> PIT[(Bitemporal store<br/>event_time / available_time / vintage)]
    S2[Macro releases + vintages<br/>ALFRED / BLS / BEA] --> PIT
    S3[Calendars<br/>FOMC / BLS / CME sessions] --> PIT
    S4[Positioning<br/>CFTC COT, measured] --> PIT
    S5[Market-implied expectations<br/>fed funds and Treasury futures] --> PIT
    S6[News headlines<br/>optional, timestamped] --> PIT
  end
  CLK[Replay clock / live clock] -->|as_of t| OBS
  PIT -->|as_of t only| OBS[Observation builder<br/>deterministic features, stamped]
  OBS --> REL[Relevance engine<br/>statistical, context-gated]
  OBS --> INT[Interpretation layer<br/>ai_gateway, text + enums only]
  REL --> FC[Forecast models<br/>calibrated distributions per market x horizon]
  INT -.->|candidate hypotheses only| REG[(Research registry + ledger)]
  FC --> DEC[Decision engine<br/>expected net value, abstention, risk, prop rules]
  DEC --> LOG[(Immutable decision log<br/>hash-chained)]
  LOG --> EVAL[Evaluator<br/>reads outcomes only after the horizon]
  EVAL --> FAIL[Failure investigation]
  FAIL -.-> INT
  FAIL --> REG
  REG -->|preregistered tests on independent data| VAL[Validation harness]
  VAL -->|accepted changes, versioned| FC
```

### Component responsibilities

| Component | Responsibility | Plane | Reuse / new |
|---|---|---|---|
| **Bitemporal store** | Append-only facts with `event_time`, `available_time`, `vintage`, `ingest_time`, `provenance`, `quality`. The only query is `as_of(T)` | Deterministic | New (file/Parquet first; Postgres schema later) |
| **Source adapters** | Turn each source into facts with source-specific availability rules (see the replay design §2) | Deterministic | New; reuse Databento fetch gates |
| **Observation builder** | Deterministic market-state variables for each decision time: returns, volatility, trend/reversal state, cross-asset moves, calendar state, macro surprise proxies, positioning (measured vs inferred is tagged) | Deterministic | Extend `two_model` features |
| **Relevance engine** | Estimates which information blocks currently add out-of-sample predictive value, with uncertainty | Deterministic (statistical) | New |
| **Interpretation layer** | Competing explanations, contradiction notes, overlooked questions, invalidation conditions, candidate hypotheses. Advisory | AI (`ai_gateway`) | New |
| **Forecast models** | P(up), quantiles and expected return per market × horizon; calibrated; with estimation uncertainty | Deterministic | New; baseline-first |
| **Decision engine** | BUY/SELL/WAIT/REDUCE/EXIT by expected net value under costs, uncertainty, risk and prop rules; structured decision record | Deterministic | Reuse `decision_engine` and `risk` concepts |
| **Replay clock** | Strict point-in-time stepping; reveals outcomes only after their availability | Deterministic | New |
| **Evaluator** | Forecast scores, trading metrics, decision-quality attribution | Deterministic | Reuse `edge`, `execution_analysis` ideas |
| **Failure investigation** | Mechanical fact pack, counterfactuals, LLM question generation, hypothesis registration with anti-hindsight tagging | Both | New |
| **Registry / validation** | Preregistration, ledger, Holm, chronology guard, model versioning | Deterministic | Reuse |
| **Prop lifecycle simulator** | Evaluation → funded → payouts under verified rules, including fees, trailing drawdown, consistency and gap risk | Deterministic | Extend `research/two_model/src/prop*.py` |

## 4. Observation inventory: what is measurable, at what cost, and with what availability

| Category | Proposed observables | Source | Point-in-time? | Cost | Status |
|---|---|---|---|---|---|
| Price/volatility, intraday/overnight/multi-session | ES, NQ, RTY, ZN, ZB, 6E, GC, CL bars | Databento `GLBX.MDP3` | Yes (bar close + latency) | Daily 2010–2021 **$0.26**; hourly **$4.51** (official quotes, `crossasset_quotes.json`); NQ 1-min DEV held | Ready, pending purchase approval |
| Policy expectations (market-implied) | 30-day fed funds futures (ZQ); Treasury futures reaction around FOMC (Kuttner-style surprise) | Databento | Yes | Small (to be quoted) | Proposed |
| Macro releases, actual values | CPI, PPI, NFP, unemployment, GDP, claims; **ALFRED first-release vintages** | api.stlouisfed.org (free key) | Vintage dates yes; release *times* come from schedules | $0 | **Host blocked**: needs network allowance + credential |
| Release calendars | FOMC statements, minutes, pressers; BLS/BEA schedules | federalreserve.gov, bls.gov, bea.gov | Yes (scheduled in advance) | $0 | **Hosts blocked** |
| Consensus expectations (for true surprises) | Survey medians | Proprietary (Bloomberg / MMS) | — | Unaffordable | **UNAVAILABLE**. Proxies: market-implied (ZQ), pre-release price drift |
| Positioning, measured | CFTC Commitments of Traders (Tuesday data, released Friday 15:30 ET) | cftc.gov | Yes, with publication lag | $0 | Host blocked |
| Positioning, inferred | Dealer inventory proxies (close imbalance), vol-targeting flows (from realised volatility), month-end rebalancing (calendar) | Derived | Yes | $0 | **Labelled INFERRED**, never "measured" |
| Options hedging pressure | Dealer gamma | Needs historical open interest | — | Expensive / blocked (earlier audit) | **UNAVAILABLE** |
| Breadth | Constituent advance/decline | Needs constituent data | — | Not held | UNAVAILABLE (proxy: RTY vs NQ/ES relative moves) |
| Credit / funding stress | Credit spreads, financial-conditions indices | FRED/ALFRED | Vintage-aware | $0 | Host blocked |
| Volatility indices | VIX (CBOE via FRED) | FRED | Daily close; known at close | $0 | Host blocked |
| News / geopolitics | Timestamped headlines (GDELT: free, noisy; paid feeds unaffordable) | gdeltproject.org | First-seen timestamp | $0 | Optional, later; host blocked |
| Order flow | Top-of-book OFI | Held `mbp-1` | Yes | — | **Closed for 60-s aggressive use** (E-ECON-0 STOP); may be a context variable only |

**Network and credentials needed** (owner action via environment settings):
* api.stlouisfed.org (FRED API key via a credential request), www.federalreserve.gov, www.bls.gov, www.bea.gov,
  www.cftc.gov;
* optionally data.gdeltproject.org;
* api.anthropic.com, plus an Anthropic API credential for the interpretation layer.

## 5. Interpretation layer (ai_gateway) — technical contract

* **Model:** Claude Opus 5.5 (`claude-opus-5-5`) via the official `anthropic` Python SDK.
  * Adaptive thinking with explicit `output_config.effort` (`high` for investigations; `medium` for routine daily
    notes).
  * Structured outputs (`output_config.format`) with a closed JSON schema.
  * Streaming for long investigations.
  * Server-side refusal fallbacks enabled (`fallbacks: "default"`).
  * Message Batches for any bulk historical run (50% price).
* **Inputs:** only the `as_of(t)` observation pack, rendered deterministically (sorted, versioned prompt template,
  cached prefix), plus the registry's list of rejected hypotheses so the model does not re-propose them.
* **Outputs** (schema-validated; text + enums only):
  * `candidate_explanations[] {mechanism_enum, narrative, supporting_obs_ids[], contradicting_obs_ids[], testable_prediction}`;
  * `already_priced_in_assessment_enum`;
  * `overlooked_questions[]`, `invalidation_conditions[]`, `missing_information[]`;
  * `proposed_hypotheses[] {statement, falsifiable_prediction, required_data, horizon_enum}`.

  No probability, size or price field exists in the schema.
* **Persistence:** every request and response is stored (prompt hash, model ID, timestamp, data-snapshot hash) and
  marked `CONTAMINATED_HISTORICAL` or `FORWARD`.
* **Cost** (current list prices $4 / $20 per MTok): one daily note of about 8k input + 1.5k output tokens costs
  ≈ $0.06. A 3,000-day historical batch would be ≈ $90 at batch pricing, but it is **contaminated**, so it is not
  recommended beyond a small mechanics demo. Forward shadow use costs ≈ $15–25 per market-year.

## 6. Technical dependencies

* **Python 3.12** (the platform standard): pandas/numpy/scipy, `databento`, statsmodels / scikit-learn for
  calibration and regression, pyarrow for the Parquet store, `anthropic` SDK.
* **Storage:**
  * Parquet plus an append-only JSONL hash-chained log first;
  * migrate to the `aurum_core` Postgres schema pattern (one schema and role per module) only after the loop has
    proved its value.
* **Compute:** laptop-scale. Daily and overnight replay over 2010–2021 across 8 markets is about 25k decision
  points; fitting and scoring take minutes.
* **External:**
  * the network allowlist and credentials above;
  * owner-approved data purchases (≤ $5 for the first milestone);
  * an owner-approved LLM budget.
