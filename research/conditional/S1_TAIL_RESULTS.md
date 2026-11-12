# S1 Exceptional-Winner Investigation: Results (2026-11-12)

**What was run**
* **Run:** once, at `9888669`.
* **Design:** `S1_TAIL_INVESTIGATION_DESIGN.md`, plus three amendments, all committed before any new outcome:
  * **Amendment 1:** defines the terms and the additions the authorisation requires.
  * **Amendment 2:** records the primary test's measured power (0.43 for a single-feature plant). A null primary
    result is weak evidence.
  * **Amendment 3:** a stratified random-anchor null (year × vol_state). The original unstratified null was slightly
    anti-conservative under clustered anchors (8.1% against a nominal 5%), and it is kept as a sensitivity.
* **Acceptance tests:** 5 passed (`out/logs/s1_tail_tests.log`).
* **Data:** CME NQ DEV 2017–2021. $0. No VAL or holdout.

**Provenance**

| Item | File |
|---|---|
| Results | `out/s1_tail_results.json` |
| Per-morning panel | `out/s1_tail_panel.csv` |
| Hashes | `out/logs/s1_tail_sha256.txt` |
| Run log | `out/logs/s1_tail_run.log` |
| Ledger | 88 new rows |
| Registry entries | `CM-S1-LARGE-MOVE-CAPTURE`, `CM-MKT-MOVE-MAGNITUDE`, `CM-MKT-OPENDRIVE-DIRECTION` |

**Evidence status.** Everything here is exploratory or descriptive development evidence. Nothing is validated.

---

## Answer to the ultimate question
**S1's exceptional profits are not produced by a recognisable "winner morning".**
* Mornings that looked like the winners before 10:00 did no better than random S1 mornings.
* Four of the ten winners were ordinary-sized moves inflated by extreme volatility.

S1 makes money in a structural way: it is a **convex bet on large intraday moves**.
* On the 6% of mornings with a move of at least 2 expected moves, it is right about 70% of the time and captures
  about 62% of the move.
* It pays for that with small losses on every other morning.

**A recognisable environment does exist, but it predicts something different.** It predicts the **size** of the
day's move (volatility clustering), not its direction:
* A volatile prior session, a wide or busy opening half hour, and a large gap all predict a larger 10:00 → 15:55 move
  than rv20 implies.
* That is information about future market behaviour, independent of S1.
* It is a volatility forecast, **not** a directional edge.

**One directional pattern appeared, and it is suggestive only.**
* The first half hour's direction is weakly continued to 15:55: rank correlation +0.10, Holm 0.013.
* A simple opening-drive baseline (B1) made +5.0 points per morning, positive in every year.
* Its naive t is 1.8. It was a baseline, not a tested hypothesis, and it belongs to a family that has failed before
  on these data.

---

## 1. The ten exceptional winners

All ten are S1 time exits.

| Session | Net pts | Direction | Scaled 10:00→15:55 move (hindsight) | Pre-entry: rv20 percentile | dd252 | vol_exp percentile | or_width percentile | Losing twin (net) |
|---|---|---|---|---|---|---|---|---|
| 2020-09-03 | +384 | short | −4.03 | 0.66 | 0.0% | 0.90 | 0.73 | 2020-08-25 (−30) |
| 2021-02-25 | +311 | short | −2.94 | 0.70 | −3.7% | 0.85 | 0.81 | 2021-04-30 (−36) |
| 2020-10-19 | +272 | short | −2.08 | 0.83 | −3.7% | 0.29 | 0.32 | 2019-10-29 (−17) |
| 2020-09-23 | +269 | short | −1.75 | 0.94 | −9.1% | 0.41 | 0.30 | 2021-03-29 (−73) |
| 2020-07-20 | +256 | long | +2.38 | 0.77 | −1.8% | 0.37 | 0.52 | 2020-06-03 (−28) |
| 2020-02-25 | +250 | short | −4.51 | 0.51 | −6.6% | 0.97 | 0.92 | 2019-09-04 (−18) |
| 2020-03-26 | +240 | long | +1.21 | **0.99** | −20.0% | 0.73 | 0.27 | 2020-04-01 (−38) |
| 2020-04-06 | +224 | long | +1.03 | **0.99** | −19.5% | 0.09 | 0.26 | 2018-11-21 (−38) |
| 2020-09-25 | +214 | long | +1.41 | **0.96** | −11.4% | 0.78 | 0.18 | 2020-10-06 (−32) |
| 2018-12-04 | +204 | short | −2.58 | 0.87 | −9.3% | 0.33 | 0.16 | 2019-02-06 (−19) |

