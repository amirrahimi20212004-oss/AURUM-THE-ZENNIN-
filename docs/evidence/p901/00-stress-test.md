# P901 — Capital Acquisition Stress Test

**Question.** Is capital acquisition constrained mainly by edge
quality, risk management, or challenge rules?

**Answer. By challenge rules and risk management. Edge quality is a
second-order variable for the first payout.** Across the full range of
expectancies this programme has ever measured, edge moves P(first
payout) by less than the restart budget alone, less than the funded
consistency rule alone, and far less than the choice of risk per trade.

| Lever (from the P900 playbook, scenario A) | Change in P(first payout) | Edge needed to offset it |
|---|---|---|
| Risk 2% → 0.75% | **−0.608** | n/a — beyond any edge measured |
| Fee budget $500 → one account | **−0.497** | ≈ 0.21 R |
| Risk 2% → 1% | **−0.454** | ≈ 0.19 R |
| Funded consistency cap 40% | **−0.344** | ≈ 0.14 R |
| Missed trades 25% | −0.076 | ≈ 0.032 R |
| Slippage ×2 | −0.035 | ≈ 0.015 R |
| Risk 2% → 3% | −0.028 | ≈ 0.012 R |
| **Net expectancy 0.000 → +0.010 R (A → C)** | **+0.025** | — |
| Missed trades 10% | −0.021 | ≈ 0.009 R |
| Commission ×2 | −0.015 | ≈ 0.006 R |

*Edge-equivalents use the measured slope of 2.40 payout-probability
points per R of net expectancy (no cap); 2.29 per R under a 40% cap.*

---

## Set-up

**Playbook, unchanged from P900.** MES, 30-minute opening range,
resting stop entries at both range edges, stop 1.5× range, target 1R,
flat at 15:55 ET, 2% of starting balance per trade (whole contracts),
one trade a day, FundedNext Rapid Pro 50K (6% target, 4% EOD trailing
floor locking at start, $250 first payout), $500 fee budget, 64
trading days, restart immediately on failure.

**One journey = one 90-day campaign.** 100,000 journeys per cell,
four 25,000-journey replicas run in parallel; standard error on a
probability near 0.68 is 0.0015.

**Trade model.** P900's adverse-excursion model: 2,556 ES 30-minute
sessions rebuilt from the tape with measured R, stop width and intraday
adverse excursion, so a winning day that dips to the floor is a breach.

**The scenarios are NET expectancies.** Mean friction per trade is
0.01418 R (P831 spread + P833 stop exit) plus 0.00635 R (assumed $1.00
micro commission) = **0.02052 R**. The gross edge is solved so the net
mean is exactly 0.000 / +0.005 / +0.010 R, then **held fixed** for the
cost stresses, so doubled costs reach the account as lower net
expectancy.

> **Scenario A is more favourable than P900's central case.** P900 set
> the *gross* edge to zero, which nets to −0.0205 R. A net-zero ORB
> needs +0.0205 R of gross edge that P834 could not validate. At
> P900's −0.0205 R the playbook gives 0.632; at A it gives 0.682.

**Definitions.**
* *Challenge pass probability* — per attempt, P(evaluation passed).
* *First payout probability* — per journey, P(≥1 payout in 90 days).
* *Expected fees* — per journey.
* *Median days to payout* — trading days, among journeys that pay.
* *Survival to payout* — per funded account, P(payout claimed before
  the floor is breached | evaluation passed).

---

## 1–2. The three scenarios, base case

| | A: 0.000 R | B: +0.005 R | C: +0.010 R |
|---|---|---|---|
| Challenge pass probability | 0.2494 | 0.2561 | 0.2630 |
| **First payout probability** | **0.6840** | **0.6960** | **0.7086** |
| Expected fees consumed | $303 | $299 | $295 |
| Median days to payout | 25 | 25 | 25 |
| Survival to payout | 0.7229 | 0.7267 | 0.7309 |

Doubling the edge from B to C adds 0.013. The whole A → C range adds
0.025, and leaves the timeline and the fee bill unchanged.

## 3. Sensitivity

**First payout probability** (change from each scenario's base in
brackets):

| Stress | A | B | C |
|---|---|---|---|
| base | 0.6840 | 0.6960 | 0.7086 |
| commission ×2 | 0.6687 (−0.015) | 0.6805 (−0.016) | 0.6925 (−0.016) |
| slippage ×2 | 0.6486 (−0.035) | 0.6610 (−0.035) | 0.6737 (−0.035) |
| consistency cap 40% | **0.3405 (−0.344)** | **0.3522 (−0.344)** | **0.3638 (−0.345)** |
| missed trades 10% | 0.6634 (−0.021) | 0.6757 (−0.020) | 0.6875 (−0.021) |
| missed trades 25% | 0.6080 (−0.076) | 0.6195 (−0.077) | 0.6305 (−0.078) |
| all four (×2, ×2, 40%, 10%) | 0.2737 (−0.410) | 0.2836 (−0.412) | 0.2936 (−0.415) |

**The other metrics under the same stresses (scenario A):**

| Stress | Pass | Fees | Median day | Survival to payout |
|---|---|---|---|---|
| base | 0.2494 | $303 | 25 | 0.7229 |
| commission ×2 | 0.2412 | $309 | 25 | 0.7185 |
| slippage ×2 | 0.2309 | $315 | 25 | 0.7131 |
| consistency 40% | 0.2427 | $383 | 34 | **0.2932** |
| missed 10% | 0.2453 | $301 | 27 | 0.7196 |
| missed 25% | 0.2345 | $292 | 30 | 0.7113 |
| all four | 0.2114 | $388 | 35.5 | 0.2669 |

