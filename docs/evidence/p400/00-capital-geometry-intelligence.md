# P400 — Capital Geometry & Edge Discovery Intelligence

**Date:** 2026-09-20
**Reproduce:** `apps/core/scripts/research/p400/geometry.py`
**Raw output:** [`geometry.json`](geometry.json)
**Registries:** `scripts/research/p400/registry.py` (firms), `edges.py` (edges)
**Predecessors:** [P350](../p350/00-capital-extraction-intelligence.md), [P351](../p351/00-capital-reality-intelligence.md)
**Report:** [Two Halves That Do Not Fit](https://claude.ai/artifact/AVKQ2KD3m94ftfmQcLcjq3)

> ## Are edge and capital one problem?
>
> **Yes, and P400 found two things that are invisible unless you look at
> both at once.**
>
> 1. **Position-sizing advice inverts depending on the firm's drawdown
>    style.** Against a flat limit, smaller bets raise the zero-edge pass
>    probability. Against a trailing limit they *lower* it, because a
>    trailing floor ratchets once per new high and more trades means more
>    highs. This corrects a claim `aurum_core.capital` had documented.
> 2. **The edges with the best survival evidence are structurally
>    forbidden by the accounts that fund them.** Trend following, carry and
>    cross-sectional momentum all need multi-day holds. Topstep's own help
>    centre requires every position flat by 3:10pm CT, with no swing
>    trading. Three of the four best-surviving effects cannot be run in a
>    futures evaluation account at all.
>
> Neither finding is reachable from edge research or capital research
> alone. That is the brief's thesis, and it survives.
>
> ## P350 was right about a firm it never named
>
> P350 computed a minimum viable edge of **−0.027 R** against an assumed
> 8%/10% two-phase programme with an 80% split. Priced against FTMO's
> actual published shape, the answer is **−0.0287 R**. P350 had
> accidentally described a forex programme almost exactly — and its
> conclusion holds *for that programme only*.
>
> Against the futures programmes Aurum would more plausibly have opened,
> the same calculation gives **+0.0474 R** for Topstep. The sign flips. A
> zero-edge trader is not in a positive-expectancy game at Topstep; they
> need a real, measured edge first.
>
> ## What actually dominates
>
> | | P351 said | P400 measures |
> |---|---|---|
> | Barrier ratio | 0.556 (assumed) | **0.333** (Topstep, Apex) |
> | Consistency cap | 20–30%, worth −$7,247 | **40–55%, worth −$15** |
> | Fee | one-time $500 | monthly $85–$199 + activation |
> | Payout per cycle | $6,400 uncapped | $2,500–$4,000, capped |
> | Dominant risk | the consistency rule | **the barrier ratio** |
>
> P351's "dominant risk" was an artifact of assuming a 20–30% consistency
> band. Real published caps are 40–55%, where the rule is nearly inert.
> The term that actually decides the answer is the one both earlier
> milestones assumed rather than read.

---

## Phase 0 — Assumption Destruction

Four stances were tested against Aurum's own evidence. Each is stated as
Aurum has actually behaved, not as it would describe itself.

| Assumption driving Aurum | Status after P400 |
|---|---|
| **Edge-first**: find a predictive signal, then monetise it | **Falsified as a strategy, not as a belief.** Six milestones, 333 DEAD statuses, 0 ACTIVE. The literature says this is the expected outcome, not a failure of method — see Phase 3. |
| **Capital-first**: acquire funded accounts, edge is optional | **Falsified for futures programmes.** True only against FTMO-shaped geometry; Topstep requires +0.047 R before the programme breaks even. |
| **Geometry-first**: pick the firm with the best barriers | **Survives, and is the cheapest lever** — but insufficient alone, because the best geometry still needs an edge the venue permits you to hold. |
| **Diversification-first**: spread across firms and strategies | **Falsified as a default.** ELCE is linear in accounts, so diversifying costs expected value and buys exactly one thing: independence from a single counterparty. At a $5,000 budget the 60% cap costs $7,342. |

**The assumption nobody had examined** is the one that mattered: that a
prop account is a venue-neutral wrapper around a strategy. It is not. The
drawdown style changes the optimal bet size, and the flat-by-close rule
eliminates entire families of edge. Venue and strategy are not separable.

## Phase 1 — Reality Registry

Graded **by retrieval, never by plausibility**. A number read from the
firm's own help centre is `VENDOR_PUBLISHED` even when it looks wrong; the
same number from a review site is `ASSUMED`, because aggregators are
affiliate-funded, stale, and were observed during this retrieval
contradicting both each other and the primary source.

| Item | Grade | Basis |
|---|---|---|
| Topstep consistency mechanic (best day ÷ total profit, target rises) | **VENDOR_PUBLISHED** | help.topstep.com, retrieved 2026-09-20 |
| Topstep Express Funded consistency (40%, gates payout) | **VENDOR_PUBLISHED** | help.topstep.com |
| Topstep payout policy (90/10, 5 winning days ≥ $150, caps) | **VENDOR_PUBLISHED** | help.topstep.com |
| Topstep flat-by-3:10pm CT, no swing trading, no forex | **VENDOR_PUBLISHED** | help.topstep.com |
| Topstep dollar parameters ($6,000 target, $3,000 MLL, $99/mo) | **ASSUMED** | aggregator only; primary page did not carry the figures |
| Apex evaluation (6% target, 7 min days, trailing threshold) | **ASSUMED** | help-centre text via search; direct fetch returned 403 |
| Apex 6-payout cap, $2,500 per-payout cap | **ASSUMED** | aggregator |
| FTMO geometry (10%/5% targets, 10% static, 5% daily, 80% split, refund) | **ASSUMED** | aggregator; **no primary retrieval succeeded** |
| Firm annual survival | **ASSUMED** | P351's trade-press prior, adjusted by tenure |
| Payout denial rate | **ASSUMED** | no firm publishes one; no denominator exists |
| Aurum's own null edge results | **MEASURED** | M102, M104, M105, M107, M108, M109 |

**Nothing in this milestone is graded MEASURED except Aurum's own
results.** No account has been opened at any firm. Every firm number is
what the firm or a third party *says*, which P351 established is a
different thing.

**The top-ranked firm has the weakest evidence in the file.** FTMO wins
Phase 2 by an order of magnitude and every one of its terms is
aggregator-sourced. That is stated here rather than buried, because it is
the single largest reason not to act on the ranking yet.

## Phase 2 — Prop Firm Geometry Ranking

Zero edge, 0.5% risk per trade, 3 trades/day, 5,000 paths.

| Firm | Barrier ratio | Combined pass | Attempts | Expected fee | Payout | Cycles | **ELCE** | Evidence |
|---|---|---|---|---|---|---|---|---|
| FTMO 100K | 0.500 | 0.2482 | 4.03 | $1,636 | $4,000 | 1.503 | **+$3,775** | ASSUMED |
| Apex 100K | 0.333 | 0.1538 | 6.50 | $553 | $2,500 | 0.270 | **+$41** | ASSUMED |
| Topstep 100K | 0.333 | 0.1652 | 6.05 | $748 | $2,700 | 0.195 | **−$275** | ASSUMED |

**The futures accounts mostly never pay out.** Expected payout cycles of
0.195 and 0.270 mean that roughly **four out of five funded futures
accounts die before their first payout**. That is not a fee problem or an
edge problem; it is the 3% trailing drawdown.

**FTMO's advantage is the static drawdown.** A 10% floor that never moves,
against a 5% funded target, gives a cycle survival high enough to produce
1.5 expected payouts. Two evaluation phases cost it, and it still wins by
a factor of ninety.

## Phase 3 — Edge Survival Registry

Ranked by years survived *after publication*, then evidence quality, then
decay risk — never by reported return, which is the one property a
data-mined result always has.

| Edge | Yrs post-pub | Decay | Testable with Aurum's data |
|---|---|---|---|
| Cross-sectional momentum (equities) | 33 | MEDIUM | no |
| Variance / volatility risk premium | 23 | HIGH | **yes** |
| Time-series momentum (trend following) | 14 | MEDIUM | no |
| Carry | 8 | MEDIUM | no |
| Novel intraday microstructure (Aurum's own) | — | UNKNOWN | yes |
| Calendar and seasonality | — | HIGH | yes |

**Two meta-results reframe Aurum's entire research history:**

- **McLean & Pontiff (2016)**, 97 published predictors: returns 26% lower
  out-of-sample, **58% lower post-publication**.
- **Hou, Xue & Zhang (2020)**, 447 anomalies re-tested: **64% insignificant
  at the 5% level, 85% at t > 3**.

The base rate for a published anomaly surviving replication is roughly
15–36%. **Aurum's 333 DEAD statuses are not evidence that Aurum's methods
are weak** — they are what the base rate predicts, in a setting harder
than any of those papers worked in, searching for *new* effects rather
than replicating documented ones.

**The interaction that matters:** of the four best-surviving effects,
three require multi-day holds. Topstep requires flat by 3:10pm CT with no
swing trading. **The edges with the best evidence cannot be traded in the
accounts Aurum was planning to fund itself with.** FTMO permits swing
trading — so the geometry ranking and the edge registry point at the same
venue, by entirely independent routes.

## Phase 4 — Minimum Viable Edge

| Firm | Breakeven expectancy | ELCE at zero edge | ELCE at +0.20 R |
|---|---|---|---|
| Topstep 100K | **+0.0474 R** | −$299 | +$4,578 |
| Apex 100K | −0.0013 R | +$9 | +$4,574 |
| FTMO 100K | **−0.0287 R** | +$3,403 | +$83,727 |

P350's answer was −0.027 R. FTMO's is −0.0287 R. **P350's model was a
description of FTMO that nobody recognised as one.**

## Phase 4B — Sizing inverts under a trailing drawdown

6% target, 3% drawdown, consistency removed, day limit lifted, 5,000 paths.

| Risk per trade | Flat drawdown | Trailing drawdown |
|---|---|---|
| 0.25% | 0.3180 | **0.1208** |
| 0.50% | 0.3172 | **0.1652** |
| 1.00% | 0.2974 | **0.1660** |
| 2.00% | 0.3056 | 0.1018 |

Flat: smaller is better, converging up toward the 0.333 barrier ratio,
exactly as `capital` documents. Trailing: smaller is **worse**, with an
interior optimum near 0.5–1%.

A trailing floor ratchets once for every new high the balance sets, and
the number of new highs grows with the number of trades. Betting smaller
means trading more, which means ratcheting more, which means a floor that
climbs to meet you. **"Reduce size" is correct against a static limit and
actively harmful against a trailing one**, and `capital`'s docstring has
been scoped accordingly.

## Phase 5 — Execution Capability Audit

Unchanged from P351 and re-verified against the current tree:

| Capability | State |
|---|---|
| Simulated broker, ledger, positions, fills | Exists — `paper/` |
| Daily/weekly drawdown enforcement | Exists — `risk/evaluator.py` |
| Venue constraint extension point | Exists — `risk/venue.py`, Protocol-typed, zero implementations |
| Trailing drawdown, consistency, scaling, min-days | **Named and unimplemented** |
| **Network client to any real venue** | **Does not exist.** Zero outbound broker calls anywhere. |

P400 adds one item to this list that P351 could not see: **a trailing
drawdown simulator now exists and is tested** (`capital.challenge`), which
is the single most load-bearing venue rule for futures programmes. The
`VenueConstraintCheck` implementation still does not.

## Phase 6 — Learning Velocity

Information gain per calendar day, scored from each milestone's own
evidence document. Gain = decisions changed + assumptions falsified + 3×
edges validated + 1 if it left reusable capability.

| Activity | Days | Gain | **RE** |
|---|---|---|---|
| **Reading three firms' published terms** | 0.2 | 9.0 | **45.00** |
| Capital reality falsification (P351) | 1.0 | 8.0 | 8.00 |
| Capital extraction pricing (P350) | 2.0 | 4.0 | 2.00 |
| Information persistence (M109) | 4.0 | 3.0 | 0.75 |
| Information diffusion (M108) | 6.0 | 3.0 | 0.50 |
| Feature/edge discovery (M102/104/105/107) | 28.0 | 2.0 | **0.07** |

Programme-wide: **0.704 gain/day**.

**Four hours of reading outscored twenty-eight days of research by a
factor of 640.** That is not a claim that research is worthless — the
reading was only possible because P351 had established what to look for.
It is a claim about *sequencing*: Aurum consistently built machinery
before checking the constraints the machinery would have to satisfy.

**A limitation, stated rather than hidden:** the "calendar spent on
activities that changed nothing" metric returns 0.0%, because every
milestone falsified at least one assumption. The metric is vacuous as
constructed and is reported only to say so.

## Phase 7 — Counterparty Risk Registry

| Firm | Annual survival | Denial rate | Years operating | Weakest grade |
|---|---|---|---|---|
| Topstep | 0.93 | 0.10 | ~13 | ASSUMED |
| FTMO | 0.94 | 0.10 | ~11 | ASSUMED |
| Apex | 0.90 | 0.12 | ~5 | ASSUMED |

**Every input is ASSUMED and the scores should not be used to separate the
firms.** No firm publishes a denial rate, no independently audited payout
total was located, and the survival prior is P351's trade-press figure
adjusted by tenure — a judgement, not a measurement.

P351's finding that counterparty risk is second-order still holds and is
strengthened: the futures payout horizon is now measured at **6.7–6.9 mean
trading days per attempt**, so annual hazard barely compounds. The
counterparty is not the problem. The barriers are.

## Phase 8 — Capital Allocation

| Budget | Cap per firm | Expected value | Concentration | Reading |
|---|---|---|---|---|
| $1,000 | none | $41 | 1.00 | Budget buys one Apex programme. |
| $1,000 | 60% | $41 | 1.00 | Cap does not bind — budget binds first. |
| $5,000 | none | $11,324 | 1.00 | Three FTMO programmes. |
| $5,000 | 60% | $3,982 | 0.55 | **Diversifying costs $7,342.** |

**Diversification is a purchase, not a free good.** It buys exactly one
thing — independence from a single counterparty — and at a $5,000 budget
it costs 65% of expected value to buy it. Whether that is worth paying
depends on a counterparty probability that Phase 7 says nobody has.

At $1,000 the question does not arise: the budget cannot buy enough
accounts to reach any cap. **The binding constraint at small budgets is
the budget.**

## Phase 9 — Failure Hunting

### What moves the answer (Topstep, ELCE from −$275)

| Perturbation | ELCE |
|---|---|
| +0.10 R edge | +$428 |
| +0.05 R edge | +$84 |
| **base: zero edge** | **−$275** |
| −0.03 R edge | −$493 |
| risk 0.25%/trade | −$630 |
| 12 trades/day at 0.25% | −$669 |
| risk 1.00%/trade | −$837 |

### Which sourced terms the ranking rests on

| Assumption removed | ELCE | Delta |
|---|---|---|
| FTMO fee refund is not real | $3,235 | −$540 |
| Topstep consistency is 50% not 55% | −$289 | −$15 |
| Apex payout count is not capped at 6 | $41 | **$0** |
| Topstep payout caps do not exist | −$275 | **$0** |

**Two of my own claimed model improvements are inert here.** Apex's
six-payout cap never binds because the expected cycle count is 0.27 — the
account dies long before a sixth payout. Topstep's payout caps never bind
at a 3% cycle target because $2,700 is under the $4,000 ceiling. They are
correct additions that happen not to matter in this configuration, and
saying so is more useful than listing them as corrections that did.

**The FTMO refund is not load-bearing.** Removing it costs $540 and leaves
FTMO ranked first by a factor of eighty.

### The largest unsourced lever

None of these firms gates a payout on a profit percentage — they gate on
qualifying days — so the "payout cycle target" is a modelling construct
standing in for a rule that does not exist in that shape.

| Cycle target | Topstep | Apex | FTMO |
|---|---|---|---|
| 1% | −$590 | −$339 | +$2,461 |
| 2% | −$432 | −$125 | +$2,768 |
| 3% | −$275 | +$41 | +$4,466 |
| 5% | −$221 | −$137 | +$3,775 |
| 8% | −$458 | −$376 | +$3,393 |

Every firm has an interior optimum, and **Apex's sign flips with it**.
Apex's +$41 is not a result; it is noise around zero that the choice of an
unsourced parameter happens to place on the positive side. **FTMO's rank
is stable across the whole sweep.**

### What would overturn P400

- **FTMO's terms differing materially from the aggregator account** — the
  entire top rank is unverified.
- **A futures firm offering a static drawdown** would collapse the gap
  between the asset classes immediately.
- **The minimum-winning-days gate having a failure mode**, not just a time
  cost. It is unmodelled and could only reduce every number here.
- **Evidence that intraday-only strategies can carry a +0.05 R edge** —
  that would make Topstep viable and reopen the futures route.
- **Aurum being unable to execute forex/CFD at all**, which would make the
  best-ranked geometry unreachable regardless of its arithmetic.

## Phase 10 — Roadmap Reconstruction

If Aurum started from zero today, in strict order:

1. **Verify FTMO's terms from the primary source.** The top rank rests
   entirely on aggregators. Cost: one hour. It decides everything below.
2. **Confirm Aurum can execute forex/CFD.** The venue that wins on
   geometry *and* permits the edges with the best survival evidence is a
   forex programme. If that is unreachable, the ranking is academic.
3. **Implement `VenueConstraintCheck`** for the chosen firm. The seam has
   existed since M67.
4. **Replicate time-series momentum** on daily data across as many markets
   as can be obtained — not to discover it, to verify Aurum can reproduce
   a documented effect at all. This is the replication-over-novelty rule,
   and Aurum has never once tested itself against a known-positive
   control.
5. **Build the network client.** One integration.
6. **Paper-trade the mechanical rule**, logging every deviation from the
   fixed risk fraction — the behavioural measurement no milestone has been
   able to make.
7. **Run one evaluation, take the first eligible payout**, do not compound.

**What this order changes:** steps 1 and 2 cost two hours and can
invalidate steps 3–7 entirely. Every previous milestone built first.

---

## The seventeen questions

**1. What is currently known?** The barrier geometry of three real
programmes; that futures evaluations run 0.333 barrier ratios against
trailing drawdowns; that Aurum's own search for intraday edges produced
333 DEAD and 0 ACTIVE across six milestones; that this null result matches
the published replication base rate; that sizing advice inverts with
drawdown style.

**2. What is currently unknown?** Whether any firm's published terms match
its actual conduct; every payout denial rate; whether Aurum can execute
forex/CFD; whether a human operator can hold a mechanical rule; the true
pass rates, which no firm publishes.

**3. What assumptions are unsupported?** FTMO's entire term sheet (no
primary source). All counterparty survival and denial figures. The
payout-cycle-target construct, which Phase 9C shows flips Apex's sign. The
i.i.d. trade model, unmeasurable without a live record.

**4. What is the true bottleneck?** **Not edge and not capital — it is the
mismatch between them.** The edges with real survival evidence need
multi-day holds; the accounts Aurum was pursuing forbid them. Aurum has
been solving two halves of a problem whose solutions are incompatible.

**5. Highest-ROI activity?** Reading primary sources before building.
Measured at RE 45.0 against 0.07 for feature discovery.

**6. Highest-ROI research project?** Replicating time-series momentum on
daily multi-market data. It is the best-evidenced effect available and
Aurum has never tested itself against a known-positive control — so a
failure would be diagnostic of Aurum rather than of the market.

**7. Highest-ROI execution project?** `VenueConstraintCheck` plus one
network client. Both small; the seam was built in M67.

**8. Highest-ROI capital acquisition project?** Verifying FTMO's terms
against the primary source, then a single evaluation. One hour, then one
fee.

**9. Which firms have the highest ELCE?** FTMO $100K at +$3,775, then Apex
at +$41 (inside noise, sign unstable), then Topstep at −$275. **With the
caveat that the leader is the least verified entry in the file.**

**10. Which edges have the strongest survival evidence?** Time-series
momentum: 67 markets, four asset classes, positive in every decade since
1880, and the out-of-sample century was assembled *after* publication.
Cross-sectional momentum has more post-publication years but worse crash
behaviour.

**11. What is the minimum viable edge?** Firm-dependent, and that is the
finding: −0.0287 R at FTMO, −0.0013 R at Apex, **+0.0474 R at Topstep**. A
single number is not available, and P350's −0.027 R was FTMO's answer.

**12. What execution capability is missing?** A network client to any real
venue. Everything else exists or is a small implementation against an
existing seam.

**13. How can Aurum increase learning velocity?** Check constraints before
building machinery. Every milestone that falsified an assumption cost
1–2 days; every milestone that built first cost 4–28.

**14. What should stop immediately?** Searching for novel intraday
microstructure edges. Six milestones, zero survivors, and a published base
rate that predicts exactly that.

**15. What should accelerate immediately?** Primary-source verification,
and replication of one documented effect as a self-test.

**16. What should Amir do next?** Open FTMO's own rules page — not a
review site — and verify five numbers: profit targets both phases,
drawdown amount and whether it is static, daily loss limit, profit split,
fee refund. Then answer one question: can Aurum execute forex/CFD? Those
two steps cost two hours and decide the roadmap.

**17. Shortest path to a self-funding Aurum?** Verify FTMO's terms →
confirm forex execution → replicate trend following on daily data →
implement the venue check → one integration → one evaluation → first
payout, uncompounded. The first two steps are reading and can invalidate
the rest.

---

## Verdict

**Capital geometry and edge discovery are one problem, and Aurum has been
solving them as two.**

The futures route Aurum was implicitly heading toward is the worst
available combination: the harshest barriers (0.333 against a trailing
limit), the geometry where four in five funded accounts never pay out, and
a flat-by-close rule that forbids every edge with real survival evidence.
The forex route has better barriers, permits the surviving edges, and
matches the model P350 built without knowing what it was describing.

That is a strong conclusion resting on weak evidence, and the weakness is
concentrated in exactly one place: **no primary source for FTMO was
retrieved.** The next hour of work is not research. It is reading one web
page, and it decides whether this entire milestone stands.

**Reproducibility.** Every number reproduces from
`scripts/research/p400/geometry.py` against registries carrying their own
source URLs and retrieval dates. Path simulation runs in float and
converts to `Decimal` — the disclosed boundary the platform crosses for
research statistics and never for money.
