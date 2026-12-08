# GMI Consolidated Architectural Review: ACI + OIMSI + EID-01

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner message "AURUM — GENERAL MARKET INTELLIGENCE: ACI ARCHITECTURAL REVIEW + OIMSI PARALLEL RESEARCH WORKSTREAM" (design and research planning only) |
| Status | **PROPOSED. Nothing implemented, purchased, downloaded or run.** No historical experiment. No frozen file changed. No ratified document changed |
| Workstream documents | A: `research/gmi_review/WS_A_ACI_REFINEMENT.md`<br>B: `research/gmi_review/WS_B_OIMSI_DESIGN.md`<br>C: `research/gmi_review/WS_C_EID01_NOVELTY_AUDIT.md` |
| Supporting files | `research/gmi_review/LITERATURE_SEARCH_LOG.md`; `research/gmi_review/RESEARCH_PRIORITY_MATRIX.csv` |
| Builds on | `research/mission/AURUM_*.md` and `GMI_RATIFICATION_RECORD.md` (ratified; unchanged); `research/mission/ACI_ARCHITECTURAL_INTEGRATION_PROPOSAL.md` (v1.0; unratified; unchanged); `research/mbil/sui2_audit/SUI2_SPEC_INTEGRITY_AUDIT.md` |

**What this review actually did:**
* read repository files;
* ran regex searches of the registry and findings map;
* computed Gaussian band probabilities and a power calculation (arithmetic only);
* ran 35 web searches (13 OIMSI, 22 EID-01; listed in `LITERATURE_SEARCH_LOG.md`).

**No test suite was run. No market data was read.**

**Status vocabulary used throughout:**

| Label | Meaning |
|---|---|
| **[EXISTING]** | Implemented, path verified |
| **[EXISTING-R]** | Implemented and run on real data (reported) |
| **[INCOMPLETE]** | Exists but incomplete, or stub |
| **[PROPOSED]** | Proposed here |
| **[UNVERIFIED]** | Assumption not checked |
| **[HYPOTHESIS]** | Research hypothesis |
| **[VALIDATED]** | Validated finding |

---

## 1. Executive summary

1. **One architecture, three workstreams, no new engine.**
   * ACI is GMI's lifecycle contract plus a **Lifecycle & Operations Plane**. It owns only operational records.
   * OIMSI and EID-01 are **research workstreams whose data, detectors and findings live inside the existing
     engines**:
     * OBS for observations;
     * BRE for detectors and INFERRED dealer estimates;
     * MSE for implied state;
     * EME for findings.
   * No new database, memory or agent is proposed.
2. **Validated knowledge is thin, and the design respects it.** The only **[VALIDATED]** forecasting results remain
   magnitude / volatility:
   * MMF T2 / T3 (replicated on 2010–16);
   * AP-H23 (6 / 6 replication).

   There is no validated directional or economic edge (74 completed outcome studies at the GMI audit). The SUI-1 D2
   verdict is **INSUFFICIENT_EVIDENCE**. SUI-2 v1.0 is frozen but **not implementable** until decisions B1–B4.
3. **OIMSI.**
   * The "≈ 90% inside the IV walls" claim is **incompatible with ±1σ walls under correctly scaled Gaussian dynamics**:
     68% at expiry and 37% for never touching. It requires about ±1.65σ (terminal) or ±1.96σ (path), or an
     inflating convention.
   * Aurum's own data shows QQQ same-day implied variance correlates **0.83** with the frozen MMF forecast. So IV walls
     must prove information **incremental** to a good realised-volatility band.
   * Dealer exposure is **INFERRED** (dealer sign unobserved; OI daily and lagged; 0DTE invisible).
   * The literature supports gamma-**regime** effects on momentum and volatility. It does not support "defended"
     levels.
   * A rigorous public test of **IV × dealer confluence as reversal levels was not found** (Underexplored).
4. **EID-01.**
   * Three hypotheses are **Established** (H1 CIP / funding, H9 industrial activity, H10 maritime).
   * Two are **Adjacent** (H2, H5).
   * Four are **Underexplored** (H3, H4, H6, H8).
   * One has **no relevant public research identified for the target instruments** (H7).
   * The protected period (2022+) makes H8 and most of H10 **forward-only**. H4 is **untestable statistically**.
5. **Recommended first authorised experiments** (all EXPLORATORY; historical NQ outcomes are explored):
   * (i) **OIMSI-E0**: a £0 calibration probe of IV walls on held QQQ quotes (n = 107);
   * (ii) **EID6-E1**: intraday settlement-flow pressure on held NQ data with free calendars;
   * (iii) a **cost-quote-only** options data-feasibility audit;
   * (iv) **free-source funding observation adapters** (EID H3 / H5) for forward observation.
