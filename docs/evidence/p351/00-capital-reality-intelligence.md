# P351 — Capital Reality Intelligence

**Date:** 2026-09-20
**Reproduce:** `apps/core/scripts/research/p351/reality.py`
**Raw output:** [`reality.json`](reality.json)
**Predecessor:** [P350](../p350/00-capital-extraction-intelligence.md)

> ## Does P350 survive contact with reality?
>
> **Yes in the base case, catastrophically not in the bear case, and the
> variable that decides it is one P350 omitted entirely.**
>
> | case | firm survival | denial | consistency | net R | pass | ELCE |
> |---|---|---|---|---|---|---|
> | bull | 0.95 | 0.05 | none | +0.02 | 0.3615 | **+$4,863** |
> | **base** | 0.86 | 0.15 | 30% | 0.00 | 0.1762 | **+$1,226** |
> | bear | 0.70 | 0.30 | 20% | −0.03 | 0.0189 | **−$22,927** |
>
> The base case is positive but **thin**: +$1,226 against roughly $2,800 of
> expected fee outlay, over months, with a bear tail nineteen times larger
> than the base upside. That is not a robust business; it is a positive-EV
> bet with a fat left tail.
>
> ## I was wrong about the dominant risk in P350
>
> P350 warned that counterparty risk "may dominate" and that every positive
> number should be read as an upper bound pending verification. **The
> counterparty turns out to be the least important of the three haircuts.**
>
> | assumption perturbed | value | ELCE delta |
> |---|---|---|
> | **consistency cap** | **20%** | **−$7,247** |
> | net expectancy | −0.05 R | −$5,511 |
> | payout denial rate | 0.50 | −$2,414 |
> | net expectancy | −0.02 R | −$2,102 |
> | fee doubled | $1,000 | −$1,815 |
> | payout denial rate | 0.25 | −$1,207 |
> | consistency cap | 30% | −$961 |
> | firm annual survival | **0.50** | **−$519** |
> | firm annual survival | 0.70 | −$278 |
> | firm annual survival | 0.86 | −$120 |
>
> **Even a 50% annual firm-failure rate costs only $519.** The reason is
> structural and I did not see it in P350: the payout horizon is *short*.
> Median cycle is about 37 days, and most expected value is extracted in
> the first one or two cycles. An annual hazard barely compounds over two
> months. Counterparty exposure is the gap between *earning* and
> *receiving*, not the multi-year life of an account.
>
> **The consistency rule dominates everything.** It is a payout gate on
> *how* profit was earned — commonly capping one day at 20–30% of total
> funded-period profit — and P350 did not model it at all. At a 20% cap the
> programme is **negative** at zero edge, a swing larger than a −0.05 R
> trading deficit.
>
> **But it is the one dominant risk the operator controls.** Its cost is a
> function of how much of the profit target a single day can move, and
> nothing else (Phase 4B). At a fixed 3% daily risk budget, spreading it
> across 24 trades instead of 1 takes the cost from 0.158 of pass
> probability to 0.012. That is a sizing decision, not a market view.

---

## Phase 1 — Assumption Registry

| Assumption | P350 value | Grade | Basis |
|---|---|---|---|
| Barrier geometry (target, drawdown) | 8% / 10% | **VERIFIED (internal)** | Simulator reproduces closed form: 0.5000 vs 0.5000 |
| Two-phase structure | both required | **PARTIALLY VERIFIED** | Standard published shape |
| Daily drawdown binds | 5% | **FALSIFIED — it does not** | See Phase 3 |
| Trailing funded drawdown | on | **PARTIALLY VERIFIED** | Common; costs 5–7 pts |
| Fee / payout ratio | $500 / $6,400 | **PARTIALLY VERIFIED** | Representative |
| Firm honours payouts | assumed certain | **FALSIFIED as an assumption** | ~13–14% of operators ceased 2024–25 |
| Payout denial rate | assumed zero | **UNVERIFIED** | No credible denominator found; swept |
| **Consistency rule** | **omitted** | **UNVERIFIED — and dominant** | Widely published at 20–30% |
| i.i.d. trades, fixed risk | assumed | **UNVERIFIED** | Unmeasurable without a live record |
| 24 payout cycles | cap | ASSUMED, conservative | — |

## Phase 2 — Counterparty Intelligence

