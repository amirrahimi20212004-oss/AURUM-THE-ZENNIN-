# Statistical Validation

All numbers in this document are rendered by `src/report.py` from `results/*.json`; none was typed by hand.

## 1. Protocol (preregistered, commit `2066bcc`, before any result existed)

* Chronological splits: **DEV** 2017-04-03 → 2021-12-31 (991 tradeable sessions), **VAL** 2022-01-01 → 2023-12-31
  (428), **HOLDOUT** 2024-01-01 → 2026-11-06 (617, **unopened**).
* No parameter was fitted. Each ambiguous rule is a separate hypothesis; every hypothesis has fixed parameters.
* Look-ahead controls: bars are used only after their close; entries are at the next bar's open; 15m pivots count only
  once confirmed by three closed bars; prior-day profiles use the previous session only; the 20-session range median
  is lagged one session; consolidation levels freeze at the 5m close before the sweep bar.
* Warm-start contamination: indicators that need history (20-session median range, 15m swing pivots) start from the
  first data bar in 2017-04. Sessions without a 20-session history are not tradeable, and no state carries from DEV
  into VAL beyond those causal rolling windows.
* Uncertainty: day-block bootstrap (2,000 resamples of sessions) for mean R; Wilson intervals for P(+1R first).
* Controls: 200 replications each of C-rand (same session, random time and direction) and C-time (same clock time
  and direction, random other session in the same split), with exits and costs identical to the strategy. The
  p-value is the one-sided normal tail of the strategy mean against the replication-mean distribution
  (the empirical rank p-value is also stored in `main_results.json`).
* Multiple testing: Holm over the 9 testable FA/FB hypotheses (main) and over all 18 tests once N1 was added.

## 2. Main families — DEV

{{MAIN_DEV}}

## 3. Main families — VAL

{{MAIN_VAL}}

## 4. Gates

{{GATES}}

**The holdout was not opened.** `src/holdout.py` refuses to evaluate it for any hypothesis that failed G3, and none
passed G1.

## 5. Do Model B's filters add value beyond their own base signal? (signal-level, every base signal simulated independently)

{{FILTERS}}

No filter has a difference whose confidence interval excludes zero in a favourable direction in either split. The
only interval excluding zero is B-F on DEV, and it is **harmful** (−0.19R). B-F's +0.20R on VAL rests on 30 signals
with an interval of [−0.15, +0.55].

## 6. Phase 8 cycle 1 — N1, price-scaled (trader-era) geometry

Motivation: a fixed 25-point stop was ~0.42% of price in 2017 and ~0.17% in 2023 (`results/regime.json`), so DEV/VAL
test a wider relative bracket than the trader uses at NQ ≈ 25,000. N1 rescales stop, target and profile tolerance by
the prior close / 25,000 and keeps everything else unchanged. It was preregistered and committed before it was run.

{{N1_DEV}}

{{N1_VAL}}

{{N1_GATES}}

N1 fails G1 for every hypothesis. With trader-era geometry the costs (1 tick in, 1 tick out, $4.50) become a larger
fraction of R: random-entry controls lose −0.06 to −0.26R per trade, and the signals do not separate from them.

## 7. Regime analysis (DEV+VAL, `results/regime.json`)

* By calendar year, the share of positive years is 14–29% for Model A and 0–14% for Model B (G3 requires ≥60%).
* By prior-20-session volatility tercile, A1 runs from −0.19R (low volatility) to +0.02R (high volatility). That is
  descriptive only; it was not a preregistered hypothesis, and a +0.02R high-volatility subset is not an edge.

## 8. The four outcome levels, kept separate

| Level | Model A | Model B |
|---|---|---|
| Positive backtest expectancy (DEV, base costs) | **No** (best: A3 −0.003R) | **No** (best: B-B −0.10R) |
| Statistically supported expectancy (G2) | No | No |
| Robust out-of-sample expectancy (G3) | No | No |
| Positive prop-firm lifecycle EV | Not established — see PROP_FIRM_LIFECYCLE_RESULTS.md (below the random-entry baseline) | Not evaluated (no edge to carry into funded trading) |

## 9. Power: what these samples could have detected

With ~350–1,100 Model A trades in DEV and an R standard deviation of ~1, the 95% half-width is ≈0.06–0.11R. An edge
of ≈+0.15R or more in A1 would very likely have been visible. Smaller edges (≤0.05R) cannot be excluded, but even at
zero cost the best point estimate is +0.025R, which is too small to survive real costs.
