# P911 — Preregistration

**Frozen:** 2026-10-09, before any candidate return was computed.
- It is committed together with the code that will run it.
- Its sha256 is pinned in `run.py` (`PREREG_SHA`). `run.py holdout`
  refuses to run if this file changes, and a test fails if the hash or
  the frozen periods drift.

## 0. What had been looked at before freezing

These are disclosed, not hidden.
- **Data quality, with no returns computed:**
  - session coverage in every period, holdout included;
  - the clock cross-check against Dukascopy (2015 only);
  - clock signatures in every year, holdout included;
  - the CME halt and the Xetra-open volatility peak.
- **Dukascopy quoted spreads, 2015–16** (discovery period). They set the
  conservative cost scenario.
- **Power planning:** the direction-free RMS of the 09:35 → 15:55 |move|
  in the discovery period (1.35 R).
- **Inherited evidence:** P808's +5.3 bp drift was measured by P808 on a
  QQQ panel covering 2008–2026, which **includes this holdout's
  calendar**.
- **Consequence:** the holdout is untouched **by P911** and **for H2 and
  H3**. For H1's mechanism it is not untouched, because the same
  calendar months were studied on another feed. H1's holdout therefore
  counts as an independent-feed replication, not as fresh-period
  confirmation. The only truly untouched data would be forward data,
  after 2026-09-30.

## 1. Data

- **Feed:** HistData M1 bid bars, used as the mid. Files and hashes are
  in `hd_manifest.json`.
- **Clock:** measured (`tape.py`, `HD_TZ = MEASURED`). New York wall time
  before 2019; London − 5 h from 2019.
- **Instruments:**
  - **Primary universe:** US500 (SPXUSD) and US100 (NSXUSD), pooled.
  - **Prespecified primary cell:** the pooled pair. Per-instrument
    results are reported, never selected.
  - **Transfer instrument:** GER40 (GRXEUR) on its own clock (09:00–17:30
    Berlin). It is never pooled with the primary universe.
  - **Not used:** US30. It was dropped before any return was computed,
    for data-cost reasons (the Dukascopy throttle) and because it is
    redundant with US500.
- **Session validity:** the first minute is present and at least 95% of
  the minutes are present; missing minutes are forward-filled as flat
  bars.
  - US sessions: 390 minutes from 09:30 ET.
  - GER40 sessions: 510 minutes from 09:00 Berlin.

## 2. Periods (chronological; never shuffled)

| split | dates |
|---|---|
| discovery | 2015-01-01 to 2019-12-31 |
| validation | 2020-01-01 to 2022-12-31 |
| holdout | 2023-01-01 to 2026-09-30 |

- No parameter is tuned on any period: all rules are fixed below.
- **Discovery and validation are evaluated together in one run**
  (`run.py prehold`), and their verdicts are recorded before the holdout
  is opened.
- **The holdout runs once** (`run.py holdout`), with only the primary
  parameters, and writes `holdout_lock.json` first.

## 3. Rules (`rules.py`; primary parameters are the function defaults)

**Common to all three.**
- **Bars:** bar 0 is the exchange open.
- **Exit:** a market exit at the open of bar len − 5.
- **Position:** one trade per session per instrument.
- **Scale:** D20 is the mean (high − low) of the 20 prior valid
  sessions. No trade before 20 prior sessions exist.

**H1_OPEN_DRIFT** (`open_drift`)
- **Parameters:** w = 5, stop_mult = 0.5, anchor = 0.
- **Signal:** d = sign(c[w−1] − o[0]); no trade if the move is 0.
- **Entry:** market at o[w].
- **Stop:** stop_mult × D20 from the fill. No target.

**H2_EXT_REVERT** (`ext_revert`)
- **Parameters:** k = 90, theta = 1.5, stop_mult = 0.5.
- **Signal:**
  - x = c[k−1] − o[0], and M20 is the mean |x| over the 20 prior
    sessions.
  - Fire if |x| ≥ theta × M20, with d = −sign(x).
- **Entry:** market at o[k].
- **Exits:** a limit target at o[0]; stop stop_mult × D20 from the fill.

**H3_PD_REJECT** (`pd_reject`)
- **Parameters:** start = 30, end = 210, window = 30, buffer = 0.10.
- **Levels:** PDH and PDL are the prior session's high and low.
- **Arming:** o[start] must lie strictly inside (PDL, PDH).
- **Break:** the first bar in [start, end) with h > PDH (or l < PDL).
- **Reject:** the first bar r in (break, break + window] with c < PDH
  (or c > PDL).
- **Entry:** short (long) at o[r+1].
- **Stop:** the session high (low) through bar r, ± buffer × D20.
- **First event only.** If both sides qualify on the same bar, there is
  no trade.

## 4. Execution (`sim.py`)

- **Entries:** a market entry fills at the bar's open ± half the
  round-trip spread.
- **Exposure:** starts with the entry bar.
- **Stops:**
  - triggered by the bar's low (long) or high (short);
  - filled at the stop or at a worse open (gap-through);
  - then pay half a spread plus stop slippage.
- **Limit targets:** fill at the level or a better open, minus half a
  spread.
