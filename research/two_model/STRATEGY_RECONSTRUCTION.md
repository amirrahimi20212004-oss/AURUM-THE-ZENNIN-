# Two-Model Strategy Reconstruction — Audit and Reconstruction

Date: 2026-11-08. Branch: `claude/wonderful-gauss-o1nb5r`. Directory: `research/two_model/`.

## 1. Phase 1 audit — what Aurum already had

| Area | Finding | Reused? |
|---|---|---|
| Scope | Aurum is an XAU/USD-first research platform (`apps/core`, 80+ docs). Version-1 instruments: XAU/USD, EUR/USD, NAS100. | — |
| Datasets | No persisted real-market dataset in the repo. Only synthetic samples (`tests/support/sample_datasets/*_5m_sample.csv`, 288 rows each) and a 240-row XAU fixture. None usable as evidence. | No |
| Vendor integration | `marketdata/_lse_http.py`, `dataset_vendor_lse.py` target the legacy LSE `/vault` API (`/vault/candles`), which still authenticates but whose export/options endpoints now answer **410 Gone**. LSE Data 3.0 moved to `download.londonstrategicedge.com/v3`. | Approach reused (stdlib HTTP, no key handling); new minimal v3 client written (`src/lse3_fetch.py`) |
| Strategy families | Trend Pullback (DOC-14), Failed Breakout (DOC-24), Opening Drive (DOC-25) — all XAU/USD, all "PROPOSED — UNAPPROVED", none validated on real data (DOC-14 §97 records that its regime gating never fired on the only real-data campaign). **No hypothesis has been disproven**, so nothing here is a duplicate of a rejected idea. Failed Breakout is mechanically closest to A1 (sweep and close back inside); A1 differs in instrument (NQ), reference levels (prior day/overnight), bias filter and exit design, so it is a separate hypothesis. | Concepts only |
| Execution model | DOC-11 fill rules (research.execution), `execution_analysis` waterfall. DB-backed and gold-specific. | Conventions mirrored (next-bar entry, adverse slippage); simulator rebuilt as a vectorised, DB-free module so 10⁶ control trades run in minutes |
| Prop-firm simulator | **None exists** in the repository. | Built (`src/prop.py`) |
| Experiment registry | `research_registry` module (DOC-51) is Postgres-backed infrastructure; no Postgres in this session. | Mirrored as `EXPERIMENT_REGISTRY.csv` (same fields: hypothesis, dataset, parameters, status, result) |
| Validation science | `research/validation_science`, `holdout_unlock.py` (governed holdout unlocking). | Principle reused: holdout is locked in code (`src/holdout.py`) and opens only for G3 survivors |

Missing data: see DATA_REQUIREMENTS.md (point-in-time options OI, CME L3/trade side, bid/ask, verified firm rules).

## 2. Source of the strategy description

The trader interview transcript is **not in the repository or the brief**. Both models are reconstructed from the
brief's bullet lists only. Where a rule was ambiguous, competing readings became separate preregistered hypotheses
(A1–A4; B-A…B-F) rather than parameters to be optimised. No rule was adjusted after results were seen.

## 3. Reconstruction summary

* **Model A (challenge passing)** — MODEL_A_SPECIFICATION.md. Bias from 15m swing structure; sweepable levels =
  prior-day RTH and overnight extremes, or a 60-minute consolidation; trigger = sweep-and-reclaim (or breakout);
  25-pt stop, break-even at +1R, 1.6R target; prop sizing studied separately.
* **Model B (funded trading)** — MODEL_B_SPECIFICATION.md. 5m local-extreme rejection at RTH; filters = prior-day
  volume profile, TPO profile, failed auction; options and absorption components BLOCKED; 12.5-pt stop, 50% partial
  at +1R, runner to VWAP.

Results: see STATISTICAL_VALIDATION.md and FINAL_RESEARCH_VERDICT.md.

**Addendum 2026-11-08.** The interview was supplied after the v1 runs. §2 above describes the v1 basis and is
kept as written. The interview-to-code traceability, the materiality assessment, and the versioned v2 hypotheses are
in ORIGINAL_INTERVIEW_RECONSTRUCTION_AUDIT.md, MODEL_A_SPECIFICATION_v2.md and MODEL_B_SPECIFICATION_v2.md.
