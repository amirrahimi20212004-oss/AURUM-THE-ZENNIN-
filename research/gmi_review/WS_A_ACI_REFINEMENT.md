# Workstream A: ACI — Aurum Continuous Intelligence (Refinement v1.1)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Status | **DESIGN ONLY.** Nothing implemented. Refines `research/mission/ACI_ARCHITECTURAL_INTEGRATION_PROPOSAL.md` (v1.0, 2026-11-19, commit `f89d8dd`; unratified; **left unchanged**). Where the two differ, this document is the proposal of record |
| Governance text | GR-31 … GR-37: exact wording, scope, enforcement, tests and conflicts are in the consolidated review §8 |
| Restrictions in force | **GMI-3** (prediction ledger and forecasting) remains prohibited (ratification R5); nothing here lifts it. SUI-1 v1.2 and SUI-2 v1.0 frozen. 2022+ protected. £0 |

---

## 1. Eight-engine responsibility map (including OIMSI and EID-01 placement)

| Engine | Owns (unchanged GMI contract) | ACI stage | OIMSI items | EID-01 items | Must never |
|---|---|---|---|---|---|
| **OBS** Observation | Source adapters, bitemporal store, sessions / rolls / calendars, data quality | OBSERVE | Option definitions, quotes, OI, settlements | Funding rates, settlement calendars, grid / GNSS / maritime / industrial series | Back-fill; derive from outcomes |
| **BRE** Behaviour Recognition | Versioned event detectors, episodes, **INFERRED annotation store** | INTERPRET | Wall-touch detectors (A, B, C); dealer-exposure estimates (INFERRED) | Spike / disruption event detectors (for example SOFR spike, chokepoint shortfall) | Emit state; change a detector without a version |
| **MSE** Market State | StateVector (vol_level, vol_change, directionality, liquidity, stability); transitions | INTERPRET | Implied-vol level and implied distribution (PROXY) as state context | Macro / funding PROXY states (strata) | Full-sample statistics; read retro labels |
| **XMR** Cross-Market | Relationship and divergence records, stability flags | INTERPRET | Cross-venue implied-vol relations (NQ vs QQQ vs NDX) | Funding ↔ FX ↔ index relationships | Causal labels |
| **HDE** Hypothesis Discovery | Hypothesis drafts; repackaging check | HYPOTHESIZE | Drafts extending O1 / O2 / A5 | EID drafts | Freeze, run or score |
| **PIE** Predictive Intelligence | Forecast models, calibration, model registry | PREDICT (**GMI-3-gated**) | Market-implied distribution as a *benchmark only* | — | Write outcomes; revise predictions |
| **EME** Evidence & Memory | Ledgers, evaluator, findings memory, episode index, reliability monitor | REMEMBER, EVALUATE, LEARN | MECH-OPT family findings | EID findings, negatives, case studies (H4) | Expose memory before `learned_at` |
| **DIE** Decision Intelligence | Decision records; evidence-tier gate | (consumer) | None | None | Act below tier; broker paths |

**Lifecycle & Operations Plane** (not an engine):
* **Owns only operational records:** `WatermarkRecord`, `JobRun`, `CheckpointRecord`, `HealthRecord`.
* **Coordinates:** `advance()` calls across engines in dependency order.
* **Never:** computes a market quantity or owns a market record (F-6).

---

## 2. Lifecycle & Operations Plane (specification)

| Component | Function | Reuse | Status |
|---|---|---|---|
| Watermark coordinator | Per stream: the high-water mark of `available_time` processed, allowed-lateness policy, checkpoint pointer | New (thin), on `aurum_core.research_scheduler` (insert-only job rows) | [PROPOSED]. `research_scheduler` [EXISTING, fixture-tested; Postgres-backed; not run in this review] |
| Dependency order | A static manifest of each engine's `advance()` inputs and outputs | `research_orchestrator` (multi-step workflows) | [EXISTING, fixture-tested] |
| Clock | `RealClock` (live) / `SimulatedClock` (replay) | `aurum_core.common.clock` (`SimulatedClock` class present at `clock.py:67` [verified]; the README still says it is "deferred", a stale README) | [EXISTING] |
| Event dispatch | In-process bus; Redis fan-out not built | `common.eventbus` | [INCOMPLETE] |
| Health and data quality | Missing / late data, stage failures, alerts | `shadow.monitoring`, `shadow.alerts`, `marketdata.providers.health` | [EXISTING, fixture-tested; never run on futures] |
| AI call budget | A per-day and per-trigger cap on `ai_gateway` calls | New (config + counter) | [PROPOSED]; `ai_gateway` is a STUB |