6. **GMI-3 stays prohibited.** Everything in Phase 1 (§15) is independent of it. A GMI-3 request, if any, must be
   separate.

---

## 2. ACI architecture and integration (summary; detail in WS-A)

* **Placement.** ACI is not an engine. It consists of:
  * the lifecycle contract OBSERVE → INTERPRET → REMEMBER → HYPOTHESIZE → PREDICT → EVALUATE → LEARN, each stage
    owned by an existing engine (WS-A §1);
  * the Lifecycle & Operations Plane (WS-A §2), built on `research_scheduler`, `research_orchestrator`,
    `common.clock` and `shadow` monitoring.
* **Continuous observation.** These source classes are specified with availability rules and access tiers (WS-A §3):
  futures, FX, other assets, options, releases, central banks, funding / plumbing, news, geopolitical,
  infrastructure, cross-market.
* **Memory.** One owner per layer. Similarity is kept separate from predictive value (`predictive_status`).
  Negative findings are written first. Records are versioned and immutable (WS-A §4).
* **Incremental-processing invariant.** Mandatory; formal definition plus nine test families (§11; WS-A §5).
* **Learning and drift.** Designed, with GMI-3 dependence marked per function (WS-A §6).

## 3. OIMSI architecture and methodology (summary; detail in WS-B)

* **H1 IV walls.**
  * Formal definition with every free parameter listed (WS-B §1.1, §1.4).
  * Three probability statements distinguished: terminal, path, reaction.
  * Gaussian benchmark table (WS-B §1.3).
  * Distribution boundary (H1-D) separated from reversal zone (H1-R).
* **H2 dealer exposure.**
  * OBSERVED / PROXY / INFERRED quantity table.
  * Three predeclared dealer-sign conventions.
  * Literature map (WS-B §2).
  * Two-sided testing; no "defence" assumption.
* **H3 confluence.**
  * Configurations A / B / C.
  * Primaries OP-A / OP-B / OP-C (Holm, family MECH-OPT).
  * Placebo controls P1–P4.
  * Out-of-sample incremental test over price, volume and state covariates.
  * Anti-tuning rules.
  * Power: about 1,560 events per arm (WS-B §3–§4).
* **Transcript.** Not supplied and not in the repository. The owner is asked to provide it (AR-10).

## 4. EID-01 novelty investigation (summary; detail in WS-C)

| H | Classification | Historical test (≤ 2021, £0) | Status |
|---|---|---|---|
| H1 Cross-currency funding stress | Established (FX); Adjacent (index futures) | No (paid forwards / OIS) | Not recommended now |
| H2 FX swap pricing shocks | Adjacent | Partly (≈ 48 quarter-ends; paid data) | Not now |
| H3 Secured vs unsecured spread | **Underexplored** (as predictor) | Yes, small n | Data audit + forward observation |
| H4 Payment disruptions | Underexplored (prices) | No (n tiny) | Memory case studies only |
| H5 USD funding-cost shocks | Adjacent / Established (policy announcements) | Yes (FRED / ALFRED) | Data audit + forward observation |
| H6 Settlement-flow pressure | **Underexplored** | **Yes** (calendars free; NQ held) | **Recommended first EID experiment** |
| H7 Grid imbalance | No relevant public research identified (targets); Adjacent (power) | Weak | Not recommended |
| H8 GNSS disruption | Underexplored (one 2026 working paper) | **No (data 2022+ only)** | Forward-only |
| H9 Industrial activity | Established | Costly | Not now |
| H10 Maritime disruption | Established | Few events | Mostly forward |

**Registry overlap:** none for H1–H10. H6 partly overlaps the calendar / rebalancing work (H-REB-1).

---

## 5. Existing component reuse (actual status)

The platform suite (10,874 tests reported) and the lab tests were **not run in this review**. "Fixture-tested" means
tests exist per the module READMEs.