- **Ambiguous bars:** a bar that touches both stop and target is a
  **stop**.
- **Time exit:** at the exit bar's open, minus half a spread.
- **Spread:** one per round trip. Commission is 0 (FTMO index CFDs,
  P910). There is no financing.
- **R:** |entry fill − stop|.

## 5. Cost scenarios (`sim.SCENARIOS`; round-trip spread in bp of price + stop slippage)

| scenario | round trip | stop slippage | basis |
|---|---|---|---|
| gross | 0 | 0 | frictionless reference |
| optimistic | 0.3 bp | 0 | P904 measured LSE US500 CFD close-window cost (0.26 bp) |
| **base** | **1.0 bp** | **0.5 bp** | ASSUMED, between the LSE and Dukascopy measurements |
| conservative | US500 1.9 / US100 2.6 / GER40 0.9 bp | 1.0 bp | Dukascopy 2015–16 median quoted spread (discovery period) |

None of these is FTMO's spread, which remains UNOBSERVED (P910).

## 6. Statistics (`stats.py`)

- **Primary metric:** pooled US500 + US100 mean net R per trade, under
  **base** costs.
- **Primary test:** a date-clustered one-sided t (clusters are calendar
  dates; the p-value is a normal approximation).
- **Bootstrap:** a month-block bootstrap 95% CI, 2,000 draws, seed 911.
- **Multiplicity:** Holm over the three primary hypotheses, applied
  separately in discovery and in validation, at α = 0.05 one-sided.
  - These p-values do **not** correct for the thousands of earlier cells
    Aurum tested (P818's 9,450, P828's 1,936, P834's 236). The
    inherited-search risk is handled by requiring the holdout and the
    controls; it is not claimed to be absorbed by Holm.
- **Minimum economically meaningful effect:** +0.02 R.
- **Reported, not gated:** the minimum detectable effect at 80% power,
  per sample.

## 7. Negative controls (designed before any run)

1. **Random direction:** 1,000 Rademacher draws on the real trades.
   - Each trade's opposite-direction outcome is simulated with the
     geometry mirrored about the entry bar's open, under base costs.
   - Reported as p = share of null means ≥ the observed mean.
2. **Day-shifted direction:** today's entry and exit geometry, with
   yesterday's direction from the same rule.
3. **Placebo clock (H1 only):** the same rule anchored at 12:30 (bars
   180–184 → entry at bar 185).
4. **Instrument transfer:** GER40 on its own clock, reported separately.

## 8. Robustness (frozen grids; discovery + validation only; base costs)

| rule | cells |
|---|---|
| H1_OPEN_DRIFT | w ∈ {5, 15, 30} × stop_mult ∈ {0.35, 0.5, 0.75} |
| H2_EXT_REVERT | k ∈ {60, 90, 120} × theta ∈ {1.0, 1.5, 2.0} |
| H3_PD_REJECT | window ∈ {15, 30, 60} × buffer ∈ {0.05, 0.10, 0.20} |

Also reported: per instrument, per year, the mean excluding the top 1%
of trades, and the share of positive cells.

## 9. Evidence states (`stats.status`, mechanical)

1. **INVALID IMPLEMENTATION:** a leakage or timestamp test fails.
2. **REJECTED:** the pooled discovery + validation base-cost mean is ≤ 0.
3. **If discovery or validation fails Holm:**
   - **INCONCLUSIVE** if the upper end of the 95% interval is still
     ≥ +0.02 R;
   - otherwise **REJECTED**.
4. **Pre-holdout gates.** All of the following must hold:
   - the discovery + validation mean is ≥ +0.02 R;
   - random-direction p < 0.05;
   - day-shift t < 2, and its mean is below half the real mean;
   - at least 2/3 of perturbation cells are positive;
   - the mean is positive on each primary instrument;
   - the mean excluding the top 1% of trades is > 0;
   - the conservative-cost discovery + validation mean is > 0.
5. **Holdout** (only for a hypothesis that passed step 4):
   - the base-cost mean is > 0 with one-sided p < 0.05;
   - the conservative-cost mean is > 0.
6. **All of the above → VALIDATED RESEARCH CANDIDATE.**
   - Failing any gate in steps 4–5 gives **REJECTED**, with the failed
     gates listed.
   - **EXPLORATORY PROMISE** applies only to a hypothesis that passes
     step 4 but whose holdout is not run.
   - The holdout is run for every hypothesis anyway, for reporting. It
     can only demote a status, never promote it.
7. **DEPLOYMENT ELIGIBLE** is not available in P911.

## 10. Funded-account compatibility

Evaluated **only** for a VALIDATED RESEARCH CANDIDATE. It would use FTMO
1-Step rules as re-verified in P910, the strategy's own trade
distribution, and correlated losses. Otherwise it is reported as **NOT
EVALUATED**, with the reason. No paid challenge is recommended under any
outcome.

## 11. Reproducibility

- **Code:** `apps/core/scripts/research/p911/`. Raw data are pinned by
  sha256.
- **Outputs:** `results_prehold.json` and `results_holdout.json` contain
  every trade, so every headline number recomputes from committed
  artifacts (tested).
- **Holdout lock:** `holdout_lock.json` records every holdout run.