---

## 3. Continuous observation design

| Class | Candidate sources | Cadence | `available_time` rule | Label | Access tier (consolidated §13) |
|---|---|---|---|---|---|
| Futures (NQ, ES, ZN, CL, GC …) | Held CME NQ 1m 2010–21; forward: vendor not selected | 1 min | Bar end + capture latency (`mr1/sources.py`) | OBSERVED | Held / paid feed |
| FX (6E, 6B, 6J futures; spot) | CME FX futures (vendor); Fed H.10 (daily) | 1 min / daily | Bar end; H.10 publication time [UNVERIFIED] | OBSERVED | Paid / free + network |
| Other assets (rates, commodities, vol) | Cross-asset bars (quotes only, `crossasset_quotes.json`); VIX via FRED | Daily / hourly | Session close + lag | OBSERVED | Paid / free + key |
| Options (OIMSI) | CME options (Databento GLBX); OPRA | Quotes 1 min; OI daily | Receipt-based (`ts_recv`), WS-B §5.1 | OBSERVED / PROXY | Paid |
| Economic releases | ALFRED vintages (3 series cached); BLS / BEA schedules (BLS returns 403 to automated clients) | Per release | Schedule time and vintage date; the later wins | OBSERVED | Free + key / network |
| Central-bank announcements | FOMC (cached 2017–19); ECB, BoE, BoJ calendars and statements [UNVERIFIED access] | Scheduled | Scheduled release time | OBSERVED | Free + network |
| Funding and plumbing (EID H1–H6) | NY Fed reference rates; FRED CP / T-bill; H.4.1; TreasuryDirect calendars | Daily / weekly / calendar | Publication time (SOFR ≈ 08:00 ET, EFFR / OBFR ≈ 09:00 ET) | OBSERVED / PROXY | Free + network |
| Financial news | GDELT (free); paid feeds unaffordable | 15 min | First-seen + crawl lag; text immutable | OBSERVED (item); PROXY (tone); INTERPRETED (LLM) | Free + network + licence review |
| Geopolitical | GDELT events; GNSS interference (GPSJam, 2022+) | Daily | Map publication date | PROXY | Free + network; history protected |
| Infrastructure and physical (EID H7–H10) | ENTSO-E (token); IMF PortWatch; Sentinel-5P | Daily | Publication / processing time | OBSERVED / PROXY | Free + network / credential |
| Cross-market relationships | Derived (XMR) | Event-driven | Max of input availability | OBSERVED statistic | — |

**Rules:**
* Every source enters only through a versioned adapter with a tested availability rule.
* An unreachable source yields `UNAVAILABLE`, never a gap.
* Historical facts are read once per code version.
* New sources are added only with a declared use (proposal §13: "more data is not automatically better").

---

## 4. Persistent market memory (refinements to proposal §6)

1. **Contents.** Proposal layers M-1 … M-6 plus:
   * **data-quality records** (per fact and per bar: quality flags, imputation counts, the SUI-2 §2 validity
     classes);
   * **provenance records** (source, request, file hash, adapter version);
   * **experiment verdict records** in the registry vocabulary: SUPPORTED_DEV / INCONCLUSIVE / NEGATIVE / NO-GO /
     BLOCKED / INSUFFICIENT_EVIDENCE.
2. **Similarity is not predictive value.**
   * Every `AnalogueResult` carries `predictive_status ∈ {NOT_ESTABLISHED, REGISTERED_MODEL:<id>@<ver>}`.
   * Only a registered PIE model (**GMI-3-gated**) can turn analogues into a forecast.
   * Retrieval itself is descriptive (OBSERVED statistics of past episodes with outcome `available_time ≤ T`).
3. **Negative findings first.** The seed migration writes all registry rows, including 46 rejected and 15 blocked
   from the findings map (`research/mbil/FINDINGS_MAP.csv`), before any positive one. It also writes the EID and
   OIMSI audit results as `FindingRecord`s of class "literature / feasibility", not "empirical".
4. **Versioning.** A memory record is immutable. A revision is a new version with `supersedes`. Search returns the
   version visible at `as_of`.

---

## 5. Incremental processing invariant (mandatory)