| Component | Path | Status | Used by |
|---|---|---|---|
| Bitemporal PIT store, hash-chained logs, replay clock, sources, investigator, knowledge base | `research/market_intelligence/mr1/` | **[EXISTING-R]** (2017–21 replay; MR1 / MR1.1 reports) | ACI OBS / EME; EID calendar facts |
| Protected-data guard, sessions / rolls, availability `RecordStore` | `research/mbil/sui1/guards.py`, `sessions.py`, `availability.py` | [EXISTING] (frozen GMI-1 code) | All |
| SUI-1 v1.2 engine | `research/mbil/sui1/` | [EXISTING-R] (D2 run; INSUFFICIENT_EVIDENCE) | MSE (diagnostic labels) |
| SUI-2 v1.0 spec | `research/mbil/sui2/` | [INCOMPLETE]: spec frozen, **not implementable** before B1–B4 | MSE (future) |
| MMF, AP-H23 | `research/forecasting/`, `research/academic/pilot/repro.py` | [EXISTING-R], [VALIDATED] magnitude skill | PIE benchmarks (GMI-3-gated use) |
| TPI catalogue | `research/tpi/framework/` | [EXISTING-R] frozen | BRE |
| Options Stage 0 data and results | `research/volatility_edge/stage0/`; `/home/user/aurum_data/databento/opra/qqq_cbbo1m_stage0/` | [EXISTING-R] (NO-GO; held quotes) | OIMSI-E0 |
| Options data audit (vendor coverage and per-day costs) | `research/volatility_edge/options_data_audit.json` | [EXISTING] (2026-11-12 metadata) | OIMSI-DF |
| Options mechanism research (GEX taxonomy, O1–O3) | `research/two_model/OPTIONS_ORDERFLOW_MECHANISM_RESEARCH.md` | [EXISTING] design | OIMSI |
| `common.clock` (RealClock, **SimulatedClock** class present) | `apps/core/src/aurum_core/common/clock.py:67` | [EXISTING]; README stale ("deferred") | Plane |
| `common.eventbus` | `aurum_core/common` | [INCOMPLETE] (in-process only) | Plane |
| `research_scheduler`, `research_orchestrator` | `aurum_core/` | [EXISTING] fixture-tested; **Postgres-backed; no database instance used here** | Plane |
| `shadow` monitoring / alerts | `aurum_core/shadow` | [EXISTING] fixture-tested; never run on futures | Plane |
| `intelligence.news` (fail-closed calendar context) | `aurum_core/intelligence/news.py` | [INCOMPLETE]: interface; no vendor | OBS |
| `research_registry`, `knowledge_graph_engine`, `hypothesis_engine` | `aurum_core/` | [EXISTING] fixture-tested; never populated with lab records | EME / HDE |
| `learning` | `aurum_core/learning` | **[INCOMPLETE]: STUB** (3 lines) | EME (future) |
| `ai_gateway` | `aurum_core/ai_gateway` | **[INCOMPLETE]: STUB** (2 lines) | AI plane (future) |
| Registry (118 rows), findings map (113 rows) | `research/two_model/EXPERIMENT_REGISTRY.csv`, `research/mbil/FINDINGS_MAP.csv` | [EXISTING-R] | EME seed; repackaging check |

**Not used** (avoids duplication): `research_intelligence.relationship_discovery`, `discovery`, `alpha_discovery`,
`strategy_evolution`, `decision_graph`, the portfolio decision engine, `knowledge_graph` (non-engine),
`research_runner`, `research.autonomous_orchestrator`.

## 6. New components required (all [PROPOSED])

| # | Component | Owner | GMI-3-gated? |
|---|---|---|---|
| N-1 | Prediction ledger + evaluator-only outcome store | PIE / EME | **Yes** |
| N-2 | Watermark coordinator + INV-1 … INV-9 harness | Plane | No |
| N-3 | Episode index + descriptive analogue retrieval | EME | No (the analogue forecaster is gated) |
| N-4 | Source adapters: calendars, macro, funding, news, options, infrastructure | OBS | No |
| N-5 | Stratified evaluation + drift monitor | EME | Forecast part gated; relationship / finding drift not |
| N-6 | Evidence-mode labels + external anchoring | Governance plane | Labels no; anchoring needs authorisation |
| N-7 | `ai_gateway` text plane | AI plane | No (but budget) |
| **N-8** | **Derivatives-analytics library** (IV inversion, Black-76 Greeks, implied distributions; deterministic, versioned) | Deterministic plane → MSE context | No |
| **N-9** | **Level-touch detectors** (IV wall, dealer wall, confluence) + INFERRED dealer-exposure annotation records | BRE | No |
| **N-10** | **EID event detectors** (funding-spread spike, settlement-calendar events, chokepoint shortfall, interference index) | BRE | No |

---

## 7. Dependency graph

