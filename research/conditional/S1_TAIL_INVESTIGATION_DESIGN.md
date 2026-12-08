# S1 Exceptional Winners: Investigation Design (DESIGN ONLY, not run) (2026-11-12)

**Question.** Are S1's ten exceptional winning trades the visible end of a **repeatable market mechanism**, or
**unpredictable tail events** that any breakout rule collects in a volatile year?

**Why it matters.**
* S1 (EX1 opening-range breakout) netted +516 points over 945 trades in 2017–2021.
* Its ten best trades, the top 1%, supplied +2,622 points. Without them the total is −2,106 (`C1_RESULTS.md` §5).
* S1 has positive value only if those days can be recognised **before entry**.

**Status.** This document proposes the investigation; it computes nothing. When approved, each analysis is frozen
first and run once. It is all **development evidence**, and none of it can be graded above `OBSERVED_CORRELATION`
on 2017–2021.

## 1. The ten trades (from the C1 investigation output; already viewed)

| Session | Net pts | Session | Net pts |
|---|---|---|---|
| 2020-09-03 | +384.0 | 2020-02-25 | +249.8 |
| 2021-02-25 | +310.5 | 2020-03-26 | +240.0 |
| 2020-10-19 | +271.5 | 2020-04-06 | +224.3 |
| 2020-09-23 | +269.3 | 2020-09-25 | +213.8 |
| 2020-07-20 | +255.8 | 2018-12-04 | +203.5 |

* **Clustering.** Nine of the ten are in 2020–21, and four fall in September–October 2020.
* **Exit type.** All are held to the time exit (15:55). S1 has no profit target: the gain is the whole move after the
  breakout.

## 2. The central difficulty and how the design handles it

Starting from winners is exactly the selection the programme forbids. If we describe the winners' features and call
them predictive, we only describe noise that happened to pay. The design therefore **never measures the winners'
own outcomes again**. It asks a different question:

> Among all S1 opportunities that **looked like** a winner before entry, using pre-entry information only, how did
> the trades turn out, including the losers and the days with no trade? And is that different from opportunities
> that looked like an ordinary trade?

### 2a. Opportunity set
* **Every eligible S1 session** in the EX1 sample: 968 sessions, 945 with a trade.
* This includes sessions where S1 lost, and sessions without a signal. A no-signal session is recorded as "no
  opportunity", not as zero profit.

### 2b. Pre-entry description
These features are known at or before 10:00 (all in `environment.py`, availability asserted):
* the opening half hour: eff30, or_drive, or_width, relvol30;
* the open: gap, on_range, open_vs_va, ret_asia, ret_europe;
* the previous close: rv20, rv20_pct, vol_exp, prev_range_rel, ret_prev, ret5, ret20, dd252;
* the calendar: release_0830, fomc_day, opex_week, month_end2.

Features are standardised using trailing-252-session statistics, so the description is causal.

### 2c. Resemblance: nearest neighbours
* For each winner, take the **20 nearest eligible sessions** by Mahalanobis distance in this feature space.
* Exclude:
  * the winner itself;
  * sessions within ±3 of it (overlapping regime, near-duplicate information).
* Neighbour outcomes are measured **without** the winner.
* Sensitivity: k = 10 and 40, and Euclidean distance on ranks. These are reported as a surface, never maximised.

### 2d. Controls
Run the identical procedure for:
* **(i) 1,000 random sets of ten S1 trades.** This gives the null distribution of neighbour outcomes.
* **(ii) The ten largest losers.**
* **(iii) The ten median trades.**

The **statistic of interest** is the neighbour outcome for the winners **minus** the same quantity for random
anchors. If the winners' neighbours fare no better than random trades' neighbours, the pre-entry description
carries no information about tails.

### 2e. Outcome measures (frozen before the run)
* Mean net points per trade.
* Tail rate: the share of trades with net ≥ +150 points.
* **Volatility-scaled versions of both.** Net divided by the ex-ante expected move (entry price × rv20 × √(minutes
  to 15:55)).
* Share of opportunities with any S1 signal.
* Exit-type mix.

The volatility-scaled versions separate two possibilities:
* a mechanism ("this kind of morning produces trend days");
* a level effect ("big days happen when volatility is high, and S1 is long volatility").

### 2f. Descriptive anatomy of the ten days
For each winner, with outcome-side items explicitly labelled as hindsight:
* **Pre-entry:** the feature profile against the full-sample percentiles.
* **Hindsight:** the day's range relative to rv20; the time of the breakout; the path after entry (maximum adverse
  move before the trend); scheduled releases and known index-level news.