### 5.1 Definition

Let I(T) be the information set: every fact with `available_time ≤ T`, as recorded in the bitemporal store. Let V be
the full version vector (code, spec, data-manifest, model hashes).

For every derived stream D and every T:

> **advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V)**

The equality is byte-identical over the content hash; `recorded_time` is excluded from the hash, as in
`research/mbil/sui1/availability.py`.

**Live-mode availability rule (required for the invariant to be meaningful):**
* `available_time = max(source-defined availability, receipt time)`.
* A fact that arrives late is **never back-dated**. Its availability is its receipt.
* So "the same information" is well defined in both replay and live operation.

### 5.2 Test families (designed; not implemented; not run)

| ID | Property | Test procedure | Pass criterion |
|---|---|---|---|
| **INV-1** Deterministic reproducibility | Same I, V ⇒ same outputs | Run the full replay twice, in different processes and on different machines; compare log head hashes and per-record hashes | 100% identical |
| **INV-2** Availability timestamps | No record uses a fact with `available_time > T` | (a) Prefix truncation: delete facts with `available_time ≥ T`; recompute; compare. (b) Future perturbation. (c) A planted future fact must be invisible | 0 mismatches |
| **INV-3** State persistence | Checkpoint → restore → continue ≡ uninterrupted | For random cut points: serialise state, restart the process, continue; compare with an uninterrupted run | 100% identical; state hash matches |
| **INV-4** Duplicate-event handling | Re-delivering a fact is a no-op; conflicting duplicates are quarantined | Inject (a) exact duplicates (same content hash), (b) same key with different payload | (a) Outputs unchanged. (b) A `QUARANTINED` quality record; the downstream sees the first accepted version only; an alert is raised |
| **INV-5** Recovery after interruption | Crash at any point ⇒ resume yields the uninterrupted result | Fault injection: kill the process during write, between write and watermark update, and during checkpoint; resume | Identical outputs; no partial record visible (write-ahead plus atomic watermark commit) |
| **INV-6** Reprocessing | A code or spec version change recomputes into a new version namespace; the old outputs are preserved | Bump V for one stream; run | Old namespace byte-identical and still readable; new namespace equals a full recompute under the new V; no record mixes versions |
| **INV-7** Versioning | Every record carries V; consumers reject mixed-version inputs | Feed a consumer inputs from two versions of an upstream | Consumer refuses (error record), never silently mixes |
| **INV-8** Data-quality changes / revisions | A correction is a new vintage. Records issued before its `available_time` are unchanged; later records reflect it | Inject a revised fact (vintage 2) after the original | Pre-revision records unchanged (hash); post-revision records equal a full recompute with both vintages; the `as_of` view returns the correct vintage at each T |
| **INV-9** Causal ordering | Out-of-order arrival within allowed lateness gives the same result as in-order; beyond lateness, the late-fact policy applies | Shuffle arrival order within the lateness window; deliver a fact after its window | Within the window: identical to in-order. Beyond: the fact is stored with receipt-based availability, never back-dated; earlier records unchanged |

**Implementation requirements (for the future build):**
* idempotency key = content hash;
* atomic "write records then advance watermark" (a single transaction or write-ahead manifest);
* checkpoints keyed by (stream, watermark, V);
* the allowed-lateness window frozen per source;
* all tests in CI, extending the existing truncation-harness pattern (TPI 0 / 12,495 mismatches; MR1 leakage audit;
  SUI SYN2-15).

---

## 6. Learning and drift monitoring

| Function | Design | GMI-3 dependence |
|---|---|---|
| Incremental learning | L-1 memory updates; L-2 frozen adaptive rules (proposal §1.3) | L-1 none. L-2 applies to models, so it is **gated** |
| Forecast evaluation | Proper scoring rules vs registered baselines (proposal §8.3) | **Gated** (needs predictions) |
| Probability calibration | Calibration slope / intercept, reliability diagrams, PIT histograms | **Gated** for Aurum forecasts. **Not gated** for market-implied distributions (OIMSI H1-D calibration is a research experiment) |
| Deterioration monitoring | CUSUM / Page–Hinkley on loss differentials; coverage bands | Gated for models. **Not gated for relationships and findings** (XMR stability, finding decay) |
| Regime-specific evaluation | Strata from issue-time labels only; minimum cell size; descriptive unless preregistered | As above |
| Error analysis | Rule-triggered investigations; mechanical attribution (`mr1/investigate.py` categories); anti-hindsight rules | Gated for forecast errors; not gated for experiment post-mortems |
| Research discovery | HDE drafts from memory, flags and AI proposals; repackaging check | Not gated |
| **Controlled model updates** | CMU-1 draft → CMU-2 preregistration (frozen spec + code hash) → CMU-3 synthetic gates → CMU-4 single evaluation on data not used to develop the model (forward-independent for skill claims) → CMU-5 owner approval → CMU-6 new version released, the old one kept → CMU-7 post-release monitoring with frozen failure rules | Applies once GMI-3 exists |