```mermaid
flowchart TB
  subgraph DEC[Owner decisions]
    AR1[AR-1/2 ratify ACI + GR-31..37]
    B14[SUI-2 B1-B4]
    G3[GMI-3 - separate request]
    NET[AR-8 network + free credentials]
    PAY[Data purchases]
    HOST[Hosting + forward feed]
    ANC[Anchoring authorisation]
  end
  AR1 --> A0[ACI-0 schemas/contract]
  A0 --> A1[ACI-1 memory seed]
  A0 --> A3[ACI-3 incremental runtime + INV tests]
  A1 --> A4[ACI-4 analogue retrieval]
  A3 --> A4
  B14 -.->|intraday strata| A4
  NET --> A5[ACI-5 macro/funding/calendar adapters]
  A3 --> A5
  NET --> A9[ACI-9 news]
  G3 --> A2[ACI-2 prediction ledger/evaluator]
  A2 --> A6[ACI-6 decision assessments]
  HOST --> A7[ACI-7 live observation]
  A2 --> A7
  A7 --> A8[ACI-8 forward independent]
  ANC --> A8

  T[AR-10 transcript] --> O0[OIMSI-0 freeze parameters]
  OE0[OIMSI-E0 held-QQQ calibration probe]
  O0 --> O1[OIMSI-1 prereg OP-A/B/C]
  ODF[OIMSI-DF cost quotes only] --> O1
  PAY --> O2[OIMSI-2 options data purchase]
  O1 --> O3[OIMSI-3 exploratory run 2013-21]
  O2 --> O3
  A7 --> O4[OIMSI-4 forward confirmation]
  O3 --> O4

  NET --> E6[EID6-E1 settlement pressure]
  A5 --> E35[EID H3/H5 forward observation]
  A7 --> E810[EID H8/H10 forward only]
  B14 -.->|intraday state strata| O3
```

**Independent of GMI-3:** everything except ACI-2, ACI-6 and the forecasting part of ACI-8.

**Independent of B1–B4:** everything. Intraday SUI-2 strata are an optional enrichment.

---

## 8. Governance review

### 8.1 GR-31 … GR-37: exact proposed wording

> **GR-31 Evidence modes.** Every PredictionRecord, EvaluationRecord, DecisionRecord, FindingRecord and report SHALL
> carry exactly one evidence mode from {REPLAY, LIVE_OBSERVATION, FORWARD_INDEPENDENT}. A record qualifies as
> FORWARD_INDEPENDENT only if all of the following hold:
> (i) the issuing model or rule version was frozen and hashed before the evaluation window began;
> (ii) the record was appended, and its chain head externally anchored under GR-32, before its target interval
> started;
> (iii) no parameter changed during the window except under a frozen adaptation rule (GR-37);
> (iv) the window, metrics and decision rule were preregistered.
> Claims of predictive skill or economic value SHALL cite FORWARD_INDEPENDENT evidence only. No statistic SHALL pool
> records of different modes. Historical research findings carry REPLAY together with their existing EXPLORATORY or
> DEV labels.

> **GR-32 External anchoring.** For every ledger intended to support FORWARD_INDEPENDENT records, the hash of the
> chain head SHALL be published to a third-party-timestamped location:
> * at a declared cadence; and
> * before the earliest target interval it covers begins.
>
> The anchor SHALL contain hashes only: no record content and no personal identifiers. Anchoring is an outward-facing
> action and requires its own owner authorisation, naming the location and cadence.

> **GR-33 Continuous-discovery multiplicity.** Every primary hypothesis registered from the continuous loop SHALL be
> entered in the experiment ledger with:
> * its family;
> * the programme count K;
> * an alpha allocation under one predeclared online error-control procedure (alpha-investing or LORD-type), whose
>   type and target level are fixed at ratification.
>
> The loop's sources are HDE drafts originating from ACI monitoring, investigations, OIMSI or EID-01. Within a single
> preregistered study, family-wise procedures (Holm) remain in force; the online procedure governs the sequence of
> studies. A rate limit of at most k new primary **studies** per quarter applies in addition (failure-learning design
> §4 proposes k = 3).

> **GR-34 Claim promotion path.** Content labelled INTERPRETED SHALL NOT be stored as, cited as, or converted into:
> * an OBSERVED, PROXY or INFERRED field;
> * a FindingRecord;
> * a model input.
>
> The only route from an INTERPRETED statement to an established finding is:
> HDE draft citing the InterpretationRecord → EME preregistration → test on data not used to generate the statement →
> FindingRecord citing the ledger row. FindingRecords SHALL cite ledger rows, never InterpretationRecords.

> **GR-35 Ignorance outputs.** The values UNAVAILABLE, UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE,
> INSUFFICIENT_EVIDENCE, CENSORED_* and insufficient_data are valid results. They SHALL be:
> * recorded;
> * counted in every denominator to which they belong;
> * reported.
>
> No component SHALL replace them with a default, an imputed value or a silent omission. A confidence value SHALL be
> emitted only from a calibration record; otherwise the field is UNCALIBRATED.