Documented, from trade press and industry trackers rather than primary
filings — graded **PARTIALLY VERIFIED**:

- **~80–100 prop firms ceased operating** between February 2024 and late
  2025, reported as **13–14% of global operators**, triggered largely by
  MetaQuotes revoking platform licences in February 2024.
- **True Forex Funds** — licences pulled Feb 2024, closed May 2024, ~300
  traders and ~$1.2M reported unpaid.
- **The Funded Trader** — paused March 2024, later **admitted over $2M in
  denied payouts**.
- **SurgeTrader** — ceased operations May 2024, a week after its platform
  licence was terminated.
- **FundingTicks** — retroactive rule changes Dec 2025, wind-down Jan 2026.
- **MyForexFunds** — CFTC action August 2023 froze roughly **$310M** in
  trader balances. The case was later **dismissed with prejudice** in 2025
  with the regulator sanctioned for misconduct. *The firm was vindicated
  and traders still lost access to their capital for about two years.*

**The lesson is not that firms are fraudulent.** It is that a trader's
capital can be frozen for years by an action against a firm that turns out
to be in the right. That is a risk no rule-reading can remove.

**But it is not the dominant risk**, because the exposure window is short
if payouts are taken promptly. This is the single most actionable finding
in the report: **take the first eligible payout, always.**

## Phase 3 — Challenge Geometry

| structure | combined pass | ELCE |
|---|---|---|
| drawdown 12% (vs 10%) | 0.2874 | **+$3,941** |
| baseline 8% / 10% flat, 5% daily | 0.2693 | +$3,013 |
| no daily limit | 0.2693 | +$3,013 |
| daily 3% instead of 5% | 0.2693 | +$3,013 |
| trailing drawdown in evaluation | 0.2224 | +$2,647 |
| consistency cap 30% | 0.1762 | +$2,052 |
| fee $1,000 | 0.2693 | +$1,198 |
| drawdown 6% | 0.1910 | **−$254** |
| **consistency cap 20%** | **0.0544** | **−$4,234** |

**Two findings here matter.**

**The daily drawdown limit is inert.** 5%, 3% and none give *identical*
results, because 3 trades a day at 0.5% risk can lose at most 1.5% — the
limit cannot bind. A trader sized small is simply not exposed to the rule
that fails most accounts. It becomes live only at larger size.

**Drawdown distance is the dominant favourable term.** Moving the limit
from 10% to 12% is worth +$928; cutting it to 6% turns the programme
negative. Target distance and drawdown distance are the two numbers to
read off a firm's terms first.

## Phase 4 — Sensitivity

Ranked by absolute ELCE impact, base = +$3,013 at zero edge:

1. **Consistency cap at 20% — −$7,247** (dominant)
2. Net expectancy −0.05 R — −$5,511
3. Payout denial at 50% — −$2,414
4. Net expectancy −0.02 R — −$2,102
5. Fee doubled — −$1,815
6. Firm annual survival at 50% — −$519

**Noise floor:** 5,000 paths give a standard error near 0.006 on a
probability of 0.27, so ELCE deltas below roughly ±$500 are not resolvable.
That places *every* firm-survival perturbation and the "risk per trade 1%"
result (+$284) inside the noise. They are reported as non-effects, not as
small effects.

## Phase 4B — What is the consistency cap's cost a function of?

Phase 4 ranks the consistency cap as the dominant risk. That is only half
an answer, because a risk the operator controls is a different object from
one imposed on them. This sweep measures the pass probability a 0.30 cap
*removes*, at zero edge, 5,000 paths.

| daily risk budget | trades/day | risk/trade | uncapped | capped | removed |
|---|---|---|---|---|---|
| 0.25% | 1 | 0.25% | 0.5330 | 0.5330 | 0.0000 |
| 1.00% | 1 | 1.00% | 0.5398 | 0.5398 | 0.0000 |
| 3.00% | 1 | 3.00% | 0.5036 | 0.3460 | **0.1576** |
| 0.75% | 3 | 0.25% | 0.5474 | 0.5474 | 0.0000 |
| 1.50% | 3 | 0.50% | 0.5224 | 0.4856 | 0.0368 |
| 3.00% | 3 | 1.00% | 0.5196 | 0.3654 | 0.1542 |
| 6.00% | 3 | 2.00% | 0.4106 | 0.2126 | 0.1980 |
| 3.00% | 6 | 0.50% | 0.5146 | 0.4064 | 0.1082 |
| 3.00% | 12 | 0.25% | 0.5390 | 0.4854 | 0.0536 |
| 12.00% | 12 | 1.00% | 0.4554 | 0.2194 | **0.2360** |
| 3.00% | 24 | 0.125% | 0.5384 | 0.5266 | 0.0118 |