* **The losing twins:** the closest neighbour that **lost**, with the same profile, so the reader sees what the
  winners and their look-alike losers have in common and where they differ.

## 3. Competing explanations and how each could be falsified

| Explanation | Prediction if true | What would refute it on held data | Pre-entry information |
|---|---|---|---|
| **Volatility level** (S1 is long convexity; big days come with high rv20) | Neighbour effect disappears after volatility scaling; tail rate rises with rv20_pct | Winners' neighbours out-earn random neighbours after scaling | rv20, rv20_pct, prev_range_rel |
| **Directional opening drive** (eff30 or or_drive marks a trend day) | Neighbours in eff30 / or_drive space have a higher scaled tail rate than random | No difference within the same volatility tercile | eff30, or_drive (10:00) |
| **Overnight information** (European session or gap already moving) | Effect concentrated where ret_europe or \|gap\| is large in the breakout direction | Direction-aligned and opposed neighbours fare the same | ret_europe, gap |
| **Scheduled macro information** | Winners and their neighbours over-represent release days | Release-day share no higher than base (about 11%) | Calendar |
| **Regime (2020–21 de-risking / re-risking flows)** | Neighbours from 2020–21 do well, neighbours from 2017–19 do not | The neighbour effect holds within 2017–19 alone | Year (not usable as a rule) |
| **Unpredictable tail (coincidence)** | Winners' neighbours ≈ random anchors' neighbours, and losing twins are as common as winning ones | A significant winner-minus-random neighbour difference that survives scaling and holds outside 2020–21 | — |

**Mechanisms we cannot test with held data:**
* earnings of large index constituents;
* options gamma positioning;
* index rebalancing flows.

They are listed as unobservable and never inferred.

## 4. Statistics, multiplicity, and why the result can only be descriptive here

**The tests.** Two primary comparisons, both against the random-anchor null:
* winners' neighbours versus random anchors' neighbours, in scaled mean net;
* the same, in scaled tail rate.

The p-value is the rank of the winner statistic among the 1,000 random-anchor statistics. Holm with m = 2.
Everything else is descriptive.

**The limits.** With 10 anchors and 20 neighbours each, about 200 neighbour trades overlap heavily, and only about 9
tail trades exist in the whole sample. Tail-rate comparisons have **very low power**. For example, doubling a 1% tail
rate needs well over 1,000 trades per group. Scaled mean net is the more informative measure.

**What a result here means.**
* **A positive result** on 2017–2021 means only "the pre-entry description of these winners also describes other
  profitable mornings in the same data": `OBSERVED_CORRELATION`, or `PLAUSIBLE_MECHANISM` if the mechanism is
  specified in advance (the table above).
* **A null result** means: on this sample, S1's best days could not be distinguished from ordinary days before 10:00.

## 5. What could be tested independently afterwards

If the investigation produces a candidate, freeze one rule before any new data. Example: a "trend-day score" from
the eff30 / or_drive neighbourhood, with its threshold set on 2017–2021. Test it once, one-sided, on data never used
for EX1.

| Data | Expected S1 trades | Smallest detectable difference in scaled mean, 80% power | Tail-rate test |
|---|---|---|---|
| CME 2010–2016 1-minute (about $9.05) | about 1,270 | about 0.2 σ for a tercile split | Not feasible |
| CME VAL 2022–2023 (about $2.56) | about 400 | about 0.35 σ | Not feasible |

## 6. Ledger, outputs and acceptance criteria

**Ledger.** One row per frozen comparison (role `EXPLORATORY`), plus `DESCRIPTIVE` rows for the anatomy.

**Outputs:**
* `out/s1_tail_*.json`;
* `S1_TAIL_RESULTS.md`;
* any registry entry at `OBSERVED_CORRELATION` at most.

**Acceptance criteria before running:**

| Test | Requirement |
|---|---|
| Feature-availability assertion | Passes |
| Random-anchor null on **synthetic** S1 P&L, with no feature–tail link | p uniform; Holm FWER ≤ 5% over 200 runs |
| Planted link (tails made more likely by high eff30) | Detected at the stated power |
| Planted pure volatility-level effect | Correctly attributed: the effect disappears after scaling |
| Code and specification | Frozen and committed before the run; one run |

**Cost.** $0, with existing data and no new purchases.