**Hindsight observations:**
* **Breakouts come early.** Entries were 31–53 minutes after 09:30, except 2018-12-04 at 109.
* **The drawdown before the trend was small to moderate:** maximum adverse excursion 4.5 to 36 points.
* **Six of ten were short**, and large down-moves dominate the tails: 40 down against 17 up among ≥ 2σ mornings.
* **None was an 08:30 release day.**

**Two kinds of winner:**
* **Genuine trend days:** six with |scaled move| ≥ 2.
* **Volatility-level days:** four with a scaled move of 1.0–1.75 but rv20 at the 96th–99th percentile. A modest move
  in volatility units was a huge move in points.

---

## 2. Matched-neighbour analysis (primary; design §2c–2d)

**Setup.** 20 nearest mornings in a 21-feature pre-10:00 space, Mahalanobis distance, excluding ±3 sessions. Scaled
outcomes. The null is stratified random anchors: 1,000 sets matched on year × vol_state.

| Anchors | Neighbours' scaled mean net | Random 95% band | p | Neighbours' scaled tail rate | Random band | p |
|---|---|---|---|---|---|---|
| **Ten exceptional winners** | **+0.022** | −0.099 to +0.080 | **0.24** | **0.5%** | 0.0–3.5% | **0.97** |
| Ten largest losers (control) | +0.040 | −0.108 to +0.073 | 0.11 | 1.1% | 0–3.1% | 0.51 |
| Ten median trades (control) | −0.090 | −0.109 to +0.084 | 0.94 | 0.0% | 0–2.6% | 1.00 |

* **Holm (m = 2):** 0.49 and 0.97. **Not distinguishable from random.**
* **The tail rate is *lower* than random.** Winners' look-alikes were not tail days.
* **The largest losers' neighbours did at least as well** as the winners' neighbours. The pre-entry description does
  not separate good from bad S1 days.
* **Sensitivities all agree:** k = 10 (p 0.19 / 1.00), k = 40 (0.53 / 0.84), Euclidean on ranks (0.62 / 0.76), the
  unstratified original null (0.19 / 0.93), raw points (0.32 / 0.85), and anchors restricted to 2020–21 (0.20 /
  0.96).
* **Regime.** The neighbours come from every year (2018: 37, 2019: 49, 2020: 77, 2021: 37). Their outcomes are
  equally null in 2017–19 and 2020–21.

**Interpretation, with Amendment 2 in mind.** The test has low power for a single-feature mechanism. This null is
**weak** evidence on its own. The analyses below are consistent with it.

---

## 3. Full-opportunity environment comparison (four groups; descriptive)

**Groups** (eligible mornings, 968):

| Group | Mornings |
|---|---|
| Exceptional winners | 10 |
| Ordinary winners | 306 |
| Losers | 629 |
| No-trade | 23 |

S1 trades almost every morning.

**Feature means** (exceptional winners against all mornings; permutation within year; Holm across 21 features):

| Feature | Exceptional | Ordinary winners | Losers | No-trade | Standardised difference | Holm |
|---|---|---|---|---|---|---|
| **dd252** (drawdown) | **−8.5%** | −3.4% | −3.6% | −2.3% | −1.15 | **0.031** |
| rv20 | 0.0008 | 0.0004 | 0.0004 | 0.0004 | +1.54 | 0.56 |
| rv20_pct | 0.73 | 0.45 | 0.51 | 0.43 | +0.82 | 0.97 |
| ret20 | −1.9% | +2.0% | +1.9% | +3.9% | −0.79 | 1.0 |
| opex_week | 0.00 | 0.17 | 0.21 | 0.26 | −0.49 | 1.0 |
| eff30, or_drive, gap, relvol30, release_0830, … | No difference | | | | | 1.0 |

