# Aurum Dependency Graph (GMIS)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Status | PROPOSED |
| Dependency IDs | D1–D8 are the MBIL-1 coherence review §5 IDs (unchanged); D9–D14 are new here |

---

## 1. Capability dependency graph

An arrow A → B means B needs A.

```mermaid
flowchart TB
  G0[Governance minimum<br/>guards, labels, exposure ledger v0<br/>D-S0] --> OBS
  D1[D1 futures session/roll contract] --> OBS
  D2[D2 availability-time stamping] --> OBS
  OBS[OBS Observation] --> BRE[BRE Behaviour]
  OBS --> MSE[MSE State + Transitions]
  OBS --> XMR[XMR Cross-market]
  D4[D4 canonical state ADR] --> MSE
  D5[D5 synthetic regime-switch generator] --> MSE
  D9[D9 multi-asset PIT bars] --> XMR
  D7[D7 PIT calendar / news] -.-> XMR
  D8[D8 order flow at scale] -.-> BRE
  D8 -.-> MSE
  BRE --> CTX[(Context records)]
  MSE --> CTX
  XMR --> CTX
  D3[D3 outcome store, evaluator-only writer] --> EME
  D6[D6 exposure ledger] --> EME
  D10[D10 prediction ledger] --> PIE
  CTX --> PIE[PIE Prediction]
  PIE --> EME[EME Evidence + Memory]
  EME --> HDE[HDE Hypothesis drafts]
  HDE --> EME
  EME --> DIE[DIE Decision]
  PIE --> DIE
  CTX --> DIE
  D11[D11 verified account / execution rules] --> DIE
  D12[D12 forward data feed] -.-> PIE
  D12 -.-> DIE
  D13[D13 independent evaluation data budget] -.-> EME
  D14[D14 ai_gateway] -.-> HDE
  D14 -.-> DIE
```

Solid arrows are buildable with held data at £0. Dashed arrows are not yet available: they need purchases, feeds or
authorisation.

## 2. Dependency register

| ID | Dependency | Needed by | Status | Cost / data | Blocking? |
|---|---|---|---|---|---|
| D-S0 | Shared guard library, label CI, exposure ledger v0, write-once / freeze helpers | Everything | Patterns exist in 4 places | £0 | Yes (first) |
| D1 | Futures session / roll contract | OBS and everything after it | Logic in `two_model`, `jdata`, `tpi` | £0 | Yes |
| D2 | Availability-time stamping in OBS | All `as_of` queries | `mr1` prototype | £0 | Yes |
| D3 | Separate outcome store, evaluator-only writer | EME, PIE scoring, memory | `mr1/outcomes.py` prototype | £0 | Yes for PIE / EME |
| D4 | Canonical state ADR (ADR-MBIL-001) | MSE | PROPOSED | £0 (owner approval) | Yes for MSE |
| D5 | Synthetic regime-switch generator | MSE transition tests | Specified in SUI-1 §4 | £0 | Yes for MTI |
| D6 | Exposure ledger (which data each hypothesis has seen) | EME, HDE | Partial (dossier inventory; registry) | £0 | Yes for confirmatory work |
| D7 | PIT economic calendar / news | XMR events, OBS | Partial: free FOMC times + ALFRED in `mr1` | Free / paid (undecided) | No (degrades to `UNAVAILABLE`) |
| D8 | Order flow at scale | BRE liquidity, MSE liquidity | 3.9% coverage | $49.98–$104.76 quotes | No (`liquidity = unavailable`) |
| **D9** | Multi-asset PIT bars (ES held 2017–21; ZN, 6E, GC, CL… not held) | XMR, multi-asset OBS / MSE | Quotes only | $0.26 daily, $4.51 hourly (quotes; approval) | Yes for XMR beyond NQ / ES |
| **D10** | Prediction ledger (immutable, pre-outcome hash) | PIE, DIE, EME | Absent (`mr1` decision log is closest) | £0 | Yes for PIE |
| **D11** | Verified account and execution rules (fees, payouts, holding, limits), with provenance | DIE risk constraints | **Missing** (VCOD-1 U-1) | £0 (owner supplies) | Yes for any account-level decision |
| **D12** | Forward / live futures data feed | Genuinely pre-outcome predictions; shadow | **Absent** | Unknown (owner decision) | Yes for independent forward evidence |
| **D13** | Independent evaluation data budget (never-viewed CME VAL $2.56; CME 2024–26 not held; new instruments) | EME confirmatory tests | See gap X-1 | Small purchases; authorisation | Yes for confirmation |
| **D14** | `ai_gateway` (text-only LLM egress) | HDE proposals, DIE briefings | Stub | API cost | No |

