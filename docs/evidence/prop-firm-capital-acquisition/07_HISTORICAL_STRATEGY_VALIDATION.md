# 07 · Historical strategy validation

**How it was run:**
- **Frozen rules:** `STRATEGY_PREREGISTRATION.md`, sha256 `aadcc535d6f0d84c…`, frozen before any run.
- **Runner:** `run_strategy_validation.py`.
- **Results:** `results/strategy_validation.json`.
- **Trades:** `results/strategy_trades.csv.gz`, which holds R and points only. Vendor price levels are omitted because the LSE licence is unverified.

**Data:**
- **Bars:** LSE `NQ.F` 1-minute, 2016-05-29 → 2026-09-30, 3,604,213 bars.
- **Integrity:** 0 out of order, 0 duplicates, 0 OHLC errors.
- **Clock check:** the 09:30 ET volume ratio is 9.7×, against 1.49× at 08:30 and 0.88× at 10:30.
- **Sessions:** 2,517 eligible.
  - discovery (2016–2021): 1,371;
  - validation (2022–2023): 496;
  - holdout (2024 → 2026-09): 650.

**Execution:**
- next-bar-open entries, stop-first on ambiguous bars;
- MNQ costs: 1 tick in, 2 ticks on stops, 1 tick on time exits, 0.62 pt commission round trip;
- stress = 2×.

## Results (net R per trade after costs)

| Strategy | Trades | Discovery | Validation | **Holdout** | Holdout at 2× cost | Gross (full) | Win rate | Avg win / loss | PF (full) | Median stop |
|---|---|---|---|---|---|---|---|---|---|---|
| **S1 ORB30-EOD** | 2,390 | −0.013 | +0.076 | **+0.076** | +0.065 | +0.053 | 46.2% | +1.00 / −0.81 | 1.06 | 78 pts |
| S2 ORB15-2R | 2,456 | −0.053 | −0.026 | +0.021 | −0.003 | +0.026 | 35.5% | +1.81 / −1.04 | 0.96 | 34 pts |
| S3 IMOM | 1,786 | −0.103 | −0.096 | −0.037 | −0.066 | −0.015 | 41.8% | +0.79 / −0.72 | 0.80 | 29 pts |

**Random-timing null** (S0, 1,000 runs on the holdout): mean −3.1 R, 95th percentile +37.8 R. S1's holdout total is +47.4 R.

## Pre-registered criteria

| Criterion | S1 | S2 | S3 |
|---|---|---|---|
| 1. Net > 0 in discovery, validation and holdout | **no** (discovery −0.013) | no | no |
| 2. Holdout bootstrap P(mean ≤ 0) < 0.05 after Holm (3 strategies) | **no** (raw 0.038, Holm 0.114) | no (Holm 0.70) | no (0.83) |
| 3. Beats the random-timing null's 95th percentile | yes | no | no |
| 4. Holdout > 0 at 2× costs | yes | no | no |
| 5. No year > 50% of net | **no** (2024 = 54%) | no | no |
| **Verdict** | **NOT VALIDATED** | NOT VALIDATED | NOT VALIDATED |

## What the evidence says

- **No strategy is validated.** Under the frozen rules, none of S1, S2 or S3 may be called an edge. That matches the prior record: P834 put ORB at +0.0014 R, t 0.36, "Verdict A"; P911 found no validated edge.
- **S1 is the only family with a consistent recent sign.**
  - **By year (net R):** 2016 −7, 2017 −16, 2018 −9, 2019 −10, 2020 +6, 2021 +20, 2022 +23, 2023 +13, 2024 +36, 2025 +13, 2026 −1.
  - **Gross positive** (+0.053 R).
  - **Survives 2× costs in the holdout.**
  - **Possible reasons:** a regime shift after 2019 (wider ranges, more trend days) or chance. Ten years cannot tell which: it fails Holm and is negative 2016–2019.
  - **Status:** an **unvalidated lead**, not an edge.
- **S2 is rejected.** The tighter stop and fixed target make costs bite (gross +0.026, net −0.028).
- **S3 is rejected.** Intraday momentum is negative before costs on NQ in every split.

## How these distributions are used downstream

- **Labelled EMPIRICAL-UNVALIDATED, never as an edge.** Each strategy's real net-R trades, with each trade's measured MAE and MFE, feed the account engine.
- **Three variants of S1** bound its strategy uncertainty:
  - `S1_full` (+0.028 R);
  - `S1_discovery` (−0.013 R, pessimistic);
  - `S1_holdout` (+0.076 R, optimistic).

## Data and validation limits

- **Bars, not ticks.**
  - Fills are modelled with MNQ costs and are not observed.
  - Stops use a bar's high and low.
- **The NQ.F continuous ticker's roll method is undocumented.** No intraday roll jump was found.
- **Vendor licence UNVERIFIED.**
- **Gold (GC.F) was not tested**, because the LSE key was deleted for security after the previous screen. Order-flow and event strategies need data that is not available.