* **The only feature surviving correction:** exceptional winners happened deeper in drawdowns, in stressed and
  volatile markets. That is n = 10, nearly collinear with high rv20, and mostly 2020.
* **Ordinary winners and losers are indistinguishable** on every feature. The opening drive's direction is not
  special for S1 winners (or_drive: +0.12 against +0.004). That matches C1's earlier finding.
* **Logged as** `EXPL-S1TAIL-DRAWDOWN` (`OBSERVED_CORRELATION`).

---

## 4. Tail-move predictability, independent of S1

**Outcome:** the 10:00 → 15:55 move, scaled by the ex-ante expected move. Rank correlations; p from the
circular-shift null; Holm within each question.

**Scaling check.** The slope of log |move| on log expected move is 0.98, so rv20 is calibrated. After scaling, the
rv20 percentile predicts nothing (ρ −0.04).

**(a) Magnitude: does the feature predict a bigger move?**

| Feature | ρ | Holm (m = 10) |
|---|---|---|
| **vol_exp** (prior-session RV / rv20) | **+0.31** | **0.032** |
| **or_width** (opening-range width) | **+0.26** | **0.032** |
| **relvol30** (opening volume) | **+0.19** | **0.032** |
| **\|gap\|** | **+0.15** | **0.032** |
| \|ret_europe\| | +0.08 | 0.078 |
| eff30, \|or_drive\|, release_0830, opex_week, rv20_pct | about 0 | ≥ 0.50 |

**(b) Direction: does the signed feature predict the move's sign?**

| Feature | ρ | Holm (m = 4) |
|---|---|---|
| **or_drive** | **+0.10** | **0.013** |
| gap | +0.06 | 0.15 |
| ret_prev | −0.06 | 0.23 |
| ret_europe | +0.04 | 0.28 |

**Interpretation.**
* **The size of a large move is partly predictable before 10:00.** The predictors are volatility clustering beyond
  the 20-session average, plus the activity of the opening half hour. This agrees with the long-memory volatility
  result (AP-H23).
* **The direction is barely predictable.** One weak signal: the opening half hour continues.

---

## 5. Can S1 capture large moves, and is it worth it? Decomposition and baselines

**Large-move mornings** (|scaled move| ≥ 2):

| Measure | Value |
|---|---|
| Mornings | 57 (5.9%), spread over all years: 2017 10, 2018 17, 2019 11, 2020 11, 2021 8 |
| S1 traded | 56 of them |
| S1 direction matched the move | **70%** |
| Median capture | **62% of the move** |
| S1 net on large-move mornings | **+2,849 pts** (+50.9 per trade) |
| S1 net on all other mornings | **−2,332 pts** (−2.6 per trade) |

The same holds at 1.5σ (+5,000 against −4,484) and at 2.5σ (+1,594 against −1,077).

**Baselines** (same mornings, 10:00 → 15:55, EX1 costs):

| Policy | Net per morning | Total | On large-move mornings | Other mornings |
|---|---|---|---|---|
| B0 no trade | 0 | 0 | 0 | 0 |
| **S1** | +0.53 | +516 | **+50.0** | −2.56 |
| **B1 opening drive** | **+5.03** | **+4,870** | +10.3 | **+4.70** |
| B4 long only (drift) | +2.79 | +2,696 | **−77.9** | +7.83 |
| B2 random direction (95% band) | −5.8 to +4.5 | — | −48 to +51 | — |
| B3 oracle direction (not tradeable) | +58.8 | +56,922 | +179 | +51 |

**Reading the table.**
* **Large-move capture.** S1 is far better than any simple policy at capturing large moves: +50 against B1 +10 and
  long-only −78. This is because its breakout entry waits for the move to declare its direction.
* **Ordinary mornings.** S1 loses on them because the stop at the opening-range midpoint is hit 589 times.
* **B1 earns on ordinary days.** It holds every morning in the first half hour's direction:
  * 50.5% long, so it is **not** drift;
  * positive in each year: 2017 +0.95, 2018 +10.6, 2019 +1.9, 2020 +5.4, 2021 +5.1;
  * just above the random-direction band;
  * naive t = 1.8, so it is not significant.
