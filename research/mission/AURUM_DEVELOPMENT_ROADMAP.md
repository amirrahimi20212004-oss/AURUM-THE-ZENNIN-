# Aurum Development Roadmap (GMIS)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Status | PROPOSED. **No milestone is authorised by this document** |
| Basis | Gap analysis; dependency graph; MBIL-1 coherence review stages S0–S8 (reused, not redefined) |

---

## 1. Milestones

| ID | Milestone | Capabilities | Content | Depends on | Data / cost | Acceptance (all required) |
|---|---|---|---|---|---|---|
| **GMI-0** | Mission ratification | All | Owner approval of the GMIS umbrella; capability ownership (§3 of the gap analysis); WTA identified; ADR-MBIL-001 and SUI-1 checklist A1–A4 decided | — | £0; documents only | Owner decisions recorded |
| **GMI-1** | **SUI-1 step D1: governance minimum + observation core + state, synthetic gates only** (= MBIL S0 + minimal S1 + S2 + S3 core) | OBS, MSE, EME (guards) | Shared guard library (refuses the protected / contaminated files and 2022+); label CI; futures session / roll contract extracted (behaviour unchanged); bitemporal store with `as_of`; StateVector (vol_change, directionality, stability); versioned TransitionEvents; retro-label isolation; synthetic generator; SYN-1…SYN-10 | GMI-0 | £0; **no market data loaded beyond synthetic and fixtures** | SYN-1…10 pass as preregistered; guard tests refuse every protected name and date; prefix-truncation 0 mismatches on fixtures; no frozen file changed (hash check B1–B4) |
| **GMI-2** | SUI-1 step D2: one real-data run | OBS, MSE | One run on held CME NQ 1m 2010–2021 (segments A 1,571 / B 1,143 sessions) | GMI-1 pass | £0; held data | F1–F6 reported with the preregistered verdict; projection-agreement report vs `RegimeEngine` / `analytics.regime` / `mr1.conditions`; STOP afterwards |
| **GMI-3** | Prediction ledger + PIE observation mode | PIE, EME | `PredictionRecord` schema (direction / magnitude / volatility / uncertainty as separate fields); immutable, pre-interval hash; evaluator-only outcome store; frozen AP-H23 and MMF M3 / M4 **wrapped, not modified**, re-emitted on held data as REPLAY-labelled predictions; frozen per-model reliability rules (calibration slope band, loss vs benchmark, CUSUM on loss differentials) | GMI-1 | £0; held 2010–2021 | Byte-identical forecasts vs the frozen outputs (`out_2010_2016/*` hashes); 0 outcome reads before `available_time` (mutation test); every record labelled REPLAY, never "independent" |
| **GMI-4** | BRE detector registry | BRE | TPI v1 detectors registered unchanged; generic truncation harness; episode store; INFERRED annotation store separated | GMI-1 | £0 | Stage I content hash `dc225a13…` reproduced; 0 truncation mismatches |
| **GMI-5** | EME ledger v2 + exposure ledger + findings memory | EME, HDE | Typed ledger (copy of 117 rows; K count); exposure ledger (data seen per hypothesis); `FindingRecord` in `knowledge_graph_engine` with `learned_at`; registry-wide repackaging check for HDE drafts | GMI-3 | £0 | Ledger reproduces K = 74 and every row hash; memory invisible before `learned_at`; the repackaging check flags the known duplicates (e.g. TPI-A-D-F) |
| **GMI-6** | DIE replay decision records | DIE | `DecisionRecord` (BUY / SELL / WAIT / NO TRADE, evidence refs, confidence, invalidation, risk constraints, E[net value]); evidence-tier gate; WAIT vs NO TRADE rules; risk constraints only from verified rules (D11) else NO TRADE | GMI-2, GMI-3, GMI-5 | £0 | 100% of decision steps persisted (including WAIT); no BUY / SELL below the tier (expected: none today); invalidation conditions present on every record |
| **GMI-7** | XMR v0 (NQ / ES, held) | XMR | Point-in-time rolling relationships (correlation, beta, lead / lag) and PSP / SMT divergence events reused from `crossindex/xi_events.py`; stability flags; statistic labels only | GMI-1 | £0 (ES LSE 2017–21 held); multi-asset needs D9 purchase | Truncation 0 mismatches; reproduces Stage 0 event counts (239 primary events / 208 days); no causal wording in any record (CI lint) |
| **GMI-8** | Forward observation (no trading) | PIE, DIE, EME | Live predictions and decisions written before outcomes, from a forward feed; evaluator scores after the horizon | GMI-3, GMI-6; **D12 feed (owner)** | Feed cost [U] | Hash-chained pre-outcome records; clock audit; the first genuinely independent evaluation accumulates |
| **GMI-9** | AI interpretation plane | HDE, DIE (text) | `ai_gateway` text and enumerations; post-cutoff forward only | GMI-8 | API cost | Two-plane import contract; no numeric field writable; contamination flag on any pre-cutoff use |
| **GMI-P** | Promotion ADRs | All | Move stable lab layers into `aurum_core` behind existing seams | Each stage | £0 | Import-linter green; outputs byte-identical to the lab |