*Slippage* doubles both measured components together: the spread
(which carries the entry half-spread, P832) and the stop-exit cost
(P833). *Missed trades* are entries not taken at all; the session still
passes on the clock.

### What the stresses do, mechanically

* **Costs (commission, slippage)** act purely through expectancy. Their
  payout effect matches the slope exactly: commission ×2 adds 0.0064 R
  of cost and costs 0.015; slippage ×2 adds 0.0142 R and costs 0.035.
  They lower the pass rate and change nothing else.
* **Missed trades** act through the **clock**, not the edge. A 25% miss
  rate barely changes per-attempt pass rates (0.249 → 0.235) but moves
  the median payout from day 25 to day 30 and fits fewer attempts into
  90 days. The 10% effect is the size of a 0.009 R edge.
* **The consistency cap** acts on the **funded stage**. The pass rate
  hardly moves (0.249 → 0.243) but survival to payout falls from 0.72
  to 0.29: at 2% risk most funded accounts reach $250 in one or two
  winning days, which a 40% cap forbids, and they then have to keep
  trading with the floor about two full losses away.

## 4. Which variable contributes most

### Edge, swept across everything ever measured

| Net expectancy | −0.030 | −0.0205 (P900 central) | −0.010 | 0.000 | +0.010 | +0.020 | +0.030 | +0.050 |
|---|---|---|---|---|---|---|---|---|
| P(payout), no cap | 0.607 | 0.632 | 0.658 | 0.682 | 0.706 | 0.731 | 0.754 | 0.795 |
| P(payout), cap 40% | 0.275 | 0.295 | 0.317 | 0.339 | 0.362 | 0.386 | 0.409 | 0.459 |

Going from −0.03 R to +0.05 R, a range wider than every single-cell
estimate in P834, moves P(payout) by 0.19. Even at +0.05 R, a 40% cap
leaves P(payout) at 0.459, below the zero-edge, no-cap figure of 0.682.
**No plausible edge offsets the consistency rule.**

### Risk per trade

| Risk | 0.75% | 1.0% | 1.5% | **2.0%** | 2.5% | 3.0% |
|---|---|---|---|---|---|---|
| P, net 0, no cap | 0.074 | 0.229 | 0.538 | **0.682** | 0.691 | 0.655 |
| P, net 0, cap 40% | 0.033 | 0.111 | 0.267 | **0.339** | 0.343 | 0.297 |
| P, net +0.010, no cap | 0.086 | 0.254 | 0.566 | **0.706** | 0.710 | 0.674 |

Risk swings P(payout) by 0.62. In P900 it was already optimised (2.0–2.5%
is the flat top in every scenario here too), so it is the largest lever
but no longer a free one.

### The fee budget

| Budget | One account | $250 | **$500** | Unlimited |
|---|---|---|---|---|
| A | 0.185 | 0.457 | **0.682** | 0.735 |
| C | 0.197 | 0.480 | **0.706** | 0.756 |

A single account pays out 18.5% of the time. The $500 budget, which buys
up to six fast restarts, is responsible for +0.50 of the 0.68. **Most of
the first-payout probability is bought, not earned.**

### Ranking

1. **Risk per trade** — 0.62 swing. *Risk management.* Already solved at 2%.
2. **Restart budget** — 0.50 swing. *Challenge economics:* fee price ×
   speed of resolution.
3. **Funded consistency rule** — 0.34 swing. *Challenge rules.* Unresolved:
   its percentage has never been located.
4. **Edge, full measured range** — 0.19 swing; **A → C only 0.025.**
5. Missed trades (25%) — 0.08. *Operations.*
6. Slippage ×2 — 0.035; missed trades 10% — 0.021; commission ×2 — 0.015.

---

## Conclusion

**Capital acquisition, measured as the probability of a first payout, is
constrained by challenge rules and risk management, not by edge
quality.** Within the range of expectancies this programme can plausibly
achieve, edge is worth about 0.024 payout-probability points per 0.01 R.
The consistency cap is worth 0.34, the restart budget 0.50, and the risk
level 0.62.

Three consequences:

1. **The single most valuable next action is reading FundedNext's funded
   consistency rule.** It is worth more than the equivalent of a
   +0.14 R edge, and it costs nothing to look up.
2. **Execution quality matters only through reliability.** Costs are
   already in the expectancy; missing one trade in four costs as much as
   losing 0.03 R of edge, through time alone.
3. **This does not make edge irrelevant.** It is irrelevant to the
   *first* payout because a fee-capped, restartable barrier problem is
   dominated by variance and speed. A funded account with zero net edge
   still has zero expected profit after the first claim, so edge governs
   whether there is a second payout. That is outside this test, and
   P834 found no validated edge to bring to it.

## Assumptions carried from P900

* Micro commission $1.00 round turn (ASSUMED).
* FundedNext rules from P800's registry, retrieved 2026-09-24; minimum
  trading days 1 (assumed); max position size unverified.
* No delay between evaluation pass and funded activation.
* Missed trades are independent across sessions; clustered outages
  (a lost day of connectivity repeated) would cost more than shown.

## Reproduction

```
apps/core/scripts/research/p901/stress.py   100,000 journeys x 27 cells
apps/core/scripts/research/p901/sweep.py    edge and risk sweeps, 40,000 each
apps/core/scripts/research/p901/budget.py   fee-budget lever, 100,000 each
apps/core/scripts/research/p900/sim.py      the simulator (adds missed trades
                                            and a stressable stop-exit cost)
docs/evidence/p901/p901_stress.json, p901_sweep.json, p901_budget.json
```