* **Predicting a large move did not create a directional edge.** Knowing the move would be large (§4a) does not tell
  S1 which way to go. S1's direction accuracy comes from waiting for the breakout, and its cost is the stopped-out
  false breakouts.

---

## 6. Competing mechanisms and evidence strength

| Mechanism | Evidence on 2017–2021 | Strength |
|---|---|---|
| **S1 = convex large-move capture** (structural, all years) | Decomposition (§5); exceptional winners mostly on large-move mornings | `OBSERVED_CORRELATION` (descriptive, hindsight-classified) |
| **Volatility clustering predicts move size** (vol_exp, or_width, relvol30, gap) | ρ 0.15–0.31, Holm 0.032; consistent with AP-H23 | **`PLAUSIBLE_MECHANISM`**. The strongest finding; a volatility forecast, not a trade |
| **Opening-drive direction continues to the close** | ρ +0.10, Holm 0.013; B1 +5.0 per morning, t 1.8; same family as failed EX1 S2 and AP-H02a | `PLAUSIBLE_MECHANISM`, weak, at risk of selection |
| **Winners recognisable before entry** (the design's question) | Neighbours ≈ random (p 0.24 / 0.97); four-group: only drawdown, n = 10 | **Not supported**. Low power (Amendment 2), but every check agrees |
| **Volatility level** (big point gains because volatility is high) | 4 of 10 winners are ordinary scaled moves at the 96th–99th volatility percentile | Supported **descriptively**. It explains the size, not the predictability |
| **Regime (2020–21)** | Large-move mornings are spread evenly across years. The 2020 winners are large in points because volatility was high | The concentration is a volatility-level effect, not a regime-specific mechanism |
| **Scheduled releases** | 0 of 10 winners on 08:30 release days; release_0830 does not predict move size | Not supported |
| **Statistical coincidence** | Neighbour null; exceptional winners not separable from losers | Cannot be excluded for "winner recognisability" |

**Contradictory evidence and uncertainty:**
* The exceptional-winner group has n = 10, and the primary test's power is about 0.43 for a strong single-feature
  link.
* Large-move mornings: 57 in total.
* The shift-null p-values are bounded below by about 0.003, so the Holm values of 0.032 sit at that floor.
* B1's result is post-observation and not significant.

---

## 7. Proposed independent validation experiments (not requested; for review)

**Test design.** Each is one frozen test on data never used for EX1, with Holm across the batch, t ≥ 3.0 and a
deflated Sharpe ratio for any trading claim. **Power** uses DEV effect sizes, so it is optimistic.

| Experiment | What it tests | CME 2010–2016 1-minute (~$9.05; about 1,300 mornings) | CME VAL 2022–2023 (~$2.56; about 420) |
|---|---|---|---|
| **V1. Move-size forecast:** vol_exp, or_width, relvol30, \|gap\| → scaled \|10:00→15:55 move\| | A market-behaviour mechanism, independent of S1 | Detects ρ ≥ 0.085; DEV ρ 0.15–0.31, so **well powered** | Detects ρ ≥ 0.15; **adequately powered** |
| **V2. Opening-drive direction:** B1 mean net > 0, long and short sides reported | Directional continuation | MDE 5.9 pts; power 0.68 at +5.0, **0.27 at a shrunk +2.5** | MDE 10.5 pts; power 0.32 |
| **V3. S1 convexity:** S1 net on ≥ 2σ mornings minus net on others, and the share of large-move mornings | Whether S1's structure persists | Descriptive check; no new rule | — |

**Recommendation.**
* **V1 is the only experiment with good power and a clear mechanism.** It would be a volatility-forecasting result.
  It could inform risk sizing or the choice between breakout and reversion strategies on a given day, which would
  need its own test. It is not a trading edge in itself.
* **V2 is underpowered** at realistic (shrunk) effects. It should run only if the 2010–2016 data is bought for other
  reasons.
* **No S1 filter is proposed.** S1 should not be optimised: its value depends on the frequency of trend days, not on
  a recognisable morning.
