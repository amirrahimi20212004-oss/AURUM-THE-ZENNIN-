# P912 Phase 2 — Cost Metric Audit

**Scripts:**
- `p912/costs.py` holds the conversions; tested in
  `tests/test_p912_opening_drift.py`.
- `p912/breakeven.py` writes `breakeven.json` and
  `breakeven_repaired.json`.

## 1. How P911 charged costs (`p911/sim.py`, read line by line)

**Inputs.** The cost of a scenario is given in **bp of price**: a
round-trip spread `rt_bp` plus stop slippage `stop_bp`. The price is the
**open of the entry bar**: HistData's bid, used as the mid.

**Conversion:**
- half = rt_bp × 10⁻⁴ × P ÷ 2 points;
- slip = stop_bp × 10⁻⁴ × P points.

**Where they are charged:**
- Entry fill = open ± half.
- Time or limit exit = price ∓ half.
- Stop exit = fill ∓ (half + slip).

**Result: one spread per round trip, with stop slippage only on stop
exits. Nothing is double counted.**

**R.** For H1 the stop is placed `stop_dist` = 0.5 × D20 from the
**actual fill**, so R = stop_dist exactly. The spread is not inside R.

**Cost of k bp in R** = k × 10⁻⁴ × P ÷ (0.5 × D20). It differs trade by
trade.

| sample | mean R per bp | median | p10 – p90 |
|---|---|---|---|
| P911 disc + val | 0.0182 | 0.0179 | 0.0089 – 0.0294 |
| repaired disc + val | 0.0167 | 0.0157 | 0.0086 – 0.0267 |
| repaired holdout | 0.0185 | 0.0180 | 0.0114 – 0.0267 |

**In words:** 1 bp of price costs about 1.7–1.8% of the initial trade
risk on an average day, and 0.9–2.9% between quiet and volatile days.

## 2. The four quantities, reconciled

For an FTMO index CFD (contract size 1, point value 1 USD per lot,
P910):
- **bp of price** = cost points ÷ P × 10⁴.
- **bp of notional** = cost money ÷ (P × lots × point value) × 10⁴. This
  is the same number, because lots and point value cancel. It differs
  only for per-lot charges such as commission, which is 0 on these
  instruments and is converted explicitly in `costs.breakdown`.
- **R** = cost money ÷ (stop points × lots × point value) = cost points ÷
  stop points. Lots cancel.
- **% of initial risk** = 100 × R.

**Worked example.** US500 at P = 7,765 (P910 reference price), D20 =
90 points, so the stop is 45 points:
- a 1.0 bp round trip = 0.78 points = 0.0173 R = 1.73% of initial risk;
- with 1 lot, that is $0.78 of cost against $45 of risk.

## 3. The "≈ 2.4 bp" break-even

**P911's number:**
- (gross − 0) ÷ (gross − base) = 0.0581 ÷ 0.0246 = **2.37 ×** the
  **base scenario**, over all periods, assuming cost scales linearly.
- The base scenario is **1.0 bp of spread plus 0.5 bp of stop
  slippage**.
- So the statement means "2.37 bp of spread plus 1.18 bp of stop
  slippage". P911's `08` shortened this to "≈ 2.4 bp round trip", which
  is ambiguous.
- It was also computed on all periods, holdout included.

**Exact re-simulation.** P911's rules and execution model, with the
cost varied and the mean solved for zero:

| trades | spread only (stop slippage 0) | stop slippage = ½ round trip |
|---|---|---|
| P911 disc + val | 2.61 bp | 2.18 bp |
| P911 holdout | 3.79 bp | 3.24 bp |
| P911 all periods | 2.98 bp | **2.48 bp** |
| **repaired disc + val** (01-B) | 4.04 bp | **3.29 bp = BE (frozen rule)** |
| repaired holdout | 4.18 bp | 3.50 bp |
| repaired all periods | 4.09 bp | 3.39 bp |

**Verdict:**
- **"2.4 bp" is withdrawn as a threshold.**
- It is approximately right only for one convention (stop slippage at
  half the spread) on one sample (all periods, unrepaired).
- It used the holdout, and it rests on trades affected by the
  forward-fill defect.
- **The threshold P912 uses is BE = 3.29 bp**, the round trip with stop
  slippage at half the spread. Its definition was frozen in
  `01-preregistration.md` (B) before it was computed, and it uses only
  repaired pre-holdout data.

**Thresholds for the demo experiment** (01-C):
- **Terminate** if the lower 90% bound of the mean measured cost is
  above 3.29 bp.
- **Pass** if the upper 90% bound is below min(1.0, 3.29 ÷ 2) = 1.0 bp,
  and both instrument medians are below 1.65 bp.

**What a measured cost means for H1** (repaired disc + val, gross
+0.070 R): roughly 0.07 R − cost_bp × 0.0167 R − stop slippage. At 1 bp
that is +0.05 R. At 3.3 bp it is 0.

## 4. Per-trade fields the ledger computes (`costs.breakdown`)

1. **Spread cost:** ½ the entry spread + ½ the exit spread, in points.
2. **Commission:** as charged, account currency, once per round trip.
3. **Entry slippage:** fill − ask (buy) or bid − fill (sell). Positive
   means worse.
4. **Exit slippage:** the same on the exit side.
5. **Stop deterioration:** the exit slippage when the exit is a stop.
6. **Currency conversion:** `fx_to_account`. It is 1 for US500.cash and
   US100.cash in a USD account.
7. **Total money cost:** points × point value × lots × fx + commission.
8. **Total in bp:** total points ÷ entry mid × 10⁴.
9. **Total in R:** money cost ÷ (stop points × point value × lots × fx).

**Unknown inputs.** Any UNKNOWN input makes the total UNKNOWN. It is
never 0.