> **GR-36 Incremental–full equivalence.** Every derived stream SHALL satisfy
> advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V), byte-identically over content hashes, where I(T) uses
> receipt-based availability in live mode. Test families INV-1 … INV-9 (WS-A §5.2) SHALL pass in CI before any other
> engine consumes the stream. A failure blocks the stream.

> **GR-37 No self-tuning on scored outcomes.** No rule, threshold, feature, detector or model parameter SHALL be
> changed using outcomes on which that version is, or will be, evaluated. Parameter updates are permitted only inside
> an adaptation rule frozen with the model version: prequential, so each update uses only data with `available_time`
> earlier than the next issue time. Any other change creates a new version under CMU-1 … CMU-7 (WS-A §6), whose
> evaluation uses only data after its freeze.

### 8.2 What each rule protects, governs and how it is verified

| Rule | Protects against | Governs | Enforcement | Verification tests | Relationship to ratified rules |
|---|---|---|---|---|---|
| GR-31 | Replay or hindsight presented as skill | PIE, EME evaluator, DIE, reports, memory | Required schema enum; evaluator refuses mixed-mode aggregation; report linter; automatic downgrade to LIVE_OBSERVATION when any of (i)–(iv) fails | Missing mode → reject; mixed-mode aggregate → error; failed-condition fixtures downgrade | Refines GR-03 (two labels → three); applies GR-12 / GR-14; consistent with GR-22 |
| GR-32 | Undetectable rewriting; unverifiable pre-outcome claims | PIE / DIE ledgers; plane | Anchor job; chain-to-anchor verifier | Tamper test (edit → mismatch); timing test (anchor time < `target_start`) | Builds on GR-03 hash chains; GR-27 (no identifiers); GR-25 |
| GR-33 | False discoveries from continuous generation | HDE, EME ledger | Ledger refuses registration without an allocation; rate-limit counter | Synthetic stream of null hypotheses: realised FDR ≤ target; refusal tests | Extends GR-19, GR-21 |
| GR-34 | AI text becoming fact | `ai_gateway`, HDE, EME memory, all schemas | Import contracts (F-3, F-8); citation-type schema check | Write an InterpretationRecord id into a Finding evidence field → reject; a numeric field from the AI plane → reject | Strengthens GR-01, GR-23, GR-24 |
| GR-35 | Manufactured confidence; survivorship in denominators | All engines | Schema enums; report templates show counts | Degraded-input fixtures produce these values; denominator audits | Generalises GR-09, GR-30; SUI precedent (CENSORED_DATA, NOT_ASSESSABLE) |
| GR-36 | Hidden state, nondeterminism, look-ahead in incremental code | Plane + every engine | CI gate | INV-1 … INV-9 | Extends GR-04, GR-29 and the acceptance checklist |
| GR-37 | Optimisation against contaminated outcomes | PIE, BRE, MSE, XMR; OIMSI / EID experiments | Training-window assertion (LK-5); version registry; ledger | Inject an outcome into the adaptation input → assertion error; evaluation window starts after the freeze | Extends GR-12, GR-18, GR-28 |

### 8.3 Conflicts to resolve before ratification

| # | Conflict | Proposed resolution (owner decides) |
|---|---|---|
| C-1 | GR-31(ii) needs GR-32 anchoring, which is outward-facing. Until anchoring is authorised, **no record can be FORWARD_INDEPENDENT** | Accept: forward records remain LIVE_OBSERVATION until an anchoring authorisation exists |
| C-2 | GR-33 vs GR-19: Bonferroni-K / Holm are in use today. Layering must be explicit. The rate limit could also block OIMSI (three primaries in one study) plus EID in one quarter | The rate limit counts **studies**, not primaries (wording above). The owner picks the online procedure and level |
| C-3 | GR-37 adaptive parameters vs GR-28 ("frozen artefacts are never edited") | Adaptive parameter states are **derived records** (versioned, hashed), not artefacts. The adaptation rule is the frozen artefact |
| C-4 | GR-36 amends the acceptance checklist, which sits in a ratified document; GR-28 forbids editing it | Ratify GR-31 … 37 in a **new versioned governance record** (for example `research/mission/GMI_GOVERNANCE_ADDENDUM_v1.md`). Do not edit the ratified document |
| C-5 | GR-31 supersedes GR-03's two-value label clause | State the supersession explicitly in the addendum |
| C-6 | While GMI-3 remains prohibited, GR-31 / 32 / 37 apply mainly to research findings | Harmless. Ratifying them now prevents retrofitting later |

### 8.4 GMI-3 restriction