**The cap's cost is a function of one thing: how much of the profit target
a single day can move.** Not trade count, not style, not edge. Holding the
daily risk budget fixed at 3%, spreading it over more trades takes the cost
from 0.158 to 0.012 — a day built from many small bets lands near its mean,
so profit distributes itself across days and there is nothing to refuse.
Holding trade count fixed at three a day, raising risk per trade from 0.25%
to 2% takes the cost from 0.000 to 0.198.

**This corrected the `consistency_cap` docstring, which had the trade-count
axis backwards.** It asserted the cap punishes "few trades, large R". Large
R is right; few trades is wrong, and at a fixed risk budget exactly
backwards.

**Two measurement traps, both hit and both fixed:**

*The raw blocked tally is not a measure of harm and is non-monotone.* At
3% daily risk it peaks in the middle of the range: once days grow large
enough, fewer paths survive to reach the target at all, so fewer are there
to be refused — the count falls while the damage rises. The pass
probability against an uncapped run is the measure; the tally is a
diagnostic.

*The first run of this sweep credited the cap with expiries.* At the
default 120-day limit, the small-risk rows showed uncapped pass
probabilities of 0.0380, 0.2154 and 0.3710 — those paths were running out
of days, not failing, and a path that never reaches the target cannot be
refused by a concentration rule. The table above lifts the limit to 2,000
days; the `expiry_share_uncapped` column in `reality.json` is 0.0000 in
every row but the most extreme (0.0330), which is how the control is
checked rather than trusted.

**The operational consequence, and its limit.** Sizing down is protective
three times over: it keeps the daily drawdown limit inert (Phase 3), it
moves the zero-edge pass probability up toward the barrier ratio, and it
takes the consistency cap from dominant to negligible. But the discarded
120-day run is the counterweight and is worth keeping: at 0.25% risk on one
trade a day, only 3.8% of paths reached the target inside 120 days. **There
is an interior optimum** — small enough that no single day dominates, large
enough to finish inside the evaluation window — and it sits between the two
runs, not at either end. Finding it needs the chosen firm's actual day
limit, which is a number to read off terms, not to model.

## Phase 5 — Reality Stress Test

Base case **+$1,226** survives. Bear case **−$22,927** does not. The
distribution is deeply asymmetric: the downside is roughly nineteen times
the base upside, and it is reached by a combination — a tight consistency
cap *and* a mild negative edge *and* elevated denial — each of which is
individually survivable.

## Phase 6 — Execution Capability Audit

| Capability | State |
|---|---|
| Simulated broker, ledger, positions, fills | **Exists** — `paper/`, explicitly "never a real broker, never a network client, never real money" |
| Daily / weekly drawdown enforcement | **Exists** — `risk/evaluator.py` |
| Venue constraint extension point | **Exists** — `risk/venue.py` |
| Trailing drawdown, consistency, scaling, min-days | **Named and unimplemented** |
| **Network client to any real venue** | **Does not exist.** Zero outbound broker calls anywhere. |

The most useful thing found in this audit is that **Milestone 67 already
anticipated this exact problem**. `risk/venue.py` is a Protocol-typed
extension point naming trailing drawdown, consistency rules, scaling plans
and minimum trading days — with zero concrete implementations, deliberately,
because its own instruction was *"never invent a funded firm's actual
thresholds."*

**That is precisely the state P351 is in.** The architecture is waiting for
one input it has always refused to fabricate: a real firm's confirmed
rules. The gap is an integration and a rule set, not a rebuild.

## Phase 7 — First Payout Blueprint

1. **Read three firms' terms and record five numbers each**: profit target,
   drawdown distance, drawdown style (flat or trailing), consistency cap,
   and the evaluation day limit. Reject any firm with a cap at or below
   20%. This step is free and is worth more than any edge Aurum could
   plausibly find.
