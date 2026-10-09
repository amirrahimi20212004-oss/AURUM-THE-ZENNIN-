# P911 Phase 3 — Hypothesis Register

**Machine-readable:** `02-hypothesis-register.json`, produced by
`apps/core/scripts/research/p911/register.py`.

The six candidates were scored before any strategy return was computed
on any data. Scoring uses 0–3 on nine equally weighted criteria:
data, precision, independence, falsifiability, execution realism, cost
burden, flat-by-close, validation potential, and information if it
fails.

| candidate | family (brief §4) | score | selected | if not selected, why |
|---|---|---|---|---|
| **H1_OPEN_DRIFT** | 1/2: opening price discovery → intraday continuation | **26** | **yes** | — |
| **H2_EXT_REVERT** | 3/4: reversion after an extreme, volatility-scaled move | **24** | **yes** | — |
| **H3_PD_REJECT** | 5: failed breakout of the prior session's extreme | **23** | **yes** | — |
| H4_GAP_FADE | 3: overnight gap fade | 19 | no | Same mechanism family as H2. P812 already speaks to gap days. The CFD "gap" is a quote-feed artefact of a 23-hour session |
| H5_EU_US_SPILL | 6: Europe → US session transition | 19 | no | P827 found no cross-market information on 13 sources (category B). A 1-hour hold makes the spread a large share of R |
| H6_ROUND_NUMBERS | 5: support and resistance | 13 | no | P907 ERV 0.001; minute-scale holds; the level is a free parameter |

**The three selected mechanisms are distinct.**
- H1 bets that the opening move continues.
- H2 bets that a large morning move reverses. If H1's mechanism holds,
  H2 should fail, so together they discriminate.
- H3 bets on rejection at a level defined by the prior session, which is
  neither of the above.

None of the three is an ORB variant. H1 has no range-break entry, no
target and no opening-range stop, and its direction bar is never the bar
that scores it.

## Specifications (frozen verbatim in `03-preregistration.md`)

**Common to all three.**
- **Data:** HistData M1, treated as the mid.
- **Bars:** bar 0 is the exchange open (09:30 ET for US500/US100, 09:00
  Berlin for GER40).
- **Exits and position:** forced market exit at the open of the bar 5
  minutes before the close; one trade per session per instrument; flat
  overnight, so no financing.
- **Scale:**
  - D20 is the mean high–low range of the 20 prior valid sessions.
  - M20 is the mean of the same 90-minute displacement over the 20
    prior sessions.
- **R:** the initial monetary risk, |entry fill − stop|.

**H1_OPEN_DRIFT.**
- **Mechanism:** under-reaction to the opening auction's information.
  This is P808's descriptive drift of +5.3 bp, t 2.99.
- **Signal:** d = sign(close of bar 4 − open of bar 0).
- **Entry:** market at the open of bar 5.
- **Stop:** 0.5 × D20 from the fill. No target.
- **Fails if:** the net mean is ≤ 0, or the placebo clock (12:30–12:35)
  or random direction does as well.

**H2_EXT_REVERT.**
- **Mechanism:** liquidity provision after an overshoot.
- **Signal:** x = close of bar 89 − open of bar 0. Fire when
  |x| ≥ 1.5 × M20, with d = −sign(x).
- **Entry:** market at the open of bar 90 (11:00 ET).
- **Target and stop:** a limit at the session's opening price; stop
  0.5 × D20.
- **Fails if:** the net mean is ≤ 0, or random direction (with the
  target mirrored) does as well.

**H3_PD_REJECT.**
- **Arming:** bar 30 (10:00 ET) opens inside the prior session's range.
- **Break:** the first bar in [30, 210) whose high is above PDH (or
  whose low is below PDL).
- **Reject:** the first bar within 30 bars after the break that closes
  back inside.
- **Entry:** short (long) at the next bar's open.
- **Stop:** the session extreme so far + 0.10 × D20. No target.
- **Ambiguity:** if both sides reject in one bar, there is no trade.

## Null, test and minimum effect (all three)

- **H0:** E[net R] ≤ 0.
- **Primary statistic:** pooled US500 + US100 mean net R under the base
  cost scenario, date-clustered one-sided t, with a month-block
  bootstrap CI.
- **Minimum economically meaningful effect:** +0.02 R per trade (P907's
  minimum useful target). This is the economic bar, not the statistical
  one.

**Power.** The per-trade dispersion was measured direction-free: the RMS
|move| from 09:35 to 15:55 is 1.35 R unstopped. With the stop capping
losses, the per-trade SD is about 1.1 R.

| sample | dates | SE (R) | minimum detectable effect, 80% power, one-sided 5% |
|---|---|---|---|
| discovery | ~1,200 | ~0.032 | ~0.08 R |
| discovery + validation | ~2,000 | ~0.025 | ~0.06 R |
| holdout | ~800 | ~0.039 | ~0.10 R |

**What this sample can and cannot show.**
- **A +0.02 R edge cannot be confirmed here.** A null result therefore
  rules out only effects of about ≥ 0.06 R.
- **A P808-sized effect can be detected.** +5.3 bp is about 0.09 R at
  this stop.