The restriction (`GMI_RATIFICATION_RECORD.md` R5) **remains in force**. This review does not interpret any request as
lifting it. The components developable independently are listed in WS-A §7. Any GMI-3 authorisation request must be
a separate message.

---

## 9. Data requirements (consolidated)

| Workstream | Need | Held? | Cost / access tier (§13) |
|---|---|---|---|
| ACI | NQ 1-min 2010–21 | Held | 2 |
| ACI | Forward futures feed | No | 5, 6, 7 |
| ACI | Calendars, ALFRED, central banks | Partial (FOMC 2017–19; 3 ALFRED series) | 3, 4 |
| ACI | News (GDELT) | No | 3 (+ licence review) |
| OIMSI | CME NQ / ES options: definitions, quotes, OI | No | 5 (≈ $500–1,000 estimate; to be quoted) |
| OIMSI | QQQ same-day quotes 2013–16 (10:00 window) | **Held** | 2 |
| OIMSI | SPX / NDX index options | No; coverage [UNVERIFIED] | 5 |
| OIMSI | Live options data | No | 5, 6, 7 |
| EID | NY Fed rates, FRED / ALFRED funding series, H.4.1, TreasuryDirect calendars | No | 3, 4 (free FRED key) |
| EID | FX forwards / OIS (H1), FX swap points (H2) | No | 5 |
| EID | ENTSO-E (token), PortWatch, GPSJam, Sentinel-5P | No | 3, 4 |
| EID | FX futures (6E / 6B / 6J) | No | 5 |

## 10. Historical data feasibility

| Item | Feasible point-in-time? | Binding constraint |
|---|---|---|
| IV walls (OIMSI-H1) | Yes, from quotes with `ts_recv ≤ T` | Purchase (except the held QQQ 10:00 sample) |
| Dealer exposure (H2) | **Partly.** OI is usable only as last-received (CME preliminary ≈ 00:00 CT, final ≈ 10:00 CT next business day). Dealer sign is never observed. 0DTE intraday is invisible | Assumption-dependence is permanent, not a data gap |
| Confluence (H3) | As H2 | Power: about 4–6+ years of options data |
| EID H3 / H5 | Yes (ALFRED vintages; NY Fed publication times) | Small n before 2022 |
| EID H6 | Yes (calendars announced in advance) | Confounders (month-end, tax dates) |
| EID H8 / H10 | No / few events before 2022 | Protected period |
| All NQ / ES outcome tests 2010–2021 | Technically yes | **EXPLORATORY only.** Confirmation only forward |

## 11. Incremental processing design (summary of WS-A §5)

**Invariant:** advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V), byte-identically over content hashes.

**Live availability:** `available_time = max(source rule, receipt time)`; never back-dated.

**Tests designed (not implemented, not run):**

| Test | Property |
|---|---|
| INV-1 | Determinism |
| INV-2 | Availability (truncation, perturbation, planted future) |
| INV-3 | State persistence (checkpoint / restore) |
| INV-4 | Duplicates (idempotent; conflicting duplicates quarantined) |
| INV-5 | Crash recovery (fault injection; atomic write + watermark) |
| INV-6 | Reprocessing (new version namespace; old preserved) |
| INV-7 | Versioning (mixed-version inputs refused) |
| INV-8 | Data-quality revisions (new vintage; earlier records unchanged) |
| INV-9 | Causal ordering (allowed-lateness window; late facts receipt-stamped) |

## 12. Leakage prevention (cross-workstream additions to the ACI proposal §11 LK-1 … LK-14)

| # | Risk | Control |
|---|---|---|
| LK-15 | OI back-filled as "official for day d" before it was received | OI availability = `ts_recv` of the first receipt. Test: planted final-OI values arriving at 10:00 CT are invisible to 09:30 CT computations |
| LK-16 | IV surfaces fitted with later quotes | Quote `ts_recv ≤ T`; truncation test on option-derived records |
| LK-17 | Strike, expiry, threshold or δ selection after looking at outcomes | Frozen preregistration (WS-B §4.3); a single run; secondary analyses never select |
| LK-18 | Vendor GEX histories with unknown construction or revision | Never primary data; comparison only, labelled |
| LK-19 | EID series revised (FRED / ALFRED; TSO data; PortWatch reprocessing) | Vintage storage; receipt-based availability; INV-8 |
| LK-20 | Calendar effects mistaken for funding effects (H3, H6) | Mandatory calendar controls (month-end, tax dates, settlement days); repackaging check vs H-REB-1 |
| LK-21 | Protected-period data entering through external series (2022+ GNSS, PortWatch, SOFR) | The guard library extends to external sources by date. These series are forward-only |
| LK-22 | Literature knowledge of outcomes (for example known Red Sea or Hormuz episodes) shaping designs | Designs frozen before data; events in protected periods never used historically |

