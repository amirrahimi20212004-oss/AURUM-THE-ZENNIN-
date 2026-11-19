# Aurum Governance Requirements (GMIS)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Status | PROPOSED. Binding once ratified (GMI-0) |
| Sources | The owner's ten principles; platform principles P-01…P-14 (docs/02); Blueprint §2; MBIL-1 §8, coherence review §6; ADR-MBIL-001 G1–G9; standing programme constraints |

**Status column:**

| Status | Meaning |
|---|---|
| **EXISTS** | Enforced somewhere today, with evidence |
| **PARTIAL** | Enforced in some studies or modules only |
| **MISSING** | Not enforced |

---

## 1. The ten owner principles as enforceable requirements

| ID | Principle | Requirement | Enforcement / verification | Status |
|---|---|---|---|---|
| **GR-01** | Deterministic calculations separate from AI interpretation | Every number is produced by versioned deterministic code. `ai_gateway` is the only LLM egress and may write only text and enumerations | Import-linter contract (existing two-plane contracts); schema check that AI outputs have no numeric fields | EXISTS (platform P-04, import-linter); `ai_gateway` is a stub |
| **GR-02** | Every observation has event time and availability time | `event_time`, `available_time`, `recorded_time` stored independently; never derived from each other at read time. `UNAVAILABLE` is a value | Schema validation; per-source availability-rule tests (Replay design §2) | PARTIAL (`mr1` store; ADR-MBIL-001 G7; not in `marketdata`) |
| **GR-03** | Predictions timestamped and preserved before outcomes | `PredictionRecord` hashed and appended before its target interval starts; `issued_time` ≤ interval start; append-only, hash-chained; **REPLAY vs FORWARD label** mandatory (a replay-issued prediction over a known period is never presented as a forward prediction) | Hash-chain verification; mutation test (altering a stored prediction breaks the chain); label CI | PARTIAL (`mr1` hash-chained decision logs; no platform prediction ledger) |
| **GR-04** | Historical replay must not expose future information | `as_of(T)` is the only read path; prefix-truncation equality (0 mismatches) for every derived record; future-perturbation invariance | CI truncation harness (TPI pattern); MR1 leakage audit pattern | PARTIAL (per study) |
| **GR-05** | Forecasts distinguish direction, magnitude, volatility and uncertainty | Separate typed fields: `direction` (probability), `magnitude` (absolute move or range), `volatility` (σ or variance), `uncertainty` (interval or distribution plus estimation error). **A range is never used as a volatility, and neither is used as downside risk, without a declared, validated mapping** | Schema; reviewer checklist; VCOD-1 precedent | MISSING (each study has its own schema) |
| **GR-06** | Correlation is not causation | `RelationshipRecord` carries the label OBSERVED (statistic). Causal wording requires a `causal_reasoning` record with explicit assumptions and a preregistered test design | Text lint on record descriptions and reports; review | PARTIAL (PSP/SMT audit wording) |
| **GR-07** | Inferred participant behaviour never presented as observed positioning | INFERRED annotations live in separate stores (e.g. TPI cohort annotations), never in OBS fields. Only measured sources (CFTC COT, exchange OI) may be labelled OBSERVED positioning | Store separation; label CI | PARTIAL (MBIL design; TPI) |
| **GR-08** | Decision outputs include evidence, confidence, invalidation conditions and risk constraints | `DecisionRecord` mandatory fields: evidence refs (prediction / state / finding ids with tiers), confidence (calibrated where available, else categorical with its basis), invalidation conditions (observable, time-bounded), risk constraints (with rule provenance), costs, expected net value | Schema validation; persisted for every step | PARTIAL (`mr1` decision records; `decision_engine` takes caller-supplied confidence) |
| **GR-09** | WAIT and NO TRADE are valid outputs | WAIT is the default. NO TRADE is mandatory under data, evidence, reliability, risk or governance blocks (Architecture §2 definitions) | Tests: degraded data ⇒ NO TRADE; tier below the minimum ⇒ no BUY / SELL | PARTIAL (`strategies.NoTrade`; `mr1` WAIT 21/21) |
| **GR-10** | Every model has performance monitoring and failure criteria | Each PIE model registers, before use: benchmark, loss, calibration bands, monitoring window, failure rule (e.g. loss worse than the benchmark beyond a bound for N windows; calibration slope outside [0.8, 1.2]) and consequence (ReliabilityFlag ⇒ DIE NO TRADE for decisions that depend on it). Flags never auto-modify a model | Model-registry validation; reliability-monitor tests | MISSING (`learning` stub) |

## 2. Data protection and evidence budget