## 3. Critical path

```
D-S0 → D1 → D2 → OBS core → D4 → MSE (SUI-1)        [all £0, held data]
                     ↘ BRE registry (TPI unchanged)   [£0]
                     ↘ D3 + D10 → PIE observation mode (AP-H23 / MMF M3 on held data) → EME reliability monitor
                                                      → DIE WAIT/NO-TRADE records (replay)
Independent skill evidence: D12 (forward) or D13 (purchases)   [owner decisions]
```

**Longest internal chain:** D-S0 → D1 → D2 → OBS → MSE → context → PIE → EME → DIE.

**External gates** (nothing internal removes them):
* D11 (verified rules) for any account-level DIE output;
* D12 / D13 for any skill claim.

## 4. Module-level reuse dependencies (platform seams)

| GMIS layer | Reuses (seams; no rewrite) |
|---|---|
| OBS | `marketdata` (L0–L2, `MarketView`, fingerprints), `common.clock`, `intelligence.news` semantics, `market_universe` metadata; lab `mr1/pit_store`, `two_model` / `jdata` / `tpi` loaders |
| BRE | TPI `tpi_catalogue.py` (hash `b3a6c507…`), `build_catalogue.py` (hash `308cbddf…`), Stage I.5 code; `behavioural_finance` records |
| MSE | `intelligence.RegimeEngine` (projection target), `analytics.regime`, `mr1/conditions.py`; SUI-1 prereg |
| XMR | `relationship_discovery`, `analytics.{correlation, cointegration, lead_lag}`, `causal_reasoning` (assumptions); `crossindex/xi_events.py` |
| HDE | `hypothesis_engine`, `research.hypotheses`, `hypothesis_generation`; `mr1/investigate.py` duplicate check; findings map |
| PIE | `research/forecasting` (MMF, frozen), `academic/pilot/repro.py` (AP-H23); `probability`, `edge` calibration |
| EME | Lab registry CSV → `research_registry`; `audit`, `registry`; `validation_science`, `validation_evidence_engine`; `edge_intelligence`; `knowledge_graph_engine`; `mr1/ledger.py`, `knowledge.py` |
| DIE | `decision_engine`, `pipeline`, `strategies.framework` (`NoTrade`), `risk`, `paper`, `shadow`, `operator` briefing; `mr1/cycle.py` abstention; `two_model/src/prop.py` |

## 5. Forbidden dependencies (to be enforced by import-linter contracts)

| From | To | Reason |
|---|---|---|
| OBS, BRE, MSE, XMR, PIE inputs | Outcome store (except outcomes with `available_time ≤ T`) | Look-ahead |
| Anything except the detection-quality evaluator | `retro_labels` | Retrospective leakage |
| AI plane (`ai_gateway`) | Any numeric field or model parameter | Two-plane rule (P-04) |
| HDE | Detector definitions, thresholds, memory writes | Single ownership |
| DIE | Broker, order or `signals` paths | No execution authorisation |
| Memory | BRE / MSE parameters | Memory is advisory |
| Any lab or platform loader | Protected files (2022+, the 18 contaminated files, the LSE 2024–26 copy) | Protection |