2. **Compute cost-in-R** for the intended instrument and stop distance.
   Above 0.027 R the programme is negative before a trade (P350).
3. **Size so no single day can move a large share of the target, subject
   to finishing inside the day limit.** Phase 4B: at a 3% daily risk
   budget this is worth up to 0.15 of pass probability and costs nothing
   but discipline. The day limit is the binding constraint in the other
   direction — size too small and the account expires instead of passing,
   which is why step 1 now records it.
4. **Implement `VenueConstraintCheck`** for the chosen firm against
   `risk/venue.py`. The seam exists.
5. **Paper-trade the mechanical rule** through `paper/broker.py`, logging
   every deviation from the fixed risk fraction. The output is the
   behavioural adherence measurement neither P350 nor P351 could make.
6. **Build the network client.** One integration.
7. **Run the challenge, taking the first eligible payout.** Do not compound
   inside the account — that is what turns a short counterparty exposure
   into a long one.

## Phase 8 — Failure Analysis: what would prove P351 wrong

- **A verified pass rate materially below 17%** for disciplined traders
  would mean the i.i.d. assumption is wrong and the behavioural deficit
  dominates everything modelled here.
- **A consistency rule stricter than modelled**, or one applied to the
  evaluation phase rather than only the funded stage, moves the base case
  negative.
- **Evidence that denials correlate with profitability** — that firms deny
  *because* a trader is winning — would break the independence assumption
  and invalidate the whole payout stream, not just scale it.
- **A payout queue longer than one cycle** would lengthen counterparty
  exposure and reverse this report's finding that firm survival is
  immaterial.
- **Slippage materially above the modelled cost** on the chosen instrument.
- **A consistency cap computed on a rolling window, or on trade count
  rather than daily profit share**, would break Phase 4B's sizing defence:
  the cost would stop being a function of daily P&L spread, and spreading
  risk across more trades would no longer buy anything.

## The ten questions

**1. Is P350 likely correct?** Directionally yes, quantitatively no. The
sign survives; the margin is far thinner and one omitted rule can flip it.

**2. Weakest assumptions?** The consistency rule (omitted), the payout
denial rate (no denominator found), and i.i.d. trading discipline
(unmeasurable without a live record).

**3. Largest source of model risk?** The consistency rule — a single
published number, currently unread, worth ±$7,247. Note the asymmetry:
it is the largest *model* risk and simultaneously the most *controllable*
real risk, because Phase 4B shows its cost is set by position sizing
rather than by the firm.

**4. Largest source of real-world risk?** Behavioural: the gap between a
disciplined 17–27% model trader and an actual one. Not counterparty.

**5. Does positive EV survive realistic assumptions?** **Yes, narrowly.**
+$1,226 base. It does not survive the bear case.

**6. Shortest path to first payout?** Phase 7 above. Step 1 is free and
decides more than steps 2–6 combined.

**7. What must Aurum build next?** A `VenueConstraintCheck` implementation
and a network client. Both are small; the seam was built in M67.

**8. What should Aurum stop building?** Edge-discovery research. Not
because it failed — because at zero edge the programme is already
positive, and the cheapest available improvement (firm selection) is
larger than a +0.05 R edge would be.

**9. What could completely invalidate the roadmap?** Evidence that denials
target profitable traders. That would make the payout stream conditional on
not succeeding, and no amount of geometry survives that.

**10. What should Amir do tomorrow morning?** Open three firms' terms and
write down five numbers each: target, drawdown, drawdown style, consistency
cap, evaluation day limit. That is an hour of reading and it dominates
every other action available. The fifth number is new: Phase 4B showed the
day limit is what stops sizing down from being a free defence against the
cap.

## Verdict: Capital Geometry or Market Edge?

**Capital Geometry — but for a narrower reason than P350 implied.**

Not because geometry is more profitable than edge. A +0.05 R edge is worth
more than most geometry choices. Geometry wins because **reading a firm's
terms costs an hour and finding an edge has cost six milestones and
produced nothing.** The return on the next hour is higher than the return
on the next quarter.

That is a statement about cost, not about markets. If a verified consistency
cap and drawdown distance turn out to be unfavourable across every
accessible firm, this verdict reverses immediately — and Aurum would be
back to needing an edge it does not have.