## 13. Infrastructure and cost estimates

| Tier | Meaning | Items |
|---|---|---|
| **1** | Design at £0 | This review; preregistrations; schemas; governance addendum; synthetic test designs |
| **2** | Implement at £0 with existing authorised resources (subject to stage authorisation) | ACI-0 / 1 / 3 / 4 on held and synthetic data; OIMSI-E0 (held QQQ quotes); EID6-E1 analysis code (calendars need tier 3) |
| **3** | Needs network access (environment allowance) | NY Fed, TreasuryDirect, federalreserve.gov, ECB / BoE / BoJ sites, GDELT, IMF PortWatch, GPSJam, ENTSO-E |
| **4** | Needs external credentials (free) | FRED API key; ENTSO-E token; vendor key for cost quotes (existing gated fetchers) |
| **5** | Needs paid data | CME / OPRA options history (≈ $500–1,000 estimate); cross-asset and FX futures bars (quotes: $0.26 daily, $4.51 hourly, 2010–21, for the 5-instrument set); FX forwards / OIS; AIS raw; vendor GEX |
| **6** | Needs permanent hosting | Continuous plane; live adapters; monitoring; durable storage and backup (2.8 GB held data is ephemeral today) |
| **7** | Needs independent forward data | Forward futures and options feeds; anchored forward ledgers (with GMI-3 for predictions) |

**Order-of-magnitude resources [UNVERIFIED until quoted]:**

| Resource | Estimate |
|---|---|
| Storage | 1-min bars, 8 instruments: ≈ 60–150 MB / year. Narrow option chains: ≈ 1–5 GB per root over 9 years. Predictions (when authorised): ≈ 100–200 MB / year. News must be filtered at ingest |
| Compute | Incremental daily: seconds to minutes on one CPU. Full replays: minutes to hours |
| AI | Event-triggered only, within a daily cap. Prior estimate ≈ $0.06 per daily note (Blueprint, to be re-verified) |
| Retention | Raw facts and ledgers kept indefinitely (append-only). Derived streams are recomputable from versions and need not be kept |
| Recovery | INV-5 design. Off-site backup of raw data and ledgers (tier 6) |

## 14. Research priority matrix

**Scores:**
* Scale 1–5, where 5 is best. For cost and complexity, 5 = cheapest / simplest.
* **Technical feasibility** = mean of data availability, timestamp reliability, testability, sample size, cost and
  complexity.
* **Potential trading value** = mean of predictive information, intraday relevance and incremental value.
* Novelty is shown but **excluded from value**, so innovative-sounding ideas are not rewarded.
* Full data: `RESEARCH_PRIORITY_MATRIX.csv`.

| ID | Candidate | Pred | Nov | Data | Time | Test | n | Intra | Cost | Cplx | Incr | **Tech** | **Value** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EID-H6 | Settlement-flow pressure (calendar) | 2 | 3 | 4 | 5 | 4 | 4 | 4 | 5 | 4 | 2 | **4.33** | **2.67** |
| OIMSI-H1 | IV walls | 2 | 2 | 3 | 4 | 5 | 3 | 5 | 4 | 4 | 2 | **3.83** | **3.00** |
| EID-H3 | Secured vs unsecured spread | 2 | 4 | 5 | 5 | 3 | 1 | 3 | 5 | 4 | 2 | **3.83** | **2.33** |
| EID-H5 | USD funding-cost shocks | 3 | 2 | 4 | 4 | 3 | 2 | 2 | 5 | 4 | 2 | **3.67** | **2.33** |
| OIMSI-H2 | Dealer-exposure walls | 3 | 2 | 2 | 3 | 3 | 3 | 4 | 2 | 2 | 3 | **2.50** | **3.33** |
| OIMSI-H3 | IV × dealer confluence | 3 | 4 | 2 | 3 | 3 | 2 | 5 | 2 | 2 | 3 | **2.33** | **3.67** |
| EID-H2 | FX swap shocks | 2 | 2 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 2 | 2.67 | 2.00 |
| EID-H10 | Maritime disruption | 2 | 2 | 3 | 3 | 2 | 1 | 1 | 4 | 3 | 2 | 2.67 | 1.67 |
| EID-H7 | Grid imbalance | 1 | 4 | 3 | 3 | 2 | 2 | 2 | 4 | 2 | 1 | 2.67 | 1.33 |
| EID-H1 | CIP basis | 3 | 1 | 1 | 3 | 3 | 3 | 1 | 1 | 3 | 2 | 2.33 | 2.00 |
| EID-H4 | Payment disruptions | 1 | 4 | 2 | 2 | 1 | 1 | 3 | 4 | 3 | 2 | 2.17 | 2.00 |
| EID-H9 | Industrial activity (satellite) | 2 | 1 | 2 | 3 | 3 | 2 | 1 | 2 | 1 | 2 | 2.17 | 1.67 |
| EID-H8 | GNSS disruption | 1 | 4 | 2 | 2 | 1 | 1 | 1 | 4 | 2 | 1 | 2.00 | 1.00 |