| ID | Requirement | Status |
|---|---|---|
| **GR-11** | **Protected data refused at load:** 2022+ for all instruments; the 18 contaminated files; the LSE 2024–26 copy (PREVIOUSLY ACCESSED / UNCERTAIN; never confirmatory, per the VCOD-1 decision record) | PARTIAL (per-study guards) |
| **GR-12** | **Chronology:** a period that generated or revised a hypothesis never confirms it. Explored periods are labelled (DEV 2017–21 exhausted; 2010–16 partly used) | EXISTS (procedure) |
| **GR-13** | **Access logging:** every read of a protected or confirmatory dataset is logged (who, when, what, why) in an append-only log, so a holdout can be demonstrated clean in future | MISSING |
| **GR-14** | **Independent-data budget:** each confirmatory sample may be spent once per frozen batch; the exposure ledger records which hypotheses saw which data | PARTIAL (holdout sentinel; no exposure ledger) |
| **GR-15** | **No purchase, download, feed or paid service without explicit owner approval** of the exact quote and cap | EXISTS (approval files) |
| **GR-16** | **No raw market data committed to git**; durable storage chosen by the owner, hash-verified | PARTIAL (not committed; not durable) |

## 3. Statistical and research integrity

| ID | Requirement | Status |
|---|---|---|
| **GR-17** | Full-sample statistics (quantiles, standardisation, propensity models) are labelled RETROSPECTIVE and never enter real-time inputs | PARTIAL (ADR-MBIL-001 G2; existing violations identified) |
| **GR-18** | Preregistration before data: frozen spec + code hash + synthetic tests passing + approval file; one run; defects stop the run (fix only with approval) | EXISTS (lab practice) |
| **GR-19** | Multiplicity: every primary is recorded in the ledger with its family and the programme count K. Separate familywise corrections are never presented as programme-level control | PARTIAL |
| **GR-20** | Forbidden edges enforced by import contracts (dependency graph §5) | PARTIAL (platform import-linter; lab none) |
| **GR-21** | Rejected and inconclusive results are memory, not waste: no re-test of a rejected mechanism without a documented new economic rationale and fresh data; HDE repackaging check against the full registry | PARTIAL (`mr1` duplicate check; reset documents) |
| **GR-22** | A positive result is never permission to trade, purchase or promote. Promotion needs a human identity (NG-06) | EXISTS |
| **GR-23** | Epistemic labels on every field (OBSERVED / PROXY / INFERRED / INTERPRETED / RETROSPECTIVE / METADATA) | PARTIAL (TPI, MBIL) |

## 4. AI, decisions and operations

| ID | Requirement | Status |
|---|---|---|
| **GR-24** | **LLM contamination rule:** any LLM-dependent component replayed over periods before the model's training cutoff is contaminated. It demonstrates mechanics only; LLM value is validated only forward or post-cutoff | EXISTS (Blueprint §2.3, design); not enforceable until `ai_gateway` exists |
| **GR-25** | No broker connectivity, order submission, live or paper trading, wallets or transactions without separate explicit authorisation | EXISTS (standing constraint) |
| **GR-26** | **Rule provenance:** every account, firm or execution constraint used by DIE carries a source, a retrieval date and VERIFIED / UNVERIFIED status. UNVERIFIED rules can only produce NO TRADE or descriptive output | MISSING (VCOD-1 D4 / D4a) |
| **GR-27** | Secrets never printed or logged; credentials only by proxy injection; personal identifiers redacted from committed files | EXISTS |
| **GR-28** | Frozen artefacts are never edited. Revisions are new versioned files with their own freeze records (MBIL v1.0 / v1.1 precedent). Owner closures may update a registry row in place only with the prior values preserved in a decision record (ONZ, VCOD-1 precedent) | EXISTS |
| **GR-29** | Reproducibility fingerprint on every derived record: code, spec, data manifest and model hashes (docs/04 §9 extended) | PARTIAL |
| **GR-30** | Unknowns are recorded as unknown (e.g. WTA; CME 2024–26 metadata), never filled in by assumption | EXISTS (practice) |

## 5. Acceptance checklist for any GMIS milestone

1. Spec and preregistration frozen; code hash recorded; synthetic tests pass before any real data.
2. Guard tests: every protected name and date refused (GR-11).
3. Truncation and future-perturbation tests: 0 mismatches (GR-04).
4. Schema validation of all emitted records (GR-02, -03, -05, -08, -23).
5. Import contracts green (GR-01, -20).
6. No frozen file changed (hash comparison); registry changes only as authorised (GR-28).
7. A report states what is proven, what is not, the evidence labels and the next decision needed.
