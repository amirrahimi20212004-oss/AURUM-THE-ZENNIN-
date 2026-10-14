# 18 · Next execution action

## The single highest-value next action

**Measure FTMO's real US100.cash execution cost and stop-fill slippage, in R, at the stop distances the strategy cards use. Do it on FTMO's free demo, without buying anything.**

**Why this one.** It is the input every FTMO result depends on most, and it costs nothing:

| If the measured round-trip cost is… | Then (E12/E14) |
|---|---|
| ≤ 0.025 R | All 1-Step sizes, 2-Step 35K+ and Instant 4K/8K/20K are positive at zero alpha. Routes A and B can proceed to G4/G5. |
| 0.025–0.04 R | 1-Step sizes, 2-Step 70K/140K and Instant 20K stay positive. Instant 4K/8K and 2-Step 35K drop out; Route A (Instant 4K) fails above 0.034 R. |
| 0.04–0.05 R | All 1-Step sizes and Instant 20K survive. 2-Step 140K is marginal (tolerance 0.047 R). |
| 0.05–0.06 R | 1-Step 10K/35K/70K/140K and Instant 20K survive (tolerance 0.056–0.074 R). 1-Step 20K drops out (0.048 R). |
| 0.06–0.075 R | Only 1-Step 70K/140K survive (tolerance 0.073–0.074 R), so a budget of at least £421 per attempt is needed. |
| > 0.075 R | **NO PURCHASE.** |
| Any stop-fill loss > 2.0 R | **NO PURCHASE on 1-Step or Instant** (3% daily limit; `14_…` §2.1). 2-Step only. |

FTMO spreads and slippage have never been observed in this project: "UNOBSERVED. The free trial was not reachable" (P910–P912).

## Procedure (the operator runs it; this session did not and will not)

**Signing up is the operator's decision.** It needs an FTMO Free Trial login. This session made no sign-up, no purchase and no broker connection. The P912 tools are read-only or demo-only.

1. **Spreads (read-only).** Run the existing recorder `tools/p912_quote_recorder/` (MT5, US100.cash, US500.cash; built in commit 49a190b) on the Free Trial terminal for at least 10 New York sessions, covering 09:25–16:00 ET.
   - Output: the bid/ask spread at 10:00–11:59 ET (Card A entry window) and 15:55 ET (exit).
2. **Stop fills (demo orders only).** Place ≥ 40 demo round trips that follow Card A's or Card Z's exact rules at the minimum lot.
   - Use resting stop-loss orders.
   - Log intended vs filled price for entry, stop and time exit.
   - Use the P912 execution-ledger format (`scripts/research/p912/ledger.py` on `origin/claude/eager-tesla-90orqs`; currently 0 sessions recorded).
   - Leave out the minutes around restricted news (Standard account rule).
3. **Convert to R.** Cost per round trip = (spread + entry slippage + exit slippage + commission, if any) / stop distance.
   - Card A: use each day's actual opening-range stop (median about 78 NQ points on futures; US100.cash points are about equal).
   - Card Z: use the chosen fixed stop.
4. **Apply the frozen decision rule** (gates G1/G2 in `17_…`):
   - cost ≤ 0.04 R and no loss beyond 2.0 R → proceed to G4/G5;
   - otherwise, **NO PURCHASE** and close the FTMO line of work.
5. **Feed the measured cost back into the engine** and re-run E1/E2/E7/E11/E12 (about 10 minutes):

   ```
   python run_experiments.py --only E1,E2,E7,E11,E12
   python build_reports.py
   ```

   Change `COST_WIDE` in `pcae/experiments.py` to the measured value under a new, dated configuration. Keep the old one for comparison.

## In parallel, at no cost

- **G4 (contract):** read FTMO's official pages for:
  - the GBP checkout price (EUR × 0.8446 is ASSUMED);
  - reward processing time (2 days ASSUMED);
  - whether a breach while a reward is pending voids it.
- **G5 (conduct):** check FTMO's prohibited-practices list against Cards A and Z verbatim, and record the quotes in `data/`.
- **G3 (strategy):** start the forward record of S1 on data after 2026-09-30, under the frozen `STRATEGY_PREREGISTRATION.md` rules, with no parameter changes.
  - **Futility:** stop if the mean < −0.10 R after 40 trades.
  - **Validation:** needs about 470 trades for 5% significance at +0.076 R. Plan for a long horizon, or look for a stronger hypothesis.
- **Lucid:** obtain the checkout prices manually and compare them with the break-even fees in `05` §4. Most plans will fail; LucidDirect is the only plausible one.

## What would change the decision to "buy"

All of the following:
- G1 and G2 pass;
- G4 and G5 show no adverse rule;
- the operator accepts a **bounded, paid test** of payout honour: Route A, maximum loss £143. This is a contract bet, not an edge.

**A larger plan (Route C) additionally needs G3.** Until then, the correct action under every budget is **NO PURCHASE**.

## Files to re-run after any rule or price change

| Change | Update | Re-run |
|---|---|---|
| A firm's rule or price | `configs/build_products_2026_10_14.py` (new dated copy) | `python run_experiments.py` (all, about 10 min on 4 cores) |
| Report tables and doc 16 scorecard | — | `python build_reports.py` |
| Engine checks | — | `python -m pytest tests -q` (30 tests) |
