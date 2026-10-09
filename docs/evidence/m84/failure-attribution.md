# M84 PHASE 2 — FAILURE ATTRIBUTION

Every failed finding from M76–M83, with **exactly one** root cause. Where a
second cause is arguable the alternative is named, but one is chosen.

Categories: **Measurement** (the instrument was wrong), **Data limitation**
(the needed information does not exist in the corpus), **Execution friction**
(real but unaffordable), **Statistical weakness** (too few observations),
**Structural absence** (the relationship does not exist).

## Trade-level hypotheses (M76 discovery n=130, M77 validation n=160, 193 losses)

| # | Failed finding | Root cause | Why this one |
|---|---|---|---|
| 1 | **H-M76-1 impulse exhaustion** — INCONCLUSIVE in both samples (ρ=−0.012 p=0.90; ρ=+0.016 p=0.84) | **Measurement** | M76 measured impulse in raw price units. Under the pre-registered ATR normalisation the effect vanished *on the data that generated it*. The +0.204R vs −0.559R gradient was large impulses coinciding with high-ATR periods — a volatility effect wearing a structure costume. |
| 2 | **H-M76-2 regime age** — PASS (+0.467R) then FAIL, reversed (−0.536R) | **Statistical weakness** | A clean reversal between two samples of ~130 and ~160 trades, with the transition group below 25 in one. Nothing about the measurement was wrong; there were not enough trades for the estimate to hold still. |
| 3 | **H-M76-4 volatility direction** — FAIL in both (ρ=+0.031 p=0.73; ρ=−0.014, non-monotone) | **Structural absence** | Pre-registered, tested twice, failed both times in the same direction, non-monotone. This is what a relationship that does not exist looks like. |
| 4 | **H-M76-5 short asymmetry** — INCONCLUSIVE (+0.251R) then FAIL, reversed (−0.283R) | **Measurement** | M77 established H5 is perfectly collinear with regime by construction: R-01 trades only with regime, so "short asymmetry" was never an independent feature. It could not have been tested as specified. |
| 5 | **H-M76-7 hour-of-day** — UNTESTABLE in both (n=12/13, then 19/25) | **Statistical weakness** | Never reached a testable sample. Of all the failures this is the only one that a larger trade population alone would resolve. |
| 6 | **Trend Pullback expectancy −0.335R** | **Structural absence** | Execution is the tempting answer and it is wrong. Stop overshoot raises break-even from 33.3% to 40.5%, but the observed win rate is 29.2% — **below the 33.3% it would need even with flawless execution.** Fixing execution narrows the gap from 11.3pp to 4.1pp and still loses. The signal has no edge; friction makes a loser worse, it did not create one. |

## State-level findings (EDC-01, EDC-02, M80–M83)

| # | Failed finding | Root cause | Why this one |
|---|---|---|---|
| 7 | **Short-horizon mean reversion, IC −0.032** | **Measurement** | 68–77% was shared-price arithmetic. M80 predicted all 10 feature IC signs from source formulas with no market data. A discovery about subtraction. |
| 8 | **"Session effects exceed feature effects"** | **Measurement** | Sample-size illusion: raw \|IC\| compared across partitions of different n. `session=none` showed 3.8× the unconditional IC but only 2.70× its own size-matched ceiling against 3.27×. |
| 9 | **`regime=uncertain × close_price`, IC −0.096** — the largest conditional IC ever found | **Measurement** | 100% of its states fall in 2021, 76% in a single month. It is the `ema_close_1h` burn-in window, i.e. the classifier's cold start. |
| 10 | **`close_price` as a predictor** | **Measurement** | Simpson's paradox — sign-consistent within years, pooled IC −0.0011. A non-stationary clock. |
| 11 | **EDC-02 conditioning: 0 of ~1,020 cells beat the 4.5× bar** (0 of 130 after M81) | **Structural absence** | Pre-registered bar, size-matched empirically calibrated ceiling, survived every attack. Conditioning on market state genuinely does not strengthen predictive structure in this corpus. |
| 12 | **`distance_from_prev_low` → negative forward return (M83, Grade F)** | **Data limitation** | The effect replicates beautifully on two OTC instruments and reverses on the exchange-traded one; its per-session magnitude tracks the lag-1 return autocorrelation; it is non-monotone. What was measured is the quote process, and **the corpus has no quotes, so this was undiagnosable from within it.** *Alternative considered:* Structural absence — the market edge genuinely is not there. Rejected as the primary cause because the finding did not fail for want of an effect; it failed because the effect belonged to the instrument's quoting, which no OHLC series can separate. |
| 13 | **`distance_from_prev_high`, `candle_return`** | **Data limitation** | Same relationship, shown in M83 Phase 4 to be indistinguishable from #12 on both OTC instruments. Fails as one finding, for one reason. |
| 14 | **M82's promotion of `_low` over `_high`** | **Measurement** | Selected on a NAS100 sign flip, on the one instrument whose own sign inverts under ATR normalisation of identical rows. The discriminating evidence could not discriminate. |
| 15 | **`session=new_york` excess drift (+0.081 ATR)** | **Execution friction** | The only entry that earns this category. It never failed statistically: positive on all three instruments, no sign reversal anywhere, four consecutive years, and immune to the shared-price artifact because `session_id` touches no price. It fails at 2.06× measured friction, and for no other reason. |

## Distribution

| Root cause | Count | Findings |
|---|---|---|
| **Measurement** | 7 | 1, 4, 7, 8, 9, 10, 14 |
| **Structural absence** | 3 | 3, 6, 11 |
| **Data limitation** | 2 | 12, 13 |
| **Statistical weakness** | 2 | 2, 5 |
| **Execution friction** | 1 | 15 |
| | **15** | |

## What the distribution says

**Seven of fifteen failures were caused by the instrument, not the market.**
Aurum's dominant failure mode across M76–M83 was measuring the wrong thing
correctly: shared prices, un-normalised impulses, cross-n comparisons, a
classifier's burn-in window, a collinear feature, a non-stationary level.

Only **one** failure is attributable to execution friction, and only **two** to
missing data. The popular explanations for why a research programme fails —
"costs ate the edge", "we needed better data" — account for three of fifteen
between them.

The single largest improvement available to this programme was never a data
purchase. It was M81: changing one label anchor, which cost no new data and
destroyed 78% of the platform's headline finding in 114 seconds of sampling.
