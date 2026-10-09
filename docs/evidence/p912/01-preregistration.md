# P912 — Preregistration

**Frozen:** 2026-10-09, before:
- (B) the corrected-data reassessment is run;
- (C) any execution-cost observation is collected. None exists.

Committed on its own. The commit hash is recorded in `08`.

## 0. What was already seen (disclosed)

**Phase 0:**
- Reproduction of all P911 trades (identical).
- Clock verification: 2015, 2021 and 2024 against Dukascopy.
- Calendar audit.
- Exact break-even of P911's H1 on P911's data.

**Phase 5 defect audit** (`ffill_audit.json`):
- P911's tape forward-fills missing minutes, and its simulator fills
  entries and checks stops on those fabricated bars.
- The trade-level split was seen:
  - trades whose own holding window had no filled minute averaged
    −0.001 R before the holdout;
  - the 545 trades whose window crossed filled minutes summed to
    +99.9 R.
- **That split is outcome-dependent**: winners hold longer and so cross
  more gaps. It is **not** the repair rule.
- **The session-level repair below was chosen for that reason: it is
  independent of outcome.** Its result had not been computed when this
  file was frozen.

## A. Canonical H1 (unchanged from P911)

H1 is exactly P911's `rules.open_drift` with its defaults, frozen by
P911's sha256-pinned preregistration (`1823f7ce…`):
- d = sign(close of bar 4 − open of bar 0), where bar 0 is the 09:30:00
  ET one-minute bar;
- market entry at the open of bar 5 (09:35:00 ET);
- protective stop 0.5 × D20 from the fill;
- no target;
- market exit at the open of bar 385 (15:55:00 ET);
- one trade per instrument per session; flat overnight.

**Discrepancy recorded.** The brief describes the exit as "at the
prescribed session close". The canonical exit is 15:55 ET, five minutes
before the close, as coded. The canonical version governs.

## B. Corrected-data reassessment (`p912/repair.py`)

**Defect.** Forward-filled minutes are fabricated flat prices. Fills on
them, and stop-free intervals across them, are not executable events.

**Repair.**
- A session is usable only if it has **no forward-filled minute**
  (`Bars.filled == 0`). This rule depends only on the data feed, not on
  any trade's outcome.
- History links, and hence D20 and M20, are unchanged.
- Everything else is P911's, unchanged: rules, parameters, cost
  scenarios, periods, controls, perturbation grids, Holm over H1–H3, and
  `stats.status`.

**Interpretation.**
- This re-analyses data already examined in P911. **It can demote H1
  and can never validate it.**
- The holdout was already read in P911, so it is not an independent
  test here.

**Derived threshold.**
- BE = the round-trip cost, in bp of price, at which H1's repaired
  discovery + validation pooled mean net R equals zero.
- Stop slippage is set to half the round trip (P911's base ratio 0.5 :
  1.0, "convention B").
- Computed by bisection with `p912/breakeven.py`'s method on the
  repaired sessions.
- If the repaired pre-holdout gross mean is ≤ 0, then BE = 0.

**Disposition rule from B:**

| repaired pre-holdout result | consequence |
|---|---|
| gross mean ≤ 0 | **TERMINATE H1.** No cost can be paid from a zero gross edge; the cost experiment (C) is cancelled |
| gross > 0 and the P911 status rule gives INCONCLUSIVE or better | H1 stays INCONCLUSIVE; C proceeds with threshold BE |
| status REJECTED with gross > 0 | **TERMINATE H1** on the evidence; C is cancelled |

## C. Execution-cost experiment (user-run FTMO free trial; demo only)

**Instruments.** US500.cash and US100.cash. In the P910 symbol table both
have contract size 1, USD profit currency, commission 0 and leverage
1:50.
- Availability on the user's actual trial must be confirmed at the first
  session. If either is missing: INSUFFICIENT DATA for that instrument.
- GER40 is **excluded**: H1 showed no effect at GER40's open in P911,
  so a cost measurement there has no decision value.

**Sessions.**
- Every NYSE full trading day (no holiday, no 13:00 early close) from
  the first day the user starts, consecutively, until **20 recorded
  sessions per instrument**.
- A day the user cannot attend is logged `MISSED` with its reason. It is
  never replaced by choice, and costs are never imputed for it.
- No discretionary trades.

**Procedure** (per instrument, per session):
1. **Signal.** At 09:35:00 ET, read the 09:30 bar's open and the 09:34
   bar's close on the M1 chart. Use MT5 server time converted to ET; the
   conversion is recorded.
   - Up: buy. Down: sell. Equal: no trade (logged `NO_SIGNAL`).
2. **Entry.**
   - Immediately before submitting, record bid and ask from Market
     Watch, with a screenshot or the terminal journal timestamp.
   - Submit a **market order**. Volume: lots = 500 / stop_points,
     rounded down to the volume step (≈ 0.5% risk on a 100K account).
   - Record the requested and filled volume, the fill price and time,
     and any requote or rejection.
3. **Stop.** Place a protective stop at 0.5 × D20 from the fill.
   - D20 comes from `p912/ledger.py d20 <MT5 M1 export>`. It uses the
     same 09:30–16:00 ET session range as P911, over the 20 prior
     sessions.
   - If D20 cannot be computed: record `STOP_UNKNOWN` and still measure
     entry and exit cost.
4. **Exit.**
   - If not stopped out: at 15:55:00 ET, record bid and ask, close with a
     market order, and record the fill.
   - If stopped out: record the stop level, the fill, and the bid and ask
     in the journal.
5. **After the session.**
   - Export the account statement (commission, swap, fills) and save it
     unmodified under `raw/` with its sha256.
   - Enter the row in `03-demo-execution-ledger.csv`. Any field not
     observable is entered as `UNKNOWN`, never 0.

**Measurement units** (`p912/costs.py`, tested):
- Spread: ask − bid, in points.
- Slippage: the fill against the executable side quoted at submission.
  Positive means worse. It excludes the spread.
- Round-trip cost in points = ½ entry spread + ½ exit spread + entry
  slippage + exit (or stop) slippage + commission ÷ (point value ×
  lots).
- Cost in bp = points ÷ entry mid × 10⁴.
- Cost in R = money cost ÷ (stop points × point value × lots).
- One spread per round trip. Commission once, as charged.

**Statistics** (`p912/ledger.py analyse`):
- Per instrument and pooled.
- n, mean, median, maximum, and the 90% percentile-bootstrap CI of the
  mean (session resampling, 5,000 draws, seed 912).
- No normality assumption.

**Decision** (evaluated once, after 20 sessions per instrument):
- **INSUFFICIENT DATA** if fewer than 16 valid round trips pooled,
  fewer than 8 per instrument, or more than 20% of required cost fields
  UNKNOWN.
- **TERMINATE H1** if the lower 90% bound of the pooled mean cost is
  greater than BE.
- **COST FEASIBILITY PASSED — EDGE UNVALIDATED** if the upper 90% bound
  of the pooled mean is below min(1.0 bp, BE ÷ 2), **and** each
  instrument's median is below BE ÷ 2.
- **INCONCLUSIVE** otherwise. One pre-declared extension to 40 sessions
  per instrument is then allowed, with the same rule evaluated once
  more. After that the result is final.

**No interim looks** at cost statistics before the evaluation point,
except a data-completeness check.

## D. What P912 will not do

- Optimise anything. No new opening times, holds, stops, instruments,
  filters, or exclusions of large losses.
- Use demo observations to change H1's rules.
- Recommend or price a challenge purchase.