**Reading.** The scores are this review's judgements [UNVERIFIED]. No candidate scores high on both axes.
* OIMSI-H3 has the highest *potential* value but low feasibility (paid data, power).
* EID-H6 and OIMSI-H1 are the most feasible.

**Recommended first authorised experiments:**
1. **OIMSI-E0**: H1-D calibration on held QQQ data (£0).
2. **EID6-E1**: settlement-flow pressure (£0 data; network for calendars).
3. **OIMSI-DF**: cost quotes and metadata only, which gates whether OIMSI-H2 / H3 are affordable.
4. **EID H3 / H5 free-source adapters** for forward observation.

All historical runs are EXPLORATORY.

## 15. Staged implementation roadmap

| Phase | Items | Tier | Gate |
|---|---|---|---|
| **0 Decisions** | AR-1 … AR-4, AR-10 | 1 | Owner |
| **1 £0 builds and probes** | ACI-0, ACI-1, ACI-3 (+ INV harness), ACI-4 (session-scale); OIMSI-0 / OIMSI-1 (prereg); **OIMSI-E0**; preregistration of EID6-E1 | 1–2 | AR-5, AR-6 |
| **2 Free external sources** | ACI-5 (calendars, macro, funding), ACI-9 (news); EID6-E1 run; EID H3 / H5 adapters; OIMSI-DF quotes | 3–4 | AR-7, AR-8, AR-9 |
| **3 Paid historical data** | OIMSI-2 purchase → OIMSI-3 exploratory run; optional FX futures for EID H1 / H2 | 5 | Per-quote owner approval (GR-15) |
| **4 Continuous operation** | ACI-7 live observation; forward observation of OIMSI walls and EID H3 / H5 / H8 / H10 | 6–7 | AR-11 (hosting, feeds), anchoring |
| **GMI-3-gated (separate)** | ACI-2, ACI-6, ACI-8 forecasting; analogue forecaster; L-2 models | — | **Separate GMI-3 authorisation** |
| **AI plane** | ACI-10 | 5 (API) | AR-12 |
| **SUI-2** | Implementation after B1–B4 → intraday strata for ACI / OIMSI / EID | 2 | B1–B4 decisions |

## 16. Explicit authorisation requests

**Nothing below is assumed granted.**

| # | Request | Scope | Cost |
|---|---|---|---|
| **AR-1** | Ratify the ACI placement (lifecycle contract + Lifecycle & Operations Plane; no ninth engine) | Architecture | £0 |
| **AR-2** | Ratify GR-31 … GR-37 (§8.1) with resolutions C-1 … C-6, via a new governance addendum file | Governance | £0 |
| **AR-3** | Decide SUI-2 B1–B4 (separately; answers not assumed) | SUI-2 | £0 |
| **AR-4** | Acknowledge that GMI-3 stays prohibited. **No lift is requested here** | — | — |
| **AR-5** | Implement ACI-0, ACI-1, ACI-3 (with INV-1 … INV-9) and ACI-4 (descriptive) on held and synthetic data | Code | £0 |
| **AR-6** | Run OIMSI-E0 (held QQQ 10:00 quotes + held NQ bars 2013–16; EXPLORATORY; H1-D only) after its preregistration | Experiment | £0 |
| **AR-7** | OIMSI-DF: vendor **cost quotes and free metadata only** for CME NQ / ES options (2013–2021) and SPX / NDX coverage. No download | Quotes | £0 (network + existing vendor credential) |
| **AR-8** | Network allowances and free credentials, per source: NY Fed, TreasuryDirect, federalreserve.gov, FRED key, GDELT, PortWatch, GPSJam, ENTSO-E token | Environment | £0 |
| **AR-9** | Preregister, then run EID6-E1 (EXPLORATORY, held NQ 2010–2021) | Experiment | £0 |
| **AR-10** | Supply the trading transcript referenced in the OIMSI brief | Input | — |
| **AR-11** | (Later) hosting, durable storage and forward-feed decisions | Infrastructure | Paid |
| **AR-12** | (Later) LLM budget for the AI plane | AI | Paid |

**Stopped. Awaiting explicit authorisation.**
