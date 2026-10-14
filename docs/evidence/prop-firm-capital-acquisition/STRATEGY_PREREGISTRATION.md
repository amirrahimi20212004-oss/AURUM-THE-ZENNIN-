# Strategy pre-registration (frozen 2026-10-14, before any of these strategies was run)

**Scope:** account-specific strategy discovery for the prop-firm capital-acquisition programme.

**What has already been seen:**
- The NQ.F 1-minute bars (`docs/evidence/us100-lse-proxy-screen`, E-LSE-2) have been used **only** to test the six rejected US100 session-reversion configurations.
- None of the strategies below had been computed on any data when this file was written.
- The six rejected US100 configurations are **not** reused.

## Data, splits, costs (common to all strategies)

- **Data:** LSE `NQ.F` 1-minute bars, 2016-05-29 → 2026-09-30.
  - The same file is used, sha256 `25596095…7eed`, kept outside the repository.
  - Its timestamps are verified UTC, and its sessions are ET.
  - The eligibility rules are those of E-LSE-2: NYSE holidays, early closes and sessions with more than 5 missing RTH minutes are excluded.
- **Instrument for prop accounts:** CME **MNQ** (point value $2); results are reported in index points and in R. NQ.F is a continuous NQ ticker, so its prices stand in for MNQ, which tracks the same index.
- **Chronological splits:**
  - discovery: first bar → 2021-12-31;
  - validation: 2022-01-01 → 2023-12-31;
  - holdout: 2024-01-01 → 2026-09-30.
  - Nothing is selected on the holdout.
- **No look-ahead.** Every quantity a rule uses is known at the bar close that triggers it. Entries fill at the **next** bar's open.
- **Base costs (MNQ), per round trip, in index points:**
  - entry: 1 tick (0.25) adverse to the next bar's open;
  - stop exit: 2 ticks (0.50) beyond the stop, or the bar open if it gaps through;
  - time or target exit: 1 tick (0.25) adverse for a market exit; a limit target fills at the target and needs a 1-tick trade-through;
  - commission and fees: **0.62 pt** (MNQ about $1.24 round trip).
  - **Stress:** 2× all costs.
- **Bar ambiguity:** if one bar touches both the stop and the target, the stop is taken.

## Strategies (exact, deterministic)

### S1 — ORB30-EOD (opening-range breakout, positive skew; trend capture)

- **Rationale:** opening auction price discovery. Breaks of the first 30 minutes' range tend to persist on trend days. The payoff is positively skewed, with small frequent losses and rare large wins.
- **Range:** opening range = high and low of the 09:30–09:59 bars (30 bars).
- **Entry:** the first bar from 10:00 to 11:59 that **closes** above the OR high (long) or below the OR low (short). Fill at the next bar's open.
- **Stop:** the opposite side of the range. R = |entry fill − stop|.
- **Target:** none.
- **Exit:** time exit at the 15:55 bar open.
- **Limits:** one trade per day. Skip the day if the OR width is under 0.1% of price (too tight for the costs).

### S2 — ORB15-2R (opening-range breakout with a fixed 2R target)

- **Range:** opening range = 09:30–09:44 (15 bars).
- **Entry:** the first bar from 09:45 to 10:59 that closes outside the range. Fill at the next bar's open.
- **Stop:** the range midpoint. R = |entry fill − midpoint|.
- **Target:** entry ± 2R.
- **Exit:** time exit at the 15:55 bar open.
- **Limits:** one trade per day. Skip the day if R is under 0.05% of price.

### S3 — IMOM (intraday momentum, after Gao, Han, Li & Zhou 2018)

- **Rationale:** the first half-hour return, a proxy for overnight information and hedging demand, predicts the direction of the last half-hour.
- **Signal:** sign of (close of the 09:59 bar − open of the 09:30 bar). No trade if the absolute move is under 0.1·V20, where V20 is the mean RTH range of the previous 20 eligible sessions.
- **Entry:** at the open of the 15:30 bar, in the signal's direction.
- **Stop:** entry ∓ 0.15·V20.
- **Target:** none.
- **Exit:** time exit at the 15:55 bar open.
- **Limits:** one trade per day.

### S0 — Random-timing null (benchmark, not a strategy)

- **Rule:** a random entry bar between 10:00 and 11:59, a random direction, a stop at entry ∓ the day's 30-minute opening-range width (S1's typical R), S1's 15:55 time exit and the same costs.
  - *Clarified 2026-10-14, before any run:* "S1's stop logic" (the opposite side of the range) is undefined for a random direction, because a random long can sit below the range low.
- **Runs:** 1,000 runs to give the null distribution.

## Validation criteria (all must hold; otherwise the strategy is NOT VALIDATED)

1. Net mean R is greater than 0 in each of discovery, validation **and** holdout, at base costs.
2. **Bootstrap:** in the holdout, the one-sided stationary block bootstrap of daily net R (block 5, 10,000 resamples) gives P(mean ≤ 0) < 0.05 **after a Holm correction across the 3 strategies**.
3. **Null:** holdout net R exceeds the 95th percentile of the S0 random-timing null computed on the holdout.
4. **Cost stress:** holdout net R is greater than 0 at 2× costs.
5. **Concentration:** no single calendar year contributes more than 50% of the full-sample net R.

**Label for a strategy that fails:** EMPIRICAL-UNVALIDATED. Its measured R distribution may still be fed to the account engine as a realistic real-strategy input, labelled as such, **never** as an edge.

## Out of scope / blocked

- **Gold strategies:** blocked. LSE `GC.F` data was not downloaded, and the LSE key was deleted from this session after the previous screen, for security.
- **Order-flow strategies:** need aggressor-side data, which LSE does not provide (2026-09-11 audit).
- **News and event strategies:** need an event calendar that is not available here.
