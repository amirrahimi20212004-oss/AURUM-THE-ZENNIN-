# P811 — Edge Map

**Question.** The strategy is unchanged. Where does it perform best, and
most reliably?

**Answer, in one line.** Best is not the same place as most reliable:
the largest edge in the map is a German index at the Frankfurt open that
earned all of it in two years, while the most reliable is a cluster of
high-volatility US equity instruments at the New York open on 15- to
60-minute bars.

Six findings carry the map.

**1. The strongest region is high-volatility US equity at the New York
open, on 15m–60m bars.** Fourteen of 328 measured cells reach
deployment tier A. Five instruments hold them: **SOXL, TQQQ, SMH,
US2000/USD** at the New York open and **DE30/EUR** at the London open.
The single best cell on the composite score is **SOXL 15m New York**:
+0.1326 R over 1,424 trades, positive in all six years, 95% lower bound
still positive at **9.71 basis points** of friction, and a 97%
probability that an unseen year comes back positive.

**2. Cost robustness is not about the edge — it is about the stop.**
Breakeven friction in basis points is expectancy multiplied by stop
width in basis points, and the second term varies by a factor of thirty
across the map. SOXL's 15-minute stop is **211 bps** wide; NAS100's
one-minute stop is **9 bps**. That is why a 3× leveraged ETF with a
mediocre expectancy survives twenty basis points while a cash index with
twice the expectancy dies below one. Of 328 cells, **264 have a 95%
lower bound of exactly zero** — they do not survive any friction at all.

**3. The rule works where the clock matches the instrument's own cash
open.** Sorting every cell by whether its session anchor coincides with
the home cash-equity open of the thing being traded: **home** (121
cells) is median **+0.0633** with 76% positive; **away** (22 cells) is
median **−0.0292** with 0% scoring; **no home open at all** — FX,
crypto, spot metals and energy — is 185 cells at median **−0.0131**.
The London anchor is 03:00 Eastern, which is the Frankfurt open (09:00
CET) and the London open (08:00 GMT), and DE30/EUR and UK100/GBP are
the two instruments whose best cells sit there.

**4. Foreign exchange inverts it.** All 78 FX cells are negative at the
median (majors −0.0868, crosses −0.1143), 22% positive, and exactly one
of 78 scores above zero. This is the cleanest negative region in the
map and it is not a small sample: EUR/JPY is negative in all six years
at three of five timeframes.

**5. On a balanced panel, 30 minutes is the best timeframe — and the
one-minute row is a mirage.** Restricted to the 34 instruments measured
at every one of 5m/15m/30m/60m, the 30-minute row leads on median
expectancy (+0.0541), share positive (74%) and median breakeven
(1.40 bps). The one-minute row has the highest raw median expectancy in
the whole map (+0.0765) but it covers only 23 instruments — the ones
fetched first, which are the classes where the rule works — and its
median breakeven is **0.41 bps**. Its apparent superiority is coverage,
not geometry.

**6. Corrected for having looked at 328 cells, the map holds — but
barely, and not where the score points.** Under a month-block sign-flip
null applied to the whole grid at once, the observed best t-statistic is
**3.94** against a null 95th percentile of **3.43**; family-wise
**p = 0.0044**. But only **five cells clear that threshold, and all five
are DE30/EUR at the London anchor** — the least stable instrument in
tier A. Benjamini–Hochberg at 5% FDR yields **11 discoveries**. SOXL
15m, the top of the composite leaderboard, is *not* one of them
(t = 2.54, per-cell permutation p = 0.005).

Mapping only. The strategy is frozen: no filter, no parameter, no entry
or exit is changed, nothing is optimised, and no recommendation is made.