---

## 7. Components developable independently of GMI-3

| Component | Independent of GMI-3? | Reason |
|---|---|---|
| ACI-0 record schemas and lifecycle contract | Yes | Documents and schemas |
| ACI-1 memory seed, search, repackaging check | Yes | No predictions |
| ACI-3 incremental runtime and INV-1 … INV-9 harness | Yes | Infrastructure |
| ACI-4 episode index and **descriptive** analogue retrieval | Yes | Retrieval only; the analogue *forecaster* is gated |
| ACI-5 calendar, macro and funding observation adapters | Yes | Observation |
| ACI-9 news ingestion and deterministic tagging | Yes | Observation |
| Relationship and finding drift monitoring | Yes | No predictions |
| OIMSI observation adapters, detectors and research experiments | Yes | Research tests under the existing preregistration regime. They produce findings, not a prediction ledger |
| EID adapters, detectors and research experiments | Yes | Same |
| **Prediction ledger, outcome store for predictions, forecast scoring, model registry, L-2 adaptive models, ACI-2 / ACI-6 / ACI-8** | **No: GMI-3** | Prohibited until a separate authorisation |

---

## 8. SUI-2 decisions B1–B4: exact text and dependencies

Source: `research/mbil/sui2_audit/SUI2_SPEC_INTEGRITY_AUDIT.md` (commit `655cd15`). **Answers are not assumed.**

| ID | Exact open item (from the audit) | Depends on it | Can work proceed? |
|---|---|---|---|
| **B1** | E3: imputation at the start of a bar can inflate ρ and r; the premise in P §2 (line 40: "Flat-filled minutes can only shrink a bar's range and its return magnitude") is false | SUI-2 implementation → intraday MSE state used for ACI analogue signatures, ACI strata and OIMSI / EID intraday state strata | Yes, using session-scale `mr1/conditions.py` states or the frozen SUI-1 v1.2 labels (DIAGNOSTIC). Intraday SUI-2 strata are deferred |
| **B2** | Invalid bars in the confirmation sequence and the evaluation count (skip vs insufficient reading; P §2 line 29 vs §3 lines 75–77) | Same as B1; also the INV-8 data-quality behaviour of the SUI-2 stream | Same |
| **B3** | N→E post-confirmation return to neutral: one record, two categories (P §4.3 lines 160–175) | SUI-2 lifecycle reporting; ACI memory classification of transition outcomes | Same |
| **B4** | n_gate for per-session null rates (sessions vs replicates; SS §1, SYN2-9) | The SUI-2 synthetic gate run only | Independent of ACI / OIMSI / EID |

---

## 9. Staged implementation (ACI; updated)

| Stage | Content | Gate |
|---|---|---|
| ACI-0 | Schemas; lifecycle contract; evidence modes; GR-31 … 37 ratified | AR-1, AR-2 |
| ACI-1 | Memory seed (registry + findings map + OIMSI / EID audit findings), search, repackaging check | AR-5 |
| ACI-3 | Incremental runtime + the INV-1 … INV-9 harness on synthetic and held replay | AR-5 |
| ACI-4 | Episode index + descriptive analogue retrieval (session-scale until B1–B3) | AR-5 |
| ACI-5 | Calendar / macro / funding adapters (free sources) | AR-8 (network, free credentials) |
| ACI-9 | News ingestion (GDELT) + deterministic tagging | AR-8 + licence review |
| ACI-2, ACI-6 | Prediction ledger, evaluator, decision assessments | **Separate GMI-3 authorisation** (not requested here) |
| ACI-7, ACI-8 | Live observation, forward-independent evaluation | Hosting, feed and anchoring authorisations; GMI-3 for predictions |
| ACI-10 | AI interpretation plane | LLM budget; post-cutoff forward only |
