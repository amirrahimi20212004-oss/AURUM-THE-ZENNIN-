# /docs/40-first-real-data-validation-plan.md

# Project Aurum — First Real-Data Validation Plan

| Field | Value |
|---|---|
| Document ID | DOC-40 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 23, direct task instruction |
| Not a `docs/05` §8 checklist item | See `docs/36` §1's identical note. |

**This document describes a procedure for a future milestone. No step below has been executed.** No real, certified, `source_origin="real_market"` dataset exists as of this milestone (`docs/39`). Nothing in this document may be read as a claim that feature computation, regime classification, strategy backtests, or any validation gate has run against real data — that would be exactly the "fake real-data research result" every milestone to date has been instructed to avoid.

---

## 1. Preconditions

Before any step below may begin: a real vendor credential must exist (`docs/39` §4), a real historical file must have been imported with `SOURCE_ORIGIN=real_market`, and `assert_dataset_promotable_for_research` must have passed for it (`docs/36` §7). Until then, this entire document is a plan, not a report.

## 2. Step 1 — Feature Computation Over Certified Real Data

Run `aurum_core.feature_mining`'s engine (`docs/35`) over the certified dataset's bars (converted to `feature_mining.feature.MarketBar` — a self-contained input model with no import from `marketdata`, so this conversion is a simple, disclosed adapter step, not a new architectural coupling). Record which of the thirty registered v1 features compute cleanly (`OK`) versus `WARMUP`/`UNAVAILABLE` against real intraday gaps and real weekend closures — this is the first time any feature in that registry will have seen non-synthetic data.

## 3. Step 2 — Regime Classification Over Certified Real Data

Feed the resulting feature vectors through `aurum_core.intelligence`'s regime engine (`docs/17`) in an offline/research capacity (never live — no live wiring exists or is proposed here). Compare classified regimes against the RP-xx threshold research defaults `docs/10` documents as unvalidated (B-06) — this is the first opportunity to observe whether those defaults produce plausible regime sequences against real price action.

## 4. Step 3 — Strategy Backtests Over Certified Real Data

Run each of the four implemented strategies (`docs/24` Failed Breakout, `docs/25` Opening Drive, plus Trend Pullback and the Milestone 8 opening-drive rules already in `apps/core/src/aurum_core/strategies/`) through `aurum_core.research`'s backtest engine against the certified dataset's resampled candles (`dataset_resampling.py`, `docs/36` §8). Every strategy's own `docs/05` §16 approval checklist remains unsigned regardless of this step's outcome — a real backtest result does not itself constitute strategy approval.

## 5. Step 4 — Validation Gates

Run `research.validation`'s full gate suite (`docs/27`, VG-01…10) against the Step 3 backtest results. `docs/27` §9 already discloses that its thresholds are research defaults, not validated against real trade data — this step is precisely that validation, the first time it becomes possible.

## 6. Step 5 — Probability Analysis

Feed completed real-data backtest trades through `edge`'s evidence pipeline (`docs/31`/ADR-0018) into `aurum_core.probability`'s Beta-Binomial calibration engine (`docs/32`). Compare calibrated win-probability estimates against whatever raw win rate the real trades actually show — the first genuine test of that engine's calibration quality outside synthetic/paper data.

## 7. Step 6 — Execution-Cost Assumptions

`aurum_core.execution_analysis` (`docs/33`) requires a caller-assembled `TradeExecutionRecord` including a `CostModel`; no real cost model is persisted anywhere in this platform (that document's own disclosed gap). This step would require either a real broker's confirmed fee/spread schedule (tied to B-04, broker contract specifications) or an explicitly labelled assumed cost model — never presented as confirmed if assumed.

## 8. Step 7 — Cross-Instrument Comparison

Once at least two of the three Version-1 instruments (`XAU/USD`, `EUR/USD`, `NAS100`) have independently certified real datasets, repeat Steps 1–6 for each and compare feature/regime/strategy behaviour across instruments — the first genuine cross-instrument validation this platform will have performed against real data (`docs/34`'s discovery framework's own cross-instrument vocabulary exists already; this would be its first real-data exercise).

## 9. Explicit Non-Claims

- No step above has produced a number, a chart, or a verdict as of this milestone.
- Nothing in `docs/34`/`docs/35`'s discovery/feature-mining frameworks has evaluated real data — every hypothesis, feature-importance statistic, and validation result on record anywhere in this platform today is against synthetic or paper-simulated data only.
- This plan does not authorize starting Steps 1–7 automatically the moment a vendor credential appears — each step is its own unit of work, subject to the same "brutally honest, no fabricated result" discipline every milestone in this project has been held to.