Published report: [Where The Edge Lives](https://claude.ai/artifact/7i8kuqwbRLj7p7UDZRtcGm)

---
## 1. What is being mapped

The object is **P804's reconstruction of the published opening-range
breakout**, unchanged. On the New York session at five minutes it is
exactly the rule P804 through P810 measured: the opening range is the
first bar of the session; direction is that bar's close against its own
open; entry is the open of the second bar; the stop is the opposite
extreme of the opening bar; the target is ten times the entry-to-stop
distance; anything still open liquidates at the session close; a bar
that touches both stop and target is resolved as a stop.

Nothing in that definition is specific to five minutes or to New York.
Two of its terms are parameters of the clock rather than of the rule:

- **"the first bar"** depends on the bar size. At one minute the
  opening range is 09:30–09:31; at sixty minutes it is 09:30–10:30.
- **"the session"** depends on where the session starts. The New York
  anchor is 09:30 Eastern. An instrument that trades through the night
  has a London open and a Tokyo open too.

So the rule generalises along exactly those two axes and no others. The
direction test, the stop placement, the ten-to-one target, the close
exit and the tie convention are all held fixed. **No filter is added, no
parameter is tuned, no cell is selected, and nothing in the rule is
optimised.** Every cell of the map is the same rule read off a
different clock.

Two consequences follow and are worth stating before any number is
read. First, changing the bar size is not a neutral re-scaling: it
changes the stop width, and therefore the trade's whole geometry.
A one-minute opening range is a fraction of a sixty-minute one, so the
one-minute cell risks less per trade, needs a much smaller move to
reach ten times its risk, and pays proportionally far more friction for
the same round trip. Second, the session windows are all held to the
same length — 390 minutes — so that a Tokyo window and a New York
window differ in when they start and not in how long they last.

## 2. Data and coverage

Every bar comes from the LSE market-data API through
`apps/core/scripts/research/p811/tape.py`, which is the only path to
price in this milestone. Bars are fetched at a **base** timeframe and
every coarser timeframe is built from that base by aggregation, so two
cells that differ in bar size never differ in provenance.

The base is chosen as the coarsest cached timeframe that divides the
target exactly: 5, 15, 30 and 60 minutes are all built from a
five-minute fetch, three minutes from a three-minute fetch, and one
minute from a one-minute fetch. That is why the five-minute pass was
run first — it completes four of the six rows of the map at a fifth of
the request cost of a one-minute pass.

**The aggregation is checked rather than assumed.** QQQ carries both a
native one-minute tape and, through P804, an independently fetched
five-minute one. Aggregating the one-minute bars into five-minute bars
and running the rule on them must reproduce the native tape bar for
bar. The gate is reported in §3 with its result, including the one
place where the vendor disagrees with itself.

**The window is 2021-01-01 to 2026-09-24** for every cell. That is
much shorter than P810's nineteen years, and it is a cost of breadth:
the vendor's rate limit would not serve forty cells per instrument
across thirty-six instruments over nineteen years inside this
milestone. The window is the same for every cell, so a comparison
between two cells is a comparison of rule geometry and not of era —
but every number here is a five-and-three-quarter-year number, and
that is the right frame for reading its confidence interval.

## 3. How a cell is measured, and how cells are ranked

A **cell** is one instrument at one bar size at one session anchor.
Each cell is the frozen rule run over every session the tape covers,
and reports: trade count; expectancy in R; a bootstrap 95% interval
(800 resamples); win rate; payoff ratio; profit factor; the rate at
which the target and the close are reached; median stop width; per-year
means; four subsample splits; the friction at which the edge reaches
zero; the friction at which the 95% lower bound reaches zero; and what
a one-bar-late entry costs.

A cell is **measured** only if its base timeframe has every year of the
window cached and it places at least 300 trades. A cell whose tape is
partial would still clear the trade minimum and would then be compared
against neighbours drawn on a longer window, which is a comparison of
eras. Such cells are reported as uncovered, with the reason, and never
enter a leaderboard.

**The brief forbids ranking by expectancy alone**, and the ranking
obeys it. Each measured cell gets five components, each on [0, 1]:

| component | definition |
|---|---|
| confidence | `2 × (share of bootstrap resamples positive − 0.5)`, floored at 0 |
| stability | `2 × (years positive / years − 0.5)`, floored at 0 |
| replication | `2 × (P(an unseen year is positive) − 0.5)`, floored at 0 |
| cost robustness | `min(1, friction the 95% lower bound survives / 3 bps)` |
| frequency | `min(1, trades per year / 250)` |

The composite is their **geometric mean**, so any component at zero
takes the cell to zero. That is deliberate: a cell that dies at half a
basis point is not rescued by trading every day.

**Replication probability** is measured, not assumed. Each calendar
year of a cell is treated as one replication and the same
random-effects machinery P810 used across instruments is run across
years: DerSimonian–Laird for the pooled mean and between-year τ, then a
Higgins–Thompson–Spiegelhalter prediction interval for a year the cell
has not seen. The number reported is the probability that the *next*
year is positive, which carries the spread between years as well as the
noise inside them.

**Two corrections are applied because the map is a map and not a
single test.**

*Shrinkage.* Reporting the top of a list of several hundred cells is a
selection, and the top of a long list is biased upward whether or not
anything real is there. Every cell is therefore also reported after
empirical-Bayes shrinkage toward the grand mean, weighting by how noisy
the cell is relative to the spread between cells. The shrunken figure
is the honest estimate of what that cell gives next time.

*A null for the maximum.* Shrinkage adjusts each cell; it does not say
whether the best cell of the grid is better than the best cell of a
grid with nothing in it. For that the whole grid is permuted under a
**month-block sign flip**: every trade in a calendar month has its
return negated together, and the same flip is applied to every cell at
once. That removes the edge while preserving the two things that would
otherwise fake significance — the serial structure inside a month, and
the fact that thirty-six instruments and six bar sizes move together.
The maximum over cells is recorded on each of 20,000 draws, and the
observed maximum is read against that distribution. A grid of
correlated cells has a smaller effective number of independent tests
than its cell count; this null finds that number rather than assuming
it.

### Coverage actually achieved

| timeframe | cells enumerated | measured | instruments |
|---|---|---|---|
| 1m | 78 | 27 | 23 |
| 3m | 78 | 41 | 17 |
| 5m | 78 | 65 | 36 |
| 15m | 78 | 65 | 36 |
| 30m | 78 | 65 | 36 |
| 60m | 78 | 65 | 36 |

**468 cells enumerated, 328 measured, 187 positive.** Thirty-six
instruments; fifteen trade regular hours only and get the New York
anchor alone (6 cells each), twenty-one trade round the clock and get
all three anchors (18 cells each).

The 1-minute and 3-minute rows are incomplete because the vendor's rate
limit would not serve them for the whole universe inside this milestone.
**That incompleteness is not random** — those two bases were fetched
for the US equity group and an asset-class spine first, which are the
regions where the rule works. Every statement about timeframe in this
report is therefore made on a *balanced* panel of instruments measured
at all the timeframes being compared, and the unbalanced row is reported
beside it so the difference is visible.

The remaining 140 unmeasured cells fail for two reasons, both recorded
per cell in `map.json`:

- **tape incomplete at this base** — the 1m or 3m fetch did not finish
  for that instrument. 70 cells, spread across 29 instruments.
- **fewer than 300 placed trades** — 70 cells, and these are not
  scattered: **66 of the 70 are the six index CFDs at an anchor that is
  not their home market.** The vendor's tape carries these instruments
  only during their own cash session until 2025, so the foreign-anchor
  window either does not exist at all (DE30/EUR and UK100/GBP place 0
  of 250 Tokyo sessions) or exists only for the extended-coverage
  period (NAS100/USD places 211 trades on 253 available London
  sessions, against 1,427 at New York). The remaining four are
  CORN/USD at Tokyo, which places nothing.

That second group is a coverage fact, not a market fact, and §11.5
returns to it: "round the clock" in this universe is a property of the
vendor's tape, not of the instrument.

### The aggregation gate

| check | result |
|---|---|
| sessions checked | 1,428 |
| entry price exact | 1,428 / 1,428 |
| close price exact | 1,428 / 1,428 |
| opening range exact | 1,426 / 1,428 |
| worst difference | 1.30 |

QQQ's one-minute tape aggregated to five minutes reproduces the
independently fetched five-minute tape **exactly** on entry and close
for every one of 1,428 sessions. On two sessions (2026-06-08 and
2026-06-22) the vendor's own five-minute bar carries a *lower high*
than its own one-minute bars covering the same five minutes. Open, low
and close agree everywhere. This is a disagreement inside the vendor,
not an error in the aggregation; P811 reads the finer tape, which is the
more complete record, and the count is reported rather than smoothed
over.

An earlier version of this gate compared against the vendor's raw JSON
rows, whose first row for a day can precede 09:30, and reported a
failure that was entirely its own. The gate now compares against P804's
regular-hours sessions.

## 4. Asset leaderboard

Best cell per instrument, ordered by the composite score. `repl` is the
probability that a year this cell has not seen comes back positive;
`lb` is the friction in basis points that the 95% lower bound survives;
`delay` is the share of expectancy left after entering one bar late.

| # | symbol | class | best cell | n | expectancy | shrunk | CI95 | repl | yrs+ | breakeven | lb | delay | score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SOXL | leveraged ETF | 15m NY | 1424 | +0.1326 | +0.1017 | [+0.049, +0.233] | 0.97 | 6/6 | 21.68 | 9.71 | 0.15 | **0.978** |
| 2 | TQQQ | leveraged ETF | 60m NY | 1425 | +0.0896 | +0.0775 | [+0.026, +0.160] | 0.97 | 6/6 | 12.51 | 4.58 | 0.29 | **0.976** |
| 3 | US2000/USD | equity index | 30m NY | 1427 | +0.1607 | +0.1218 | [+0.074, +0.261] | 0.96 | 6/6 | 6.39 | 3.61 | 0.09 | **0.974** |
| 4 | SMH | sector ETF | 60m NY | 1429 | +0.0808 | +0.0713 | [+0.021, +0.145] | 0.96 | 6/6 | 6.53 | 2.43 | 0.26 | **0.933** |
| 5 | NQ.F | futures | 60m NY | 1421 | +0.0874 | +0.0753 | [+0.022, +0.158] | 0.97 | 6/6 | 4.09 | 1.41 | 0.30 | 0.836 |
| 6 | DE30/EUR | equity index | 60m London | 1370 | +0.4237 | +0.2526 | [+0.301, +0.567] | 0.80 | 5/6 | 13.29 | 10.07 | 0.85 | 0.819 |
| 7 | NAS100/USD | equity index | 5m NY | 1427 | +0.1671 | +0.1059 | [+0.041, +0.294] | 0.97 | 6/6 | 2.77 | 0.93 | 0.50 | 0.771 |
| 8 | WTICO/USD | energy | 5m London | 1449 | +0.1985 | +0.1028 | [+0.040, +0.361] | 0.95 | 6/6 | 2.27 | 0.77 | 0.44 | 0.739 |
| 9 | QQQ | equity index ETF | 3m NY | 1422 | +0.1604 | +0.1013 | [+0.036, +0.291] | 0.95 | 6/6 | 2.43 | 0.78 | 0.55 | 0.739 |
| 10 | SI.F | futures | 30m NY | 1448 | +0.0996 | +0.0790 | [+0.016, +0.189] | 0.95 | 5/6 | 4.38 | 1.13 | −0.04 | 0.733 |
| 11 | SPX500/USD | equity index | 15m NY | 1426 | +0.1440 | +0.0975 | [+0.029, +0.260] | 0.97 | 6/6 | 2.07 | 0.72 | 0.31 | 0.730 |
| 12 | BTC/USD | crypto | 60m NY | 2032 | +0.0942 | +0.0783 | [+0.020, +0.172] | 0.94 | 5/6 | 3.29 | 1.00 | 0.38 | 0.720 |
| 13 | USD/JPY | FX major | 60m London | 1483 | +0.1550 | +0.1136 | [+0.065, +0.265] | 0.89 | 5/6 | 1.42 | 0.72 | 0.25 | 0.657 |
| 14 | XAG/USD | metal | 3m London | 1475 | +0.2103 | +0.1029 | [+0.049, +0.389] | 0.90 | 5/6 | 1.66 | 0.63 | 0.48 | 0.642 |
| 15 | UK100/GBP | equity index | 15m London | 1352 | +0.2410 | +0.1530 | [+0.120, +0.368] | 0.69 | 4/6 | 4.18 | 2.29 | 0.18 | 0.615 |
| 16 | HYG | credit ETF | 15m NY | 1387 | +0.0895 | +0.0662 | [−0.012, +0.192] | 0.82 | 4/6 | 0.89 | 0.05 | 0.38 | 0.315 |
| 17 | XAU/USD | metal | 3m Tokyo | 1465 | +0.1617 | +0.0842 | [+0.005, +0.328] | 0.84 | 4/6 | 0.26 | 0.04 | 0.20 | 0.315 |
| 18 | DIA | equity index ETF | 1m NY | 1401 | +0.1373 | +0.0749 | [−0.010, +0.300] | 0.68 | 5/6 | 0.84 | 0.04 | −0.10 | 0.301 |
| 19 | ES.F | futures | 15m NY | 1412 | +0.0954 | +0.0664 | [−0.013, +0.214] | 0.91 | 4/6 | 1.51 | 0.01 | 0.27 | 0.231 |
| 20 | NATGAS/USD | energy | 5m Tokyo | 763 | +0.1925 | +0.0724 | [−0.031, +0.407] | 0.60 | 3/6 | 1.87 | 0.06 | 0.10 | 0.000 |
| 21 | GBP/USD | FX major | 3m London | 1473 | +0.1194 | +0.0661 | [−0.035, +0.273] | 0.88 | 5/6 | 0.34 | 0.00 | −0.16 | 0.000 |
| 22 | US30/USD | equity index | 1m NY | 1428 | +0.0962 | +0.0608 | [−0.028, +0.236] | 0.58 | 4/6 | 0.62 | 0.00 | −0.02 | 0.000 |
| 23 | GC.F | futures | 3m NY | 1430 | +0.1005 | +0.0589 | [−0.044, +0.247] | 0.85 | 5/6 | 0.72 | 0.00 | 0.18 | 0.000 |
| 24 | GLD | metal ETF | 30m NY | 1419 | +0.0687 | +0.0545 | [−0.019, +0.160] | 0.67 | 4/6 | 1.45 | 0.00 | 0.20 | 0.000 |
| 25 | XLE | sector ETF | 1m NY | 1396 | +0.0893 | +0.0533 | [−0.044, +0.244] | 0.81 | 5/6 | 1.78 | 0.00 | 0.20 | 0.000 |
| 26 | SPY | equity index ETF | 30m NY | 1428 | +0.0636 | +0.0493 | [−0.022, +0.169] | 0.76 | 5/6 | 1.31 | 0.00 | 0.10 | 0.000 |
| 27 | IWM | equity index ETF | 30m NY | 1424 | +0.0541 | +0.0453 | [−0.024, +0.133] | 0.80 | 4/6 | 2.52 | 0.00 | −0.07 | 0.000 |
| 28 | TLT | bond ETF | 5m NY | 1382 | +0.0641 | +0.0416 | [−0.069, +0.198] | 0.69 | 4/6 | 0.52 | 0.00 | 0.34 | 0.000 |
| 29 | GDX | metal ETF | 1m NY | 1393 | +0.0559 | +0.0393 | [−0.064, +0.174] | 0.60 | 4/6 | 1.57 | 0.00 | 0.56 | 0.000 |
| 30 | CORN/USD | agricultural | 60m NY | 1349 | +0.0435 | +0.0381 | [−0.025, +0.114] | 0.83 | 5/6 | 2.25 | 0.00 | 0.07 | 0.000 |
| 31 | EEM | international ETF | 15m NY | 1386 | +0.0440 | +0.0346 | [−0.055, +0.140] | 0.57 | 3/6 | 0.90 | 0.00 | 0.20 | 0.000 |
| 32 | SLV | metal ETF | 30m NY | 1400 | +0.0337 | +0.0284 | [−0.051, +0.119] | 0.73 | 4/6 | 1.51 | 0.00 | −0.13 | 0.000 |
| 33 | EUR/USD | FX major | 3m London | 1468 | +0.0380 | +0.0242 | [−0.113, +0.196] | 0.58 | 4/6 | 0.10 | 0.00 | −0.70 | 0.000 |
| 34 | EUR/JPY | FX cross | 60m London | 1490 | +0.0059 | +0.0067 | [−0.074, +0.093] | 0.47 | 4/6 | 0.06 | 0.00 | −0.72 | 0.000 |
| 35 | AUD/USD | FX major | 60m NY | 1487 | −0.0179 | −0.0142 | [−0.078, +0.046] | 0.21 | 3/6 | −0.31 | 0.00 | −0.70 | 0.000 |
| 36 | XLF | sector ETF | 1m NY | 1347 | −0.0457 | −0.0225 | [−0.183, +0.086] | 0.37 | 3/6 | −0.57 | 0.00 | −0.12 | 0.000 |

Sixteen of thirty-six instruments have no cell whose 95% lower bound
survives any friction at all; they score zero by construction, and the
column that separates them from the top is **`lb`, not `expectancy`**.
XLE's best cell earns +0.0893 and dies at zero friction; TQQQ's earns
+0.0896 and survives 4.58 bps. The difference is that TQQQ's stop is
five times wider.

### By asset class

| asset class | cells | median exp | share + | share confident | median shrunk | share scoring | best score | median breakeven |
|---|---|---|---|---|---|---|---|---|
| leveraged ETF | 10 | **+0.1326** | 1.000 | 1.000 | +0.0943 | **1.000** | 0.978 | **12.64** |
| equity index (cash CFD) | 33 | **+0.1250** | 0.879 | 0.667 | +0.0848 | 0.606 | 0.974 | 2.07 |
| credit ETF | 5 | +0.0587 | 1.000 | 0.400 | +0.0449 | 0.400 | 0.315 | 0.74 |
| crypto | 12 | +0.0534 | 0.750 | 0.333 | +0.0385 | 0.333 | 0.720 | 0.43 |
| equity index ETF | 22 | +0.0470 | 0.727 | 0.273 | +0.0336 | 0.273 | 0.739 | 0.90 |
| sector ETF | 15 | −0.0315 | 0.400 | 0.267 | −0.0225 | 0.267 | 0.933 | −0.57 |
| metal (spot) | 30 | +0.0347 | 0.767 | 0.167 | +0.0264 | 0.167 | 0.642 | 0.34 |
| futures | 63 | +0.0138 | 0.587 | 0.127 | +0.0117 | 0.127 | 0.836 | 0.06 |
| bond ETF | 5 | +0.0371 | 1.000 | 0.000 | +0.0259 | 0.000 | 0.000 | 0.52 |
| energy | 27 | +0.0136 | 0.630 | 0.074 | +0.0126 | 0.037 | 0.739 | 0.26 |
| metal ETF | 15 | +0.0043 | 0.533 | 0.000 | +0.0062 | 0.000 | 0.000 | 0.10 |
| international ETF | 5 | −0.0078 | 0.400 | 0.000 | −0.0056 | 0.000 | 0.000 | −0.25 |
| agricultural | 8 | −0.0131 | 0.375 | 0.000 | −0.0078 | 0.000 | 0.000 | −0.29 |
| FX major | 63 | **−0.0868** | 0.254 | 0.016 | −0.0538 | 0.016 | 0.657 | −0.30 |
| FX cross | 15 | **−0.1143** | 0.067 | 0.000 | −0.0702 | 0.000 | 0.000 | −0.45 |

The ordering is not subtle. **Leveraged ETFs are positive in every one
of their ten cells, confident in every one, and their median cell
survives 12.6 basis points.** No other class comes close. At the other
end, FX is the only class where the median cell is decisively negative,
and it is 78 cells — a quarter of everything measured.

### By market

| market | cells | median exp | share + | median shrunk | median breakeven |
|---|---|---|---|---|---|
| cash index CFD | 33 | +0.1250 | 0.879 | +0.0848 | 2.07 |
| US equity (ETF) | 77 | +0.0440 | 0.675 | +0.0328 | 0.58 |
| crypto | 12 | +0.0534 | 0.750 | +0.0385 | 0.43 |
| commodity (spot) | 65 | +0.0188 | 0.661 | +0.0167 | 0.26 |
| futures | 63 | +0.0138 | 0.587 | +0.0117 | 0.06 |
| FX | 78 | −0.0868 | 0.218 | −0.0573 | −0.34 |

## 5. Timeframe leaderboard

### Every measured cell, unbalanced

| timeframe | cells | instruments | median exp | mean exp | share + | share confident | median shrunk | share scoring | best score | median breakeven | share ≥ 1 bp |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1m | 27 | 23 | +0.0765 | +0.0833 | 0.815 | 0.333 | +0.0421 | 0.296 | 0.896 | 0.41 | 0.333 |
| 3m | 41 | 17 | +0.0386 | +0.0132 | 0.610 | 0.171 | +0.0251 | 0.171 | 0.891 | 0.10 | 0.220 |
| 5m | 65 | 36 | +0.0164 | +0.0104 | 0.569 | 0.169 | +0.0134 | 0.154 | 0.802 | 0.08 | 0.215 |
| 15m | 65 | 36 | −0.0083 | +0.0055 | 0.462 | 0.200 | −0.0026 | 0.185 | **0.978** | −0.09 | 0.231 |
| 30m | 65 | 36 | +0.0091 | +0.0048 | 0.569 | 0.169 | +0.0093 | 0.169 | 0.974 | 0.20 | **0.354** |
| 60m | 65 | 36 | +0.0069 | +0.0058 | 0.554 | 0.200 | +0.0076 | 0.200 | 0.976 | 0.19 | 0.277 |

**This table cannot be read as a timeframe comparison.** The 1m row
covers 23 instruments and the 3m row 17, against 36 for the rest, and
the missing instruments are not missing at random — the two expensive
bases were fetched for US equity and an asset-class spine first, which
is where the rule works. The 1m row's +0.0765 median is a statement
about which instruments it covers, not about one-minute bars.

### Balanced panels

Restricted, at each step, to the instruments measured at *every*
timeframe in the comparison, New York anchor only.

**All six timeframes — 5 instruments** (ES.F, QQQ, SPY, US2000/USD, USD/JPY):

| timeframe | median exp | mean exp | share + | median breakeven | median delay retention | median win rate | median payoff |
|---|---|---|---|---|---|---|---|
| 1m | +0.0109 | +0.0326 | 0.80 | 0.06 | 0.49 | 12.4% | 7.13 |
| 3m | +0.0437 | +0.0643 | 0.80 | 0.41 | 0.38 | 17.2% | 5.08 |
| 5m | +0.0689 | +0.0517 | 0.60 | 0.98 | 0.37 | 19.8% | 4.32 |
| **15m** | **+0.0954** | +0.0722 | **1.00** | 1.51 | 0.27 | 27.5% | 2.99 |
| **30m** | +0.0773 | **+0.0866** | **1.00** | **1.78** | 0.10 | 34.9% | 2.12 |
| 60m | +0.0481 | +0.0355 | 0.80 | 1.35 | 0.18 | 42.9% | 1.44 |

**Five timeframes — 15 instruments**:

| timeframe | median exp | share + | median breakeven | median delay retention |
|---|---|---|---|---|
| 3m | +0.0594 | 0.67 | 0.72 | 0.38 |
| 5m | +0.0179 | 0.60 | 0.26 | 0.37 |
| 15m | +0.0239 | 0.60 | 0.51 | 0.13 |
| **30m** | **+0.0636** | **0.80** | **1.31** | 0.09 |
| 60m | +0.0125 | 0.67 | 0.34 | −0.07 |

**Four timeframes — 34 instruments** (the widest balanced panel):

| timeframe | median exp | mean exp | share + | median breakeven | median delay retention | median win rate | median payoff |
|---|---|---|---|---|---|---|---|
| 5m | +0.0277 | +0.0227 | 0.65 | 0.35 | 0.30 | 21.1% | 4.09 |
| 15m | +0.0289 | +0.0335 | 0.59 | 0.58 | 0.15 | 30.0% | 2.48 |
| **30m** | **+0.0541** | **+0.0386** | **0.74** | **1.40** | 0.10 | 36.7% | 1.90 |
| 60m | +0.0188 | +0.0195 | 0.65 | 0.51 | −0.05 | 43.2% | 1.35 |

**Thirty minutes wins every balanced panel it appears in**, on median
expectancy, on share positive and on breakeven friction. The
one-minute row's apparent lead in the unbalanced table disappears the
moment the instrument set is held fixed: on the five instruments
measured at all six timeframes, one minute is the *worst* row by median
expectancy and by a factor of twenty on breakeven friction.

Three mechanical regularities run monotonically across the timeframe
axis and are worth stating because they are the rule's geometry rather
than its edge:

- **Win rate rises** with bar size — 12.4% at one minute to 42.9% at
  sixty — because a wider opening range means a more distant stop.
- **Payoff ratio falls** — 7.13 to 1.44 — for the same reason: at a
  fixed ten-to-one target, a wider stop means the target is reached
  less often and the close exit does more of the work.
- **Expectancy is roughly flat**, and the two effects nearly cancel.
  What does *not* cancel is friction: the stop widens with bar size, so
  the same basis point of cost buys a smaller fraction of the risk unit.

## 6. Asset × timeframe matrix

Expectancy in R per trade, New York anchor. `—` is an unmeasured cell.

| symbol | class | 1m | 3m | 5m | 15m | 30m | 60m |
|---|---|---|---|---|---|---|---|
| SOXL | leveraged ETF | +0.2138 | — | +0.1529 | +0.1326 | +0.0851 | +0.0846 |
| TQQQ | leveraged ETF | +0.1861 | — | +0.1067 | +0.1337 | +0.0919 | +0.0896 |
| SMH | sector ETF | +0.1537 | — | +0.0764 | +0.1374 | +0.0892 | +0.0808 |
| XLE | sector ETF | +0.0893 | — | −0.0112 | −0.0386 | −0.0397 | −0.0328 |
| XLF | sector ETF | −0.0457 | — | −0.0740 | −0.0745 | −0.0350 | −0.0315 |
| NAS100/USD | equity index | +0.3176 | — | +0.1671 | +0.1154 | +0.1043 | +0.0629 |
| SPX500/USD | equity index | +0.1637 | — | +0.0747 | +0.1440 | +0.0529 | +0.0551 |
| US2000/USD | equity index | +0.1738 | +0.2341 | +0.2029 | +0.1116 | +0.1607 | +0.0685 |
| US30/USD | equity index | +0.0962 | — | +0.0049 | −0.0030 | −0.0324 | −0.0259 |
| QQQ | equity index ETF | +0.1542 | +0.1604 | +0.0689 | +0.1082 | +0.0773 | +0.0714 |
| SPY | equity index ETF | +0.0109 | +0.0090 | −0.0146 | +0.0448 | +0.0636 | +0.0125 |
| IWM | equity index ETF | +0.0765 | — | +0.0470 | −0.0119 | +0.0541 | +0.0150 |
| DIA | equity index ETF | +0.1373 | — | −0.0281 | −0.0267 | −0.0649 | −0.0464 |
| EEM | international ETF | +0.0019 | — | −0.0264 | +0.0440 | −0.0194 | −0.0078 |
| ES.F | futures | +0.0092 | +0.0437 | +0.0882 | +0.0954 | +0.0833 | +0.0481 |
| NQ.F | futures | — | +0.2028 | +0.1356 | +0.1439 | +0.0933 | +0.0874 |
| GC.F | futures | — | +0.1005 | +0.0274 | −0.0057 | +0.0671 | +0.0067 |
| SI.F | futures | — | +0.0594 | +0.0753 | +0.0239 | +0.0996 | −0.0121 |
| XAU/USD | metal | — | +0.1010 | +0.0174 | +0.0347 | +0.0629 | +0.0188 |
| XAG/USD | metal | — | +0.0800 | +0.0708 | +0.0694 | +0.0810 | +0.0061 |
| GLD | metal ETF | +0.0985 | — | +0.0601 | −0.0167 | +0.0687 | +0.0344 |
| SLV | metal ETF | −0.0703 | — | +0.0043 | +0.0047 | +0.0337 | −0.0201 |
| GDX | metal ETF | +0.0559 | — | −0.0487 | −0.0107 | −0.0045 | −0.0142 |
| TLT | bond ETF | +0.0371 | — | +0.0641 | +0.0440 | +0.0316 | +0.0201 |
| HYG | credit ETF | +0.0587 | — | +0.0327 | +0.0895 | +0.0633 | +0.0510 |
| BTC/USD | crypto | — | — | +0.1323 | +0.1735 | +0.0648 | +0.0942 |
| WTICO/USD | energy | — | +0.0632 | +0.0179 | −0.0286 | +0.0055 | +0.0284 |
| NATGAS/USD | energy | — | — | −0.0194 | +0.0289 | +0.0422 | +0.0138 |
| CORN/USD | agricultural | — | — | +0.0277 | −0.0131 | +0.0421 | +0.0435 |
| USD/JPY | FX major | −0.1849 | −0.1259 | −0.0868 | +0.0008 | +0.0481 | −0.0231 |
| EUR/USD | FX major | — | −0.1972 | −0.1799 | −0.0824 | +0.0059 | −0.0519 |
| GBP/USD | FX major | — | −0.0621 | −0.1226 | −0.0980 | −0.0382 | +0.0258 |
| AUD/USD | FX major | — | −0.1372 | −0.1005 | −0.0595 | −0.0704 | −0.0179 |
| EUR/JPY | FX cross | — | −0.2208 | −0.1717 | −0.0737 | −0.0544 | −0.0726 |
| DE30/EUR | equity index | — | — | — | — | — | — |
| UK100/GBP | equity index | — | — | — | — | — | — |

DE30/EUR and UK100/GBP are blank at the New York anchor because the
vendor's tape for 2021–2024 carries only their home cash sessions; they
place around 205 trades of 1,450 possible sessions and fall below the
trade minimum. Their row is the London matrix:

| symbol | 1m | 3m | 5m | 15m | 30m | 60m |
|---|---|---|---|---|---|---|
| **DE30/EUR** | **+0.5734** | **+0.4828** | **+0.4535** | **+0.6395** | **+0.4288** | **+0.4237** |
| UK100/GBP | +0.0307 | +0.1250 | +0.1302 | +0.2410 | +0.0091 | −0.0249 |
| USD/JPY | +0.0760 | +0.0126 | −0.0099 | +0.0722 | +0.0815 | +0.1550 |
| XAG/USD | — | +0.2103 | +0.0812 | +0.1008 | +0.1263 | +0.1136 |
| SI.F | — | +0.1282 | +0.0774 | +0.0424 | +0.0645 | +0.1126 |
| WTICO/USD | — | +0.0994 | +0.1985 | +0.0215 | +0.0422 | +0.0136 |
| BTC/USD | — | — | +0.2075 | +0.0534 | +0.0330 | +0.0069 |
| NQ.F | — | +0.0386 | +0.0018 | +0.0172 | +0.0223 | +0.0525 |
| GBP/USD | — | +0.1194 | +0.0310 | −0.0453 | +0.0369 | +0.0231 |
| EUR/USD | — | +0.0380 | −0.0285 | −0.0927 | −0.0198 | −0.0190 |
| GC.F | — | +0.0138 | −0.0127 | −0.0650 | −0.0702 | −0.0254 |
| XAU/USD | — | −0.0462 | +0.0312 | −0.0537 | −0.0406 | +0.0161 |
| CORN/USD | — | — | −0.0408 | −0.0985 | −0.0400 | −0.0634 |
| EUR/JPY | — | −0.1381 | −0.1143 | −0.0456 | −0.0466 | +0.0059 |
| ES.F | −0.0605 | −0.1001 | −0.0818 | −0.0648 | +0.0045 | −0.0026 |
| NATGAS/USD | — | — | +0.0118 | −0.0981 | −0.1070 | −0.1643 |
| AUD/USD | — | −0.1845 | −0.1551 | −0.2032 | −0.2010 | −0.1193 |

**DE30/EUR at the Frankfurt open is positive at all six bar sizes, by
between +0.42 and +0.64 R.** No other instrument-anchor pair in the map
is positive at every timeframe by anything like that margin. §11 takes
that result apart.

## 7. Stability matrix

Two readings of stability. The first is the count of the six calendar
years in which the cell's mean was positive. The second — the column
that actually enters the ranking — is the **replication probability**:
a DerSimonian–Laird random-effects model across the cell's own years,
followed by a Higgins–Thompson–Spiegelhalter prediction interval for a
year the cell has not seen.

Years positive out of six, New York anchor:

| symbol | 1m | 3m | 5m | 15m | 30m | 60m |
|---|---|---|---|---|---|---|
| NQ.F | — | **6** | **6** | 5 | 5 | **6** |
| QQQ | 5 | **6** | 4 | **6** | 5 | 5 |
| NAS100/USD | **6** | — | **6** | 5 | 5 | 5 |
| TQQQ | 4 | — | 5 | **6** | 5 | **6** |
| SOXL | 5 | — | 4 | **6** | 4 | 5 |
| US2000/USD | 3 | **6** | 5 | 3 | **6** | 5 |
| SMH | 4 | — | 4 | 5 | 4 | **6** |
| SPX500/USD | 5 | — | 4 | **6** | 3 | 5 |
| BTC/USD | — | — | 5 | **6** | 3 | 5 |
| HYG | 5 | — | 4 | 4 | 3 | 5 |
| SPY | 2 | 4 | 4 | 4 | 5 | 4 |
| ES.F | 3 | 4 | 4 | 4 | 4 | 5 |
| TLT | 3 | — | 4 | 4 | 5 | 4 |
| IWM | 4 | — | 4 | 3 | 4 | 3 |
| XAG/USD | — | 5 | 3 | 4 | 4 | 4 |
| XAU/USD | — | **6** | 3 | 4 | 3 | 3 |
| SI.F | — | 5 | 4 | 3 | 5 | 3 |
| CORN/USD | — | — | 3 | 4 | 5 | 5 |
| GC.F | — | 5 | 3 | 3 | 3 | 4 |
| GLD | 4 | — | 3 | 2 | 4 | 4 |
| WTICO/USD | — | 4 | 4 | 3 | 2 | 4 |
| GDX | 4 | — | 1 | 3 | 3 | 4 |
| US30/USD | 4 | — | 4 | 2 | 1 | 1 |
| SLV | 2 | — | 1 | 3 | 4 | 3 |
| DIA | 5 | — | 2 | 2 | 1 | 2 |
| XLE | 5 | — | 3 | 2 | 2 | 2 |
| EEM | 2 | — | 3 | 3 | 2 | 4 |
| NATGAS/USD | — | — | 3 | 3 | 2 | 3 |
| XLF | 3 | — | **0** | 2 | 3 | 2 |
| USD/JPY | 1 | 1 | 2 | 4 | 5 | 3 |
| AUD/USD | — | 2 | 1 | 3 | 2 | 3 |
| EUR/USD | — | 2 | 1 | 1 | 2 | 2 |
| GBP/USD | — | 2 | 1 | 1 | 2 | 3 |
| EUR/JPY | — | **0** | **0** | 1 | 2 | **0** |

EUR/JPY at three minutes, five minutes and sixty minutes was negative
in **every one of the six years**, as was XLF at five minutes. These
are the map's stable negatives, and they are as informative as the
stable positives.

### Prediction intervals for the top cells

| cell | pooled year mean | between-year τ | I² | CI95 for the mean | **PI95 for an unseen year** | P(next year > 0) |
|---|---|---|---|---|---|---|
| SOXL 15m NY | +0.1310 | 0.0000 | 0.0% | [+0.005, +0.257] | [−0.005, +0.267] | 0.972 |
| SMH 15m NY | +0.1355 | 0.0000 | 0.0% | [+0.011, +0.260] | **[+0.001, +0.270]** | 0.975 |
| US2000/USD 3m NY | +0.2098 | 0.0000 | 0.0% | [+0.028, +0.392] | **[+0.013, +0.406]** | 0.979 |
| TQQQ 60m NY | +0.0828 | 0.0000 | 0.0% | [−0.002, +0.167] | [−0.008, +0.174] | 0.967 |
| US2000/USD 30m NY | +0.1332 | 0.0324 | 8.2% | [+0.015, +0.251] | [−0.023, +0.289] | 0.962 |
| SOXL 1m NY | +0.1976 | 0.0000 | 0.0% | [−0.004, +0.399] | [−0.020, +0.415] | 0.967 |
| TQQQ 15m NY | +0.1135 | 0.0000 | 0.0% | [−0.018, +0.245] | [−0.028, +0.256] | 0.955 |
| SMH 60m NY | +0.0751 | 0.0000 | 0.0% | [−0.006, +0.156] | [−0.012, +0.162] | 0.962 |
| **DE30/EUR 60m London** | +0.3517 | **0.3367** | **89.4%** | [−0.037, +0.740] | **[−0.673, +1.376]** | 0.803 |

This table is the heart of the distinction between *strongest* and
*most reliable*. The US equity cells have **between-year τ of exactly
zero and I² of 0%** — every scrap of year-to-year variation in their
measured expectancy is sampling noise, and their prediction intervals
are barely wider than their confidence intervals. Three cells in the map have a prediction
interval for a year they have never seen that **excludes zero**:
**SMH 15m NY, US2000/USD 3m NY and NQ.F 3m NY**.

DE30/EUR is the opposite. Its pooled mean is nearly three times SOXL's,
and **89.4% of the variation between its years is real dispersion, not
noise**. Its prediction interval for next year runs from −0.67 to
+1.38 R.

## 8. Cost robustness matrix

Every cell carries a friction ladder. Net R at a cost of *c* basis
points is gross minus *c* times a burden that does not depend on *c*,
so the whole ladder comes from one bootstrap.

The column that matters is **the friction the 95% lower bound
survives**, New York anchor:

| symbol | class | 1m | 3m | 5m | 15m | 30m | 60m |
|---|---|---|---|---|---|---|---|
| **SOXL** | leveraged ETF | **5.31** | — | **5.10** | **9.71** | **4.84** | **8.16** |
| **TQQQ** | leveraged ETF | 1.46 | — | 0.65 | **3.43** | 1.35 | **4.58** |
| **US2000/USD** | equity index | 0.33 | 1.87 | 1.74 | 1.04 | **3.61** | 0.97 |
| **SMH** | sector ETF | 0.57 | — | 0.00 | **3.04** | 1.59 | **2.43** |
| NQ.F | futures | — | 1.31 | 0.63 | 1.55 | 0.66 | 1.41 |
| NAS100/USD | equity index | 0.88 | — | 0.93 | 0.68 | 0.90 | 0.53 |
| BTC/USD | crypto | — | — | 0.05 | 0.55 | 0.00 | 1.00 |
| QQQ | equity index ETF | 0.19 | 0.78 | 0.00 | 0.42 | 0.08 | 0.94 |
| SI.F | futures | — | 0.00 | 0.00 | 0.00 | 1.13 | 0.00 |
| SPX500/USD | equity index | 0.19 | — | 0.00 | 0.72 | 0.00 | 0.00 |
| XAG/USD | metal | — | 0.00 | 0.00 | 0.00 | 0.48 | 0.00 |
| HYG | credit ETF | 0.00 | — | 0.00 | 0.05 | 0.00 | 0.00 |
| DIA | equity index ETF | 0.04 | — | 0.00 | 0.00 | 0.00 | 0.00 |
| ES.F | futures | 0.00 | 0.00 | 0.00 | 0.01 | 0.00 | 0.00 |
| *all other 22 instruments* | | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

and at the London anchor:

| symbol | 1m | 3m | 5m | 15m | 30m | 60m |
|---|---|---|---|---|---|---|
| **DE30/EUR** | **3.73** | **4.20** | **4.11** | **9.21** | **7.17** | **10.07** |
| UK100/GBP | 0.00 | 0.16 | 0.31 | **2.29** | 0.00 | 0.00 |
| SI.F | — | 0.00 | 0.00 | 0.00 | 0.00 | 0.83 |
| WTICO/USD | — | 0.00 | 0.77 | 0.00 | 0.00 | 0.00 |
| USD/JPY | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.72 |
| XAG/USD | — | 0.63 | 0.00 | 0.00 | 0.37 | 0.40 |
| BTC/USD | — | — | 0.18 | 0.00 | 0.00 | 0.00 |
| *all other 10 instruments* | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

**264 of 328 measured cells have a lower bound of exactly zero.** They
do not survive the first basis point.

### Why: the ladder is set by the stop, not by the edge

Breakeven friction in basis points is expectancy multiplied by the stop
width in basis points. Both terms are measured per cell, and the second
varies more:

| cell | expectancy | median stop | breakeven | lower bound | net at 3 bps |
|---|---|---|---|---|---|
| SOXL 60m NY | +0.0846 | **321 bps** | 21.23 | 8.16 | +0.0726 |
| SOXL 15m NY | +0.1326 | **211 bps** | 21.68 | 9.71 | +0.1142 |
| TQQQ 60m NY | +0.0896 | 181 bps | 12.51 | 4.58 | +0.0681 |
| TQQQ 15m NY | +0.1337 | 104 bps | 10.07 | 3.43 | +0.0939 |
| SMH 60m NY | +0.0808 | 106 bps | 6.53 | 2.43 | +0.0437 |
| US2000/USD 30m NY | +0.1607 | 56 bps | 6.39 | 3.61 | +0.0853 |
| DE30/EUR 60m London | +0.4237 | 41 bps | 13.29 | 10.07 | +0.3281 |
| NQ.F 60m NY | +0.0874 | 61 bps | 4.09 | 1.41 | +0.0233 |
| QQQ 3m NY | +0.1604 | 20 bps | 2.43 | 0.78 | −0.0378 |
| NAS100/USD 1m NY | **+0.3176** | **9 bps** | 1.63 | 0.88 | **−0.2685** |

NAS100 at one minute has the second-highest expectancy in the entire
map and **loses money at three basis points**, because its stop is nine
basis points wide and three of those is a third of the risk unit.
SOXL at sixty minutes has a quarter of that expectancy and keeps 86% of
it at the same friction.

This has a consequence the leaderboard cannot show. **The ranking's
cost-robustness component rewards wide stops, and the instruments with
the widest stops are 3× leveraged ETFs, whose actual bid-ask spread in
basis points is also wider than a 1× ETF's.** The map applies one
uniform friction in basis points of notional to every instrument. It
does not have quote data, so it cannot say what each instrument's real
spread is. The ordering within the leveraged-ETF group is therefore
sound; the comparison *between* SOXL and QQQ at a common 3 bps assumes
a spread parity this report has not measured. That is a limitation, and
it is the largest one in §8.

## 9. The session map

Three anchors, each 390 minutes long, differing only in when they start:
New York 09:30 Eastern, London 03:00 Eastern, Tokyo 19:00 Eastern.
Only the twenty-one round-the-clock instruments get all three.

| anchor | cells | median exp | share + | share confident | median shrunk | share scoring | best score | median breakeven |
|---|---|---|---|---|---|---|---|---|
| **new york** | 172 | **+0.0421** | **0.680** | **0.267** | +0.0306 | **0.256** | 0.978 | **0.62** |
| london | 86 | +0.0138 | 0.593 | 0.186 | +0.0126 | 0.186 | 0.819 | 0.14 |
| tokyo | 70 | **−0.0766** | 0.271 | 0.029 | −0.0355 | **0.014** | 0.315 | −0.24 |

**One of seventy Tokyo cells scores above zero.** The rule is not merely
weaker there; it is absent.

### The anchor that matters is the instrument's own cash open

03:00 Eastern is the Frankfurt open (09:00 CET) and the London open
(08:00 GMT). 09:30 Eastern is the New York open. Classifying every cell
by whether its anchor coincides with the home cash-equity open of the
thing being traded:

| | cells | median exp | mean exp | share + | share scoring | median breakeven |
|---|---|---|---|---|---|---|
| **anchor is the home cash open** | 121 | **+0.0633** | +0.0818 | **0.760** | **0.397** | **+0.98 bps** |
| anchor is a foreign cash open | 22 | −0.0292 | −0.0347 | 0.409 | **0.000** | −0.14 bps |
| instrument has no cash open | 185 | −0.0131 | −0.0249 | 0.465 | 0.070 | −0.09 bps |

"No cash open" is FX, spot metals, energy, agriculture and crypto —
instruments that do not have a daily auction at which accumulated
overnight information is released into a single price. **Not one of
those 185 cells is in tier A**, and only thirteen score above zero at
all.

Per instrument, median expectancy by anchor:

| symbol | home open | new york | london | tokyo |
|---|---|---|---|---|
| NQ.F | New York | **+0.1356** | +0.0223 | +0.0040 |
| ES.F | New York | **+0.0833** | −0.0605 | −0.0777 |
| BTC/USD | none | +0.1323 | +0.0534 | −0.0083 |
| XAG/USD | none | +0.0708 | **+0.1136** | −0.0999 |
| SI.F | none | +0.0594 | +0.0774 | −0.1909 |
| USD/JPY | none | −0.0231 | **+0.0760** | −0.0265 |
| WTICO/USD | none | +0.0179 | +0.0422 | −0.0052 |
| GC.F | none | +0.0274 | −0.0254 | +0.0164 |
| XAU/USD | none | +0.0347 | −0.0406 | +0.0336 |
| NATGAS/USD | none | +0.0289 | −0.0981 | +0.0855 |
| CORN/USD | none | +0.0421 | −0.0408 | — |
| GBP/USD | none | −0.0621 | +0.0310 | −0.1247 |
| EUR/USD | none | −0.0824 | −0.0198 | −0.2402 |
| EUR/JPY | none | −0.0737 | −0.0466 | −0.1391 |
| AUD/USD | none | −0.0704 | −0.1845 | −0.1709 |

The two futures contracts on US indices are the clean test, because
they trade all three sessions and have an unambiguous home open. **Both
are strongly positive at New York and near zero or negative at the
other two.** The instruments with no home open show no consistent
pattern across anchors — which is what "no home open" should look like.

This is an observation about where the map's positive cells sit, not a
demonstration of mechanism. A mechanism claim would need the overnight
information release measured directly, and P811 did not measure it.

## 10. Deployment-quality assessment

Tiers are assigned from three measured quantities, thresholds fixed
before the cells were seen: the composite score, the friction the 95%
lower bound survives, and the replication probability.

| tier | rule | cells | instruments | median exp | median lower bound |
|---|---|---|---|---|---|
| **A** | score ≥ 0.50, lb ≥ 2.0 bps, P(replicate) ≥ 0.75 | 14 | 5 | +0.1607 | 5.10 bps |
| **B** | score ≥ 0.30, lb ≥ 1.0 bps, P(replicate) ≥ 0.60 | 13 | 9 | +0.1439 | 1.55 bps |
| **C** | score ≥ 0.15, lb ≥ 0.5 bps | 18 | 12 | +0.1440 | 0.72 bps |
| **D** | positive expectancy, no friction survived | 142 | 30 | +0.0481 | 0.00 |
| **E** | negative expectancy | 141 | 26 | −0.0649 | 0.00 |

**Tier A in full** — the answer to "where is the edge strongest":

| cell | n | expectancy | shrunk | lower bound | P(replicate) | yrs + | score |
|---|---|---|---|---|---|---|---|
| SOXL 15m NY | 1424 | +0.1326 | +0.1017 | 9.71 | 0.97 | 6/6 | 0.978 |
| TQQQ 60m NY | 1425 | +0.0896 | +0.0775 | 4.58 | 0.97 | 6/6 | 0.976 |
| US2000/USD 30m NY | 1427 | +0.1607 | +0.1218 | 3.61 | 0.96 | 6/6 | 0.974 |
| TQQQ 15m NY | 1421 | +0.1337 | +0.0943 | 3.43 | 0.95 | 6/6 | 0.969 |
| SMH 60m NY | 1429 | +0.0808 | +0.0713 | 2.43 | 0.96 | 6/6 | 0.933 |
| SMH 15m NY | 1427 | +0.1374 | +0.1047 | 3.04 | 0.98 | 5/6 | 0.903 |
| SOXL 1m NY | 1402 | +0.2138 | +0.1119 | 5.31 | 0.97 | 5/6 | 0.896 |
| SOXL 60m NY | 1426 | +0.0846 | +0.0744 | 8.16 | 0.92 | 5/6 | 0.881 |
| DE30/EUR 60m London | 1370 | +0.4237 | +0.2526 | 10.07 | 0.80 | 5/6 | 0.819 |
| DE30/EUR 30m London | 1334 | +0.4288 | +0.2205 | 7.17 | 0.79 | 5/6 | 0.805 |
| DE30/EUR 5m London | 1375 | +0.4535 | +0.2306 | 4.11 | 0.77 | 5/6 | 0.802 |
| SOXL 5m NY | 1423 | +0.1529 | +0.0966 | 5.10 | 0.82 | 4/6 | 0.723 |
| DE30/EUR 15m London | 1373 | +0.6395 | +0.2883 | 9.21 | 0.79 | 4/6 | 0.708 |
| DE30/EUR 1m London | 1373 | +0.5734 | +0.2419 | 3.73 | 0.76 | 4/6 | 0.694 |

Tier A is **five instruments**: SOXL, TQQQ, SMH and US2000/USD at the
New York open, and DE30/EUR at the Frankfurt open. Nine of the fourteen
cells are 15-minute or 60-minute bars.

**Tier B** adds NQ.F (3m, 15m, 60m NY), US2000/USD (3m, 5m), SI.F (30m
NY), BTC/USD (60m NY), UK100/GBP (15m London) and the remaining SOXL,
TQQQ and SMH cells.

### Execution delay

Every cell also reports what one bar of entry delay costs, paired
session by session against the same cell's on-time trade, with the
sessions the delay renders unplaceable counted separately rather than
averaged in.

| balanced panel, NY anchor | 5m | 15m | 30m | 60m |
|---|---|---|---|---|
| median share of expectancy retained | 0.30 | 0.15 | 0.10 | −0.05 |

Among tier-A cells, retention runs from 0.09 (US2000/USD 30m) to 0.85
(DE30/EUR 60m). **A one-bar delay destroys most of the edge almost
everywhere**, and at the median of the widest balanced panel a
sixty-minute cell entered one bar late is *negative*.

One caution on reading that row: a bar of delay is a different amount
of wall-clock time in each column. One bar late at one minute is sixty
seconds; at sixty minutes it is an hour. As a fraction of the holding
period the columns are comparable; as an operational requirement they
are not, and the sixty-minute column is the least demanding of the
four in seconds even though it is the worst in retained R.

## 11. Adversarial review: what the map does not say

### 11.1 The best cell in the map is the least stable thing in tier A

DE30/EUR at the Frankfurt open is the largest number anywhere in P811,
positive at all six bar sizes, and the only instrument whose cells clear
the family-wise threshold. It is also the one tier-A entry that should
not be read as an edge. Its year means:

| cell | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| DE30 1m London | +0.171 | −0.197 | −0.089 | **+1.239** | **+1.654** | +0.769 |
| DE30 5m London | +0.022 | +0.138 | −0.079 | **+1.377** | **+1.090** | +0.154 |
| DE30 15m London | −0.002 | +0.092 | −0.098 | **+2.318** | **+1.198** | +0.321 |
| DE30 60m London | +0.078 | +0.011 | −0.099 | **+0.877** | **+1.345** | +0.351 |

And its split-half: **first half +0.003, second half +1.276** at fifteen
minutes. Three years of nothing, then two enormous ones, then a partial
year at a quarter of the peak. Between-year I² is **89.4%** — almost all
of the variation between DE30's years is real dispersion rather than
noise — and the prediction interval for a year it has not seen is
**[−0.673, +1.376]**.

So the family-wise test and the stability analysis point in opposite
directions, and the reason is that they ask different questions. The
permutation asks whether this much *total* return could arise from a
grid with no edge in it; two extraordinary years answer yes to that
comfortably. Replication asks whether next year looks like the average
year; two extraordinary years out of six answer that badly. **On the
evidence here, DE30/EUR at the Frankfurt open is the map's largest
measured effect and its least trustworthy one.**

I checked whether the 2024 switch-on is a feed artifact, because
UK100/GBP — the other European CFD, from the same vendor, at the same
anchor — also has its best year in 2024 (+1.257 at fifteen minutes
against a full-sample +0.241). Session coverage for both is a median of
78 of 78 five-minute bars in every year, and the anchor bar starts at
offset zero in every year, so the window is not moving. What did change
is the opening range itself: DE30's median first-bar range runs 0.238%,
0.296%, 0.187%, 0.190%, **0.382%**, 0.260% across 2021–2026, with the
90th percentile reaching **1.03%** in 2025 against 0.44% in 2021. The
vendor also extended its coverage of these instruments beyond the cash
session in 2025–2026 (DE30 goes from ~26,000 five-minute bars a year to
45,000), though that extension is outside the 03:00–09:30 Eastern
window the rule uses. **I could not establish that the 2024–25 jump is
an artifact, and I could not establish that it is not.** It is reported
as an unresolved question, not as an edge.

### 11.2 The multiplicity correction, and its limits

The grid test is a month-block sign flip: every trade in a calendar
month has its return negated together, the same flip applied to all 328
cells at once, 20,000 draws. The statistic is each cell's mean divided
by the **exact** standard deviation of its own permuted mean,
`sqrt(Σ S_m²) / N`, where `S_m` is the month's subtotal.

That exactness matters. An earlier version of this test studentized by
the bootstrap standard error over trades, which mixes a trade-level
scale against a seventy-block null and inflated every permuted t; its
null 95th percentile came out at 4.109, **stricter than Bonferroni over
328 *independent* cells** (3.611), which is impossible for a test whose
whole purpose is to exploit correlation. With the exact scale the null
95th percentile is **3.428**, which sits sensibly below the independent
figure and implies an **effective ~169 independent cells** among the
328 measured.

| | value |
|---|---|
| cells tested | 328 |
| calendar months | 70 |
| permutation draws | 20,000 |
| observed best expectancy | +0.6395 |
| null best expectancy, median / 95th pct | +0.2124 / +0.3234 |
| observed best t | 3.937 |
| null best t, median / 95th pct | 2.699 / 3.428 |
| family-wise p (expectancy) | 5×10⁻⁵ |
| family-wise p (t) | 0.0044 |
| cells clearing the family-wise threshold | 5 (all DE30/EUR London) |
| cells with per-cell permutation p < 0.05 | 61 (16.4 expected) |
| Benjamini–Hochberg discoveries at 5% FDR | 11 |

**61 cells beat p = 0.05 against 16.4 expected by chance** — a
three-and-a-half-fold excess, concentrated in equity index (20),
leveraged ETF (10) and futures (9), and in the New York anchor (46 of
61). That excess is the map's strongest collective evidence, and it is
stronger than any individual cell's.

The eleven FDR discoveries are the six DE30 cells plus **US2000/USD
30m NY, NAS100/USD 1m NY, USD/JPY 60m London, NQ.F 3m NY and SMH 15m
NY**. SOXL, the top of the composite leaderboard, is not among them.
The composite score and the permutation test disagree because the score
weights cost robustness and replication heavily while the permutation
weights only effect size against noise, and SOXL's edge is modest in R
and enormous only relative to friction.

### 11.3 Tier A is not fourteen bets. It is about two.

Monthly-mean correlations among the fourteen tier-A cells:

| | mean pairwise correlation |
|---|---|
| among the 9 US equity cells | **0.227** |
| among the 5 DE30/EUR cells | **0.708** |
| US equity vs DE30/EUR | 0.021 |

The five DE30 cells are one position measured six ways — SOXL 60m and
SMH 60m correlate at **0.84**, SOXL 15m and SMH 15m at **0.70**. Tier A
is *"US high-beta equity at the New York open"* and *"DE30 at the
Frankfurt open"*, and those two are uncorrelated with each other
(r = 0.02). Any reading of "fourteen strong cells" as fourteen pieces
of evidence is wrong by roughly a factor of seven.

### 11.4 The map agrees with P810 where they overlap

Fifteen instruments appear in both. P810 measured them at 5m New York
over 2008–2026; P811 measures the same cells over 2021–2026.

| symbol | P810 (19y) | P811 (5.75y) | P811 CI95 | P810 inside? |
|---|---|---|---|---|
| SOXL | +0.2160 | +0.1529 | [+0.025, +0.280] | yes |
| SMH | +0.1529 | +0.0764 | [−0.030, +0.192] | yes |
| TQQQ | +0.1330 | +0.1067 | [−0.008, +0.225] | yes |
| QQQ | +0.1107 | +0.0689 | [−0.054, +0.193] | yes |
| IWM | +0.0958 | +0.0470 | [−0.076, +0.166] | yes |
| HYG | +0.0928 | +0.0327 | [−0.082, +0.146] | yes |
| EEM | +0.0899 | −0.0264 | [−0.141, +0.088] | **no** |
| TLT | +0.0893 | +0.0641 | [−0.069, +0.198] | yes |
| GLD | +0.0779 | +0.0601 | [−0.073, +0.202] | yes |
| GDX | +0.0389 | −0.0487 | [−0.134, +0.041] | yes |
| XLE | +0.0270 | −0.0112 | [−0.100, +0.078] | yes |
| DIA | +0.0222 | −0.0281 | [−0.148, +0.102] | yes |
| SPY | +0.0063 | −0.0146 | [−0.137, +0.119] | yes |
| SLV | +0.0029 | +0.0043 | [−0.114, +0.137] | yes |
| XLF | −0.0180 | −0.0740 | [−0.181, +0.031] | yes |

**14 of 15** — one miss is what a 95% interval should produce on fifteen
draws. The rank order is also preserved: the instruments P810 found
strongest are the ones P811 finds strongest. This is the closest thing
in P811 to an out-of-sample check, and it passes. It is not fully
independent — the 2021–2026 window is a subset of P810's — but the
2008–2020 portion that P811 cannot see supplies **65.5%** of P810's
61,024 trades.

### 11.5 Five further limitations, stated plainly

**The window is 5.75 years, not 19.** Every interval here is a
2021–2026 interval, and that period contains one inflation shock, one
rate cycle and two large equity drawdowns. P810 showed the edge is
stable across nineteen years on QQQ; P811 cannot show that, and its
breadth was bought with exactly that depth.

**The 1m and 3m rows are incomplete and non-randomly so.** Every
timeframe claim in §5 is made on a balanced panel for this reason, but
the asset leaderboard still lets an instrument's "best cell" come from a
row that some other instrument does not have. Six instruments have
their best cell at 3m — a row covering only 17 of 36.

**One uniform friction is applied to every instrument.** The map has no
quote data. The cost-robustness column rewards wide stops, and the
widest stops belong to 3× leveraged ETFs, whose real spreads are also
wider. §8 states this; it remains the largest single caveat on the
leaderboard's ordering.

**"Round the clock" is a property of the vendor's tape, not the
market.** The index CFDs carry only their home cash session for
2021–2024 and extend later. That is why DE30/EUR and UK100/GBP have no
New York cells and why SPX500/USD has no London ones. Those exclusions
came from the trade minimum, which did its job, but the universe flag
was optimistic.

**The session finding is an observation, not a mechanism.** "The anchor
that works is the instrument's own cash open" describes where the
positive cells sit. It is consistent with the P808/P809 account — that
the opening range captures an overnight information release resolving
into a directional move — but P811 did not measure that release, and
the home/away split rests on 22 "away" cells.

## 12. The final question

> **If the strategy remains unchanged, where does it perform best and
> most reliably?**

Those are two questions, and in this map they have different answers.

**Strongest: DE30/EUR at the Frankfurt open, 03:00 Eastern.** Between
+0.42 and +0.64 R at every one of the six bar sizes, a lower bound that
survives 10 basis points of friction, and the only five cells in 328
that clear a family-wise correction. It is also the map's least stable
region — three flat years, two enormous ones, I² of 89.4%, and a
prediction interval for next year that runs from −0.67 to +1.38. It is
the biggest thing on the map and the thing I would trust least.

**Most reliable: high-volatility US equity at the New York open, on
15- to 60-minute bars.** Concretely, and in order of the composite
score:

| | expectancy | survives | P(next year positive) |
|---|---|---|---|
| **SOXL 15m** | +0.1326 | 9.71 bps | 0.97 |
| **TQQQ 60m** | +0.0896 | 4.58 bps | 0.97 |
| **US2000/USD 30m** | +0.1607 | 3.61 bps | 0.96 |
| **SMH 15m** | +0.1374 | 3.04 bps | 0.98 |
| **SMH 60m** | +0.0808 | 2.43 bps | 0.96 |

These share three properties nothing else in the map has together:
positive in all or all-but-one of six years, between-year τ of **exactly
zero** so that their prediction intervals are barely wider than their
confidence intervals, and stops wide enough that several basis points of
friction take a tenth of the edge rather than all of it. Three cells in the whole map have a
prediction interval for an unseen year that **excludes zero**: SMH 15m,
US2000/USD 3m and NQ.F 3m, all at the New York anchor.

**And the negative answer, which is the more certain one.** The rule
does not work on foreign exchange: 78 cells, median −0.0868, one of 78
scoring above zero, EUR/JPY negative in all six years at three of five
timeframes. It does not work at the Tokyo anchor: 70 cells, one scoring.
It does not work on any instrument lacking a cash-equity open of its
own: 185 cells, none in tier A. And for 264 of 328 cells the question
does not arise, because their 95% lower bound does not survive the first
basis point of friction.

**Where the map leaves things.** The composite ranking and the
multiplicity test disagree, and the disagreement is informative rather
than a defect: the score favours cells whose edge is small but robust to
friction and stable across years; the permutation favours cells whose
edge is large relative to noise. Nothing in this map is both. The
closest thing to both is **SMH 15m New York**, which is the only cell
that appears in tier A, in the FDR discoveries, and in the short list of
prediction intervals excluding zero.

Mapping only. Nothing here is a recommendation, and nothing in the
strategy was changed to produce it.

---

## Artefacts

| file | contents |
|---|---|
| `docs/evidence/p811/map.json` | every cell, both leaderboards, all matrices, the shrinkage model and the grid-maximum test |
| `docs/evidence/p811/monthly.json` | per-cell monthly subtotals, the input to the permutation |
| `apps/core/scripts/research/p811/tape.py` | the 36-instrument multi-base fetch |
| `apps/core/scripts/research/p811/orb.py` | the rule at any bar size and any anchor |
| `apps/core/scripts/research/p811/grid.py` | one cell's measurement |
| `apps/core/scripts/research/p811/rank.py` | the five components, the score, the shrinkage |
| `apps/core/scripts/research/p811/maxstat.py` | the month-block sign-flip null for the grid maximum |
| `apps/core/scripts/research/p811/run.py` | the driver and the aggregation gate |

Seeds are fixed: 20260929 for the cell bootstraps (offset by timeframe),
811 2026 for the permutation. Re-running `run.py` on the same cache
reproduces `map.json` exactly.
