# P700 — Capital Acquisition Intelligence Reset

**Date:** 2026-09-23
**Question:** what should Amir trade, where, and what path maximises the probability of a funded-account payout as quickly as possible?
**Scripts:** [`inventory.py`](../../../apps/core/scripts/research/p700/inventory.py), [`economics.py`](../../../apps/core/scripts/research/p700/economics.py), [`edges.py`](../../../apps/core/scripts/research/p700/edges.py), [`decision.py`](../../../apps/core/scripts/research/p700/decision.py)
**Raw output:** [`inventory.json`](inventory.json), [`economics.json`](economics.json), [`edges.json`](edges.json), [`decision.json`](decision.json)
**Report:** [Nothing To Trade](https://claude.ai/artifact/14ULqLnTDio7mk3UNL5n9q)
**Corrects:** [P600](../p600/00-bottleneck-intelligence.md) — the `$0` fee claim, withdrawn below

> ## The answer, stated first
>
> **Amir should trade nothing that this repository has discovered, because
> it has discovered nothing tradeable.** The honest count is zero:
>
> | Count | Value |
> |---|---|
> | Hypotheses tested across 7 milestones | **322** (145 + 102 + 36 + 24 + 11 + 3 + 1) |
> | Surviving their own milestone's family correction | **1** |
> | Of those, manually tradeable | **0** |
> | Imported edges feasible with data in hand | **0** |
>
> The single survivor is the 08:30 ET US macro release reaction, and it is
> not directional. M108 measured a **2.0× to 4.1× rise in one-minute
> absolute volatility** and, in the same study, a **signed excess of −0.05
> to +0.82 bps against absolute moves of 3.8 to 12.0 bps**. A stop and a
> target harvest drift. There is no drift here to harvest.
>
> **So the recommendation is not an edge. It is a geometry, a
> measurement, and a gate.**
>
> **DECISION: OPTION A — DEPLOY NOW**, at the measured optimum, behind a
> free pre-condition that can veto it:
>
> | | |
> |---|---|
> | Venue | FTMO 100K 2-Step (the only verified rule set that permits the instrument and the hold) |
> | Risk per trade | **1.0%**, not the 0.5% every prior milestone used |
> | Trades per day | **3** |
> | Payout target | **5%** of the account |
> | Stop | no tighter than the distance that keeps round-trip cost under **0.027 R** |
> | P(first payout within 90 days) | **0.1524** one attempt, **0.2816** across the two the window fits — with **no edge at all** |
> | Breakeven fee at that cell | **719** against an aggregator figure of **540** |
> | Abort if | measured `cost_r ≥ 0.027` — then EV is **−41** and no fee is paid |
>
> **The first action costs nothing.** FTMO publishes a 14-day Free Trial
> with no entry fee on the same platforms as the paid Challenge. Twenty
> round trips on it measure the one number that decides the sign of
> everything above. That measurement is the highest-value item in this
> repository and it has never been made.

---

## Phase 0 — A correction to P600, which is mine

P600 wrote, and I wrote it:

> **The FTMO 100K challenge fee, as verified in P401, is $0.** The capital
> barrier that the whole prop-firm thesis was built around does not exist
> at this counterparty.

Both sentences are wrong. The line read `ftmo_verified().phases[0].fee`,
which P401 sets to `Decimal(0)` **by design**, so that a two-phase
programme is not charged twice. The same record, eighty lines further
down, says what the fee is:

```python
fees=FeeSchedule(kind="ONE_TIME", amount=Decimal(540), refunded_on_pass=True),
unmodelled=("fee is UNVERIFIED (price page not retrieved)", ...)
```

and P401's claim registry grades it `source=None`, note *"price page not
retrieved; aggregator figure"*. So the fee is neither `$0` nor verified.

**What is verified is the refund**, quoted by P401 from
`ftmo.com/en/faq/is-the-entry-fee-refunded/` and re-read on the FAQ today:
on the 2-Step the fee is returned with the first Reward withdrawal; on the
1-Step it is not. That is a conditional deposit, which is a different
instrument from both a sunk cost and an absent barrier.

**The amount could not be verified here either.** `ftmo.com/en/pricelist/`
and `ftmo.com/en/challenge-fees/` both return HTTP 404 through this
environment, and the 2-Step page renders its prices client-side. So this
milestone never uses a point fee. It computes the **breakeven fee** and
reports where the plausible range sits relative to it — a conclusion that
holds across the range does not need the number.

---

## Phase 1 — The strategy inventory, built mechanically

`inventory.py` reads the committed evidence JSON of M102, M104, M105,
M107, M108, M109 and P500 and grades every hypothesis by what its own
milestone did to it. Nothing is recomputed; a result that has to be
re-derived to be quoted is not a result anyone can trade on Monday.

| Grade | Count |
|---|---|
| DEAD | 13 |
| SURVIVES_OWN_NULL | 12 |
| INSUFFICIENT | 6 |
| **SURVIVES_FAMILY** | **1** |
| UNDERPOWERED | 1 |
| MEASURED_CEILING | 1 |

### M104's headline field is not M104's verdict

`discovery_result.json` carries `survives_bonferroni: true` for
`volatility_compression` and `regime_transition`. That is the
**parametric** test. The same file then carries a `placebo_gate` — rotation
nulls on the same design — and the gate demoted both:

| driver | parametric | placebo gate | empirical p | rotations run | needed |
|---|---|---|---|---|---|
| `volatility_compression` | passes | **CANDIDATE** | 0.0400 | 24 | 1,039 |
| `regime_transition` | passes | **REJECTED_BY_PLACEBO** | 0.0800 | 24 | 1,039 |

`volatility_compression`'s empirical p of 0.0400 **is the floor** of a
24-rotation test (1/25). It is censored, not confirmed, and certifying it
needed 1,039 rotations that were never run. Both drivers also carry
**negative** lift (−0.0810, −0.0762): they anti-predict their own declared
direction, and inverting them re-uses the data that selected them.

Reading the first field that looked like an answer would have given this
milestone two family survivors where the milestone recorded none.

### The one survivor, and why it cannot be traded

`us_release_0830_et | BTC/USD` clears M108's own Bonferroni bar at
p = 0.005525 on 87 events. Its measured half-life is **10.6 minutes** —
the slowest of the four instruments, EUR/USD's being 3.25 minutes. That
alone makes it machine-only.

But the disqualifying fact is not speed. M108 states it plainly:

> **Magnitude is elevated; direction is not predictable.** The
> drift-adjusted *signed* excess at one minute is −0.05, +0.82, −0.28 and
> −1.22 bps respectively — essentially zero, against absolute moves of 3.8
> to 12.0 bps.

Harvesting a volatility expansion needs a structure that is long
volatility and flat delta. FTMO's 2-Step is forex and CFDs; Topstep is CME
futures behind a 3:10 pm flat rule. **The best-evidenced effect Aurum owns
is unreachable at every venue in the programme.**

---

## Phases 2–3 — Five documented edges, four of them already disputed

`edges.py` registers only edges with a primary citation, and attaches each
one's published challenge. Every effect is haircut to **42%** of its
published value first, per McLean & Pontiff (2016), *Journal of Finance*
71(1):5-32 — portfolio returns are 26% lower out of sample and **58% lower
post-publication** across 97 predictors. The correct prior for an edge you
are importing *because* it was published is not its published effect.

| Edge | Source | Published challenge |
|---|---|---|
| Time-series momentum | Moskowitz, Ooi & Pedersen (2012), JFE 104(2) | Huang, Li, Wang & Zhou (2020), JFE 135(3): 47 of 55 assets have t < 1.65 |
| Pre-FOMC announcement drift | Lucca & Moench (2015), JF 70(1): +49 bps in 24h | Kurov, Halova Wolfe & Gilbert (2021), FRL 40: disappears after 2015–16 |
| Market intraday momentum | Gao, Han, Li & Zhou (2018), JFE 129(2) | none located |
| Currency carry | Brunnermeier, Nagel & Pedersen (2009), NBER Macro Annual 23 | JIFMIM (2021): Sharpe falls to 0.57 after a 20% loss in 2008 |
| Scheduled release reaction | Aurum M108/M109 — measured here, not imported | M108 itself: direction not predictable; M109: DECAYING |

### A method error in the first draft, and the tell that caught it

The first version decided feasibility with a **drift budget**: could the
edge's expectancy alone carry the balance to a 10% target, at
`required risk = target / (trades × expectancy)`? Every edge failed. That
was the tell — a challenge is a barrier problem, and at *exactly zero
edge* the first FTMO phase still passes **28%** of the time on diffusion
alone. The test would have rejected its own control.

Feasibility is now decided by `simulate_challenge` at each edge's own
firing frequency, read against a zero-edge control at that frequency, with
the Monte Carlo error of the difference carried alongside.

| Edge | R/trade after haircut | firings in window | pass | zero-edge control | lift | 2σ band | verdict |
|---|---|---|---|---|---|---|---|
| Time-series momentum | 0.0035 | 40 | 0.2522 | 0.2486 | +0.0036 | 0.0087 | **NOT RESOLVABLE** |
| Pre-FOMC drift | 0.2058 | 2 | 0.0000 | 0.0000 | +0.0000 | — | **INFEASIBLE** |
| Market intraday momentum | 0.0210 | 64 | 0.3901 | 0.3515 | +0.0386 | 0.0097 | **UNTESTABLE** |
| Currency carry | 0.0210 | 9 | 0.0197 | 0.0178 | +0.0019 | 0.0027 | **INFEASIBLE** |
| Release reaction | 0.0000 | 21 | 0.1258 | 0.1258 | +0.0000 | 0.0066 | **BLOCKED** |

**Read the lift against the 2σ band, not against zero.** Both numbers are
simulated, so the difference carries the error of both, and time-series
momentum's +0.0036 sits inside a band of 0.0087. It is the generator, not
an edge.

**Two constraints bind, and neither is effect size.**

*Structure.* The only family survivor has no direction (above).

*Frequency.* The pre-FOMC drift is the largest surviving effect in the
table after its haircut — 0.2058 R against 0.0210 for the next two — and it
fires **twice** in a 90-day window. **100% of its paths are unresolved when
the window closes**, and an unresolved path is a failure to pass. Carry,
at nine firings, leaves 98%. Effect size cannot buy time.

**Feasible with data in hand: 0.**

---

## The economics, and the lever nobody had pulled

### The payout target and the bet size are free parameters

FTMO sets **no** profit target on a funded account — only a 14-day wait
before the first Reward claim. How much to make before withdrawing is the
trader's choice, and it moves a barrier probability. So does bet size:
FTMO's drawdown is **static** (P401, verified), and against a static limit
P400 measured that smaller bets overshoot the barriers less.

Swept jointly, at **zero edge**, 20,000 paths per cell:

| payout target | risk | trades/day | P(payout, 90d) | value | expired | breakeven fee | EV @ 540 |
|---|---|---|---|---|---|---|---|
| 1% | 1.0% | 3 | 0.1862 | 800 | 0.032 | 183 | −290 |
| 2% | 1.0% | 3 | 0.1862 | 1,600 | 0.032 | 366 | −141 |
| 3% | 1.0% | 3 | 0.1833 | 2,400 | 0.032 | 539 | −1 |
| **5%** | **1.0%** | **3** | **0.1524** | **4,000** | 0.032 | **719** | **+152** |

### Geometry is worth 6.4× the documented edge

| Lever | Swing on P(payout) |
|---|---|
| Sizing and frequency (0.25%–2% × 1–6 per day) | **+0.1862** |
| The documented 2%/yr edge | **+0.0293** |

**And the profile every prior milestone used is not the optimum.** At
0.5% × 3/day, **50.8%** of paths expire against the window — those
milestones were measuring the clock as much as the geometry. At 1.0% ×
3/day the expired share is 3.2%.

### The one input that decides the sign

Everything above runs at `cost_r = 0`, which no trader faces. P350 put the
minimum viable edge at **−0.027 R**; P400 recomputed FTMO's at −0.0287 R.

| `cost_r` | net edge | P(ph1) | P(payout) | breakeven fee | EV @ 540 |
|---|---|---|---|---|---|
| 0.000 | −0.0000 | 0.4507 | 0.1524 | 719 | **+152** |
| 0.010 | −0.0100 | 0.4304 | 0.1359 | 629 | +77 |
| **0.027** | −0.0270 | 0.3897 | 0.1098 | 494 | **−41** |
| 0.050 | −0.0500 | 0.3360 | 0.0774 | 335 | −189 |
| 0.090 | −0.0900 | 0.2485 | 0.0376 | 156 | −369 |

**`cost_r` is not a free parameter — it is a consequence of the stop.**
Risk per trade fixes the dollars at risk; the stop fixes the position size
that puts them at risk; the cost is the spread times that position. Both
scale identically, so

```
cost_r  =  round-trip cost in price  /  stop distance in price
```

which turns the minimum viable edge into a statement about the **stop**:

| round trip (EUR/USD) | minimum stop for 0.027 R | `cost_r` at a 20-pip stop |
|---|---|---|
| 0.3 pip | 11.1 pips | 0.0150 |
| 0.6 pip | 22.2 pips | 0.0300 |
| 0.9 pip | 33.3 pips | 0.0450 |
| 1.5 pip | 55.6 pips | 0.0750 |

Those pip figures are the **stated range for raw-spread forex, not a
measurement**, and they span a factor of five. P600's value-of-information
table named this one of only two uncertainties that change an action. It
is now quantified: it changes the sign.

---

## Phase 4 — Variants of the one proven effect

Variants only, of an effect already measured. No new hypotheses.

| Variant | Data held | Fits in 90 days | Blocked by |
|---|---|---|---|
| Condition direction on the surprise | no | **no** | no consensus series held; acquisition + validation + two phases does not fit |
| Restrict to tier A releases | yes | yes | the effect it refines still has no direction |
| Select BTC/USD for its 10.6-min half-life | yes | yes | same |
| Trade the volatility expansion directly | yes | no | no venue in the programme offers a straddle |

All four are blocked by the same fact. Three refine a *magnitude*; only
the first would supply a *direction*, and it needs data Aurum does not
hold. Priced: directional content is worth **+0.015 to +0.164** on the pass
probability across the plausible range — more than anything else measured
in this milestone.

---

## Phase 5 — The falsification design (design only, nothing implemented)

**Question.** Can this pipeline detect an effect it is *known* to contain?
Until that is answered every null in the repository is ambiguous between
"no edge" and "no power".

**Procedure.** Take the held universe and the **existing** test, unmodified
— a test adjusted until it finds a planted effect has been fitted, not
validated. Plant an effect of known strength `s`. Run. Record. Repeat
across ≥ 20 seeds and a ladder of strengths **including `s = 0`**.

**The negative control is the half that catches a broken rig.** A planting
harness that leaks — that perturbs the series in a way the test can see at
zero strength — produces a high detection rate at *every* strength, and
would otherwise read as a triumphant validation.

| seeds | detections needed at α=0.05 | false-positive rate | 0-of-n upper bound | power vs 0.50 |
|---|---|---|---|---|
| 10 | 3 | 0.0115 | 0.300 | 0.945 |
| **20** | **4** | **0.0159** | **0.150** | **0.999** |
| 30 | 5 | 0.0156 | 0.100 | 1.000 |
| 50 | 6 | 0.0378 | 0.060 | 1.000 |

**Pre-registered stopping rule, fixed before any run:**

* `s = 0` detects above 0.15 → the harness leaks. Discard the run and fix
  the planting. Do not reinterpret it.
* detections at the smallest planted strength ≥ 4 of 20 → the pipeline
  **sees**; the nulls stand.
* below that bar at every strength → the pipeline is **blind**; every null
  in the repository is withdrawn.

---

## Phase 6 — Value of information, against the 90-day test

| Rank | Uncertainty | Changes the decision? | Fits in window? | Swing |
|---|---|---|---|---|
| **1** | Real round-trip cost at FTMO | **YES** | **yes** | EV +152 → −41. **Changes the sign.** Costs nothing. |
| 2 | Can the release reaction be given a direction? | YES | **NO** | +0.015 to +0.164 on P(pass) |
| 3 | Is the pipeline blind, or is there no edge? | YES | yes | redirects research; moves the 90-day payout probability by **zero** |
| 4 | What exactly does the 2-Step cost? | no | yes | breakeven is 719; same decision anywhere below it |
| 5 | Would more rotations rescue M105? | no | yes | none — P600 showed the z-scores are nowhere near the bar |

**One item is both decision-changing and free, which is why it ranks
first.** FTMO publishes a 14-day Free Trial with no entry fee, on the same
platforms as the paid Challenge
([ftmo.com/en/ftmo-free-trial/](https://ftmo.com/en/ftmo-free-trial/),
retrieved 2026-09-23). Twenty round trips measure the spread directly. The
*measurement* needs one session, not fourteen days.

---

## Phase 7 — The decision

**Option B — run the synthetic-effect experiment first.** It answers a real
question and produces no payout. Worse, it does not change the deployment
either way: a pipeline confirmed blind leaves the same empty inventory,
and a pipeline confirmed sighted confirms the inventory is empty because
there is nothing in it. **Contribution to a 90-day payout: zero.**

**Option C — acquire data first.** The only route to the one variant that
could make the proven effect tradeable, and worth more per unit of
information than anything else here. It does not fit: the median winning
path through two phases and a first Reward claim already consumes most of
the window, and there is no room in front of it for acquisition,
validation and a study. **Contribution to a 90-day payout: zero.**

**Option A — deploy now.** Not because an edge exists. Because the
geometry, sized correctly, is a near-fair bet — breakeven fee **719**
against an aggregator figure of **540**, and P(first payout inside 90 days)
of **0.1524** with no edge at all — and because deploying is the only
action that measures the highest-value uncertainty in the repository,
which B and C both leave untouched.

> ### DECISION: OPTION A — DEPLOY NOW
>
> **Conditional on one measurement, pre-registered here:** if measured
> `cost_r ≥ 0.027` then EV at a 540 fee is **−41** and the challenge is
> **not bought**. The free trial decides it, at no cost, before any fee is
> paid.

---

## Phase 8 — The 90-day payout plan

| Window | Step | Expect |
|---|---|---|
| 09-23 → 09-24 | **Open the FTMO Free Trial and measure the round-trip cost** | cost_r measured, GO or NO-GO fixed |
| 09-24 → 09-25 | **GO gate** | the fee is paid only against a measurement |
| 09-25 → 10-19 | **Trade phase one at the measured optimum** | median 17 trading days; 55% of paths do not clear this phase at all |
| 10-19 → 10-29 | **Trade phase two on the same rules at a 5% target** | median 7 trading days |
| 10-29 → 11-12 | **Funded account: trade to a 5% payout target** | median 10 trading days; the fee is refunded with this claim |

Full detail in [`decision.json`](decision.json). At the joint
optimum the whole path — challenge, verification, first Reward claim —
takes a median of **34 trading days**, against 58 at the habitual 0.5%
sizing. It finishes **2026-11-12, forty days inside the deadline.**

### The slack is the last lever, and it is worth more than any edge here

A phase-one attempt occupies **21.6 trading days** on average, pass or
fail. So a failed first attempt leaves room for a second:

| | one attempt | two attempts |
|---|---|---|
| P(payout inside 90 days) | 0.1524 | **0.2816** |
| EV at a 540 fee | +152 | **+129** |

**The retry buys probability and sells expected value, and the brief asks
for probability.** A second fee is paid only if the first attempt fails,
and it comes back only if the second one pays out, so the programme's EV
falls by 23 while the chance of a payout inside the window nearly doubles.
That is the right trade against *this* brief's criterion and the wrong one
against an open-ended horizon. The criterion decides it, not a preference.

Two assumptions are stated rather than buried, and both run the same way:
attempts are treated as **independent**, which they are not if the
trader's cost or discipline is what fails them; and a failed attempt is
charged the *mean phase-one* resolve time, which understates attempts that
die later in the chain. Both push the true figure **below** 0.2816, so
read it as a ceiling.

**What the plan honestly delivers.** P(first payout by the deadline) is
**0.2816** across both attempts. The most likely single outcome is still
**no payout**, at about 72%.

That is the geometry of a 10% target against a 10% drawdown, and no sizing
and no edge in this repository moves it materially. What the plan
maximises is what can be maximised: it sizes at the **measured** optimum
rather than the habitual 0.5%, picks the payout target that prices best,
**refuses to pay the fee until the cost is measured**, and spends nothing
on research that cannot pay out inside the window.

---

## Standing of the claims

**VERIFIED FACT.** FTMO's 2-Step entry fee is refunded with the first
Reward withdrawal; the 1-Step's is not. Quoted from ftmo.com by P401 and
re-read 2026-09-23.

**VERIFIED FACT.** FTMO's Free Trial carries no entry fee, runs 14 days,
and uses the same platforms as the paid Challenge.

**MEASURED.** Exactly one hypothesis in this repository survives its own
milestone's family correction, and its signed excess is indistinguishable
from zero. Manually deployable strategies: zero.

**MEASURED.** At zero edge and the joint optimum over sizing and payout
target, P(first payout within 90 days) is 0.1524 for one attempt and
0.2816 across the two the window fits, and the breakeven fee is 719, on
20,000 paths.

**MEASURED.** The sizing lever moves P(payout) by +0.186; the documented
edge moves it by +0.029.

**UNVERIFIED.** The FTMO fee *amount*. Both price pages returned 404 here.
Every conclusion is reported against the breakeven fee instead.

**UNKNOWN.** The real round-trip cost at any venue. This is the input that
decides the sign of the whole programme, and it has never been measured.

**ASSUMED, NOT MEASURED.** Firm annual survival (0.94) and payout denial
rate (0.10), both carried from P401 and both graded ASSUMED there. No
funded account has ever been opened from this repository.