**Explicitly not on the roadmap now:**
* new outcome tests of intraday pattern families on 2017–21;
* order-flow purchases below decisive power;
* replacement forecasters under VCOD-1;
* account purchases;
* broker connectivity.

## 2. Prioritisation

**Scoring:** 1 (worst) to 5 (best) on each owner criterion. For complexity, cost and leakage risk, **5 = lowest
burden or risk**. Scores are this audit's judgements [I].

| Milestone | Strategic importance | Research value | Reuse | Data availability | Complexity (5 = simple) | Cost (5 = £0) | Leakage risk (5 = low) | Market-understanding gain | **Total / 40** |
|---|---|---|---|---|---|---|---|---|---|
| GMI-0 Ratification | 5 | 2 | 5 | 5 | 5 | 5 | 5 | 1 | 33 |
| **GMI-1 SUI-1 D1** | 5 | 4 | 4 | 5 | 3 | 5 | 5 | 3 | **34** |
| GMI-2 SUI-1 D2 | 4 | 5 | 4 | 5 | 4 | 5 | 4 | 4 | **35** |
| GMI-3 Prediction ledger | 5 | 3 | 5 | 5 | 3 | 5 | 4 | 2 | 32 |
| GMI-4 BRE registry | 3 | 3 | 5 | 5 | 4 | 5 | 4 | 2 | 31 |
| GMI-5 Ledger v2 / memory | 4 | 3 | 4 | 5 | 3 | 5 | 4 | 2 | 30 |
| GMI-6 DIE replay records | 4 | 2 | 4 | 5 | 3 | 5 | 4 | 2 | 29 |
| GMI-7 XMR v0 | 3 | 3 | 4 | 3 | 3 | 4 | 3 | 3 | 26 |
| GMI-8 Forward observation | 5 | 5 | 3 | 1 | 2 | 2 | 5 | 5 | 28 |
| GMI-9 AI plane | 2 | 2 | 2 | 3 | 2 | 2 | 2 | 2 | 17 |

**How to read the table:**
* GMI-2 scores marginally above GMI-1, but **depends on it** (GMI-2 cannot run until GMI-1's synthetic gates pass).
* GMI-8 has the highest information value about real skill. It is gated externally by the forward feed (D12).

**Recommended order:**
* **Critical path:** GMI-0 → GMI-1 → GMI-2.
* **In parallel after GMI-1:** GMI-3, GMI-4 and GMI-7.
* **Then:** GMI-5 → GMI-6.
* **When the owner provides D12:** GMI-8 starts as soon as GMI-3 and GMI-6 exist.

## 3. Phase view

| Phase | Milestones | Outcome |
|---|---|---|
| **Foundation** (£0, held data) | GMI-0 to GMI-2 | Governed observation + measured state and transitions; three regime notions reconciled by measurement |
| **Evidence loop** (£0, held data, replay-labelled) | GMI-3 to GMI-7 | Predictions, outcomes, memory, decisions and relationships as one auditable loop. No skill claims |
| **Independent evidence** (owner decisions) | GMI-8, D13 purchases | The first forecasts and decisions evaluated on data no model or person has seen |
| **Interpretation and promotion** | GMI-9, GMI-P | AI text plane; platform promotion |

## 4. Smallest useful next milestone: **GMI-1 = SUI-1 step D1** (synthetic gates only)

**Why this one:**
1. It is **already preregistered** (`research/mbil/SUI1_PREREGISTRATION.md`) with frozen definitions, gates and an
   implementation plan. GMIS adds no new scope.
2. It closes the **structural** gaps every capability shares: X-4 (futures session / roll contract), X-5 (shared
   guards), D2 (availability time). It also builds the first MSE.
3. **£0 and zero data risk.** Synthetic and fixture data only; no market outcome; no protected file.
4. It directly serves GMIS principles 2 (event and availability time), 4 (no future leakage in replay) and 10
   (failure criteria: DESIGN_INVALID on any gate failure).
5. Every later milestone depends on it (dependency graph §3).

**Prerequisite owner decisions** (unchanged from `SUI1_AUTHORIZATION_CHECKLIST.md`):

| Item | Decision needed |
|---|---|
| A1 | ADR-MBIL-001 |
| A2 | The SUI-1 preregistration |
| A3 | The synthetic-calibration rule |
| A4 | The real-data thresholds F2–F4 |

**Stop point:** report SYN-1…SYN-10. A failure means DESIGN_INVALID, followed by a proposed synthetic-only revision
for approval. GMI-2 needs a separate authorisation.

**If the owner prefers a non-MBIL first step:** GMI-3 (prediction ledger + PIE observation mode) is the alternative
smallest milestone. It best serves principles 3, 5 and 10. It depends on the GMI-1 guard library, so its first
deliverable would duplicate part of GMI-1.
