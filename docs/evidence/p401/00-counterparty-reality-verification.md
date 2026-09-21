# P401 — Counterparty Reality & Capital Acquisition Verification

**Date:** 2026-09-21
**Reproduce:** `apps/core/scripts/research/p401/reality.py`
**Verified registry:** `apps/core/scripts/research/p401/verified.py`
**Raw output:** [`reality.json`](reality.json)
**Predecessors:** [P350](../p350/00-capital-extraction-intelligence.md), [P351](../p351/00-capital-reality-intelligence.md), [P400](../p400/00-capital-geometry-intelligence.md)
**Report:** [The Firm Answers Back](https://claude.ai/artifact/7oZpEybwk414mHnmRuwPdr)

> ## Can capital acquisition be verified, not just modelled?
>
> **Partly. Two firms yielded their rules; one refused every request; and
> for the first time a model in this series was checked against reality
> rather than against itself.**
>
> Topstep publishes its own outcome statistics. That is the only external
> check any milestone from P350 onward has ever had, and it changes what
> can be claimed.
>
> | Topstep disclosed, Jan–Dec 2025 | Model, zero edge |
> |---|---|
> | **16.8%** of Combines completed | range **0.154 – 0.226** across sizings |
> | 51.8% of participants reached Funded at least once | not comparable (people retry) |
> | 33.3% of Funded participants took a payout | not comparable (spans cycles) |
>
> **The disclosed pass rate sits inside the zero-edge range.** Topstep's
> participant population, in aggregate, performs consistently with having
> no edge at all. That is not proof they have none — one disclosed number
> cannot separate "they size larger than modelled" from "they have a small
> negative edge" — but across the whole plausible sizing grid there is no
> evidence of a positive one.
>
> ## Reading the page changed the answer
>
> P400 modelled Topstep's trailing drawdown as intraday and unbounded.
> Both are wrong, and the firm says so plainly:
>
> > "The MLL is a trailing limit. It rises as your **end-of-day** balance
> > grows, but never moves down." … "Once it reaches your **starting
> > balance, it locks permanently**."
>
> | Model | Pass probability |
> |---|---|
> | P400: intraday trail, unbounded | 0.1673 |
> | + end-of-day trail (verified) | 0.1996 |
> | + lock at breakeven (verified) | **0.2261** |
>
> Both corrections make the account *easier*, and together they move
> Topstep's ELCE from **−$275 to +$150**. P400's headline — that the
> futures route is structurally worse — survives, but the specific number
> it rested on was wrong by six points of pass probability.
>
> ## What "verified" cost
>
> | Firm | Parameters verified | Priceable? |
> |---|---|---|
> | FTMO 100K | 8 of 10 (80%) | **No** |
> | Topstep 100K | 10 of 13 (77%) | **No** |
> | Apex 100K | **0 of 6 (0%)** | **No** |
>
> **Not one firm can be priced from verified inputs alone.** The gate in
> `geometry.verification` refuses all three by name. Every ELCE figure in
> this document is therefore an *illustration*, not a valuation — though
> the unverified inputs are prices rather than barriers, so the pass
> probabilities stand and the dollar column does not.

---

## Phase 1 — Counterparty Universe

Scoped deliberately to the three firms P400 ranked, rather than a broad
registry that could not be verified. A wider universe of unverified names
would have looked like progress and added nothing.

| Firm | Instrument | Model | Fee structure | Years operating |
|---|---|---|---|---|
| Topstep | CME futures | Evaluation → Express Funded → Live Funded | Monthly subscription + activation | ~13 (ASSUMED) |
| FTMO | Forex / CFD | 2-Step evaluation → FTMO Account | One-time, refunded on 2-Step pass | ~11 (ASSUMED) |
| Apex | CME futures | Evaluation → Performance Account | Monthly, heavily discounted | ~5 (ASSUMED) |

Jurisdiction, ownership structure and regulatory status were **not
verified for any firm** and are therefore omitted rather than guessed.
That is a gap, and it is the honest state of the registry.

## Phase 2 — Rule Verification Registry

Every VERIFIED parameter in `verified.py` carries a URL on the firm's own
domain, a retrieval date, and the quoted rule text. `PrimarySource`
refuses to construct without all three, and rejects a URL that is not on
the firm's domain — a review site restating a rule is not a primary
source, however accurate it happens to be.

**Verified for Topstep:** profit target, maximum loss limit, end-of-day
trailing, lock at starting balance, daily loss limit (optional and not a
violation), both consistency caps, profit split, minimum winning days,
and the flat-by-3:10pm rule.

**Unverified for Topstep:** monthly fee, activation fee, minimum trading
days. The help centre does not carry pricing.

**Verified for FTMO:** both phase targets, the static 10% maximum loss,
the 5% daily loss, the **four-day minimum** (P400 modelled zero), the fee
refund on 2-Step, the 80% split, and the 14-day payout interval.

**Unverified for FTMO:** the fee itself, and whether the funded account
carries a best-day rule. The 1-Step has a 50% rule; whether the 2-Step
account does was not established.

**Apex: nothing.** `apextraderfunding.com` and
`support.apextraderfunding.com` returned HTTP 403 to every request. This
is an **absence of evidence, not evidence of absence** — Apex publishes
documentation; it could not be read from here.

### Where secondary sources disagreed

Two aggregators gave different Maximum Loss Limits for the Topstep 100K:
$3,000 and $4,000. The primary page resolved it at **$3,000**, which is
what P400 happened to use. The point is not that P400 was lucky; it is
that nothing in P400 could have told you which number was right.

## Phase 3 — Payout Evidence

| Firm | Grade | Basis |
|---|---|---|
| FTMO | **STRONG** | Payout totals attested by a named independent auditor (Mazars, formerly PKF Apogeo). The attestation itself was not retrieved here, so this grade rests on secondary reporting that it exists. |
| Topstep | **MODERATE** | Publishes per-period outcome statistics specific enough to test a model against. Its "$1B+ paid" headline is unaudited and rates WEAK on its own; the disclosure is what earns MODERATE. |
| Apex | **NONE** | No attestation and no disclosure located; primary documentation unreachable. |

**A headline total is WEAK however large it is.** An unauditable number is
not stronger for having more digits. What separates Topstep from the
marketing tier is not the size of its claim but that it published a
*rate* — something a model can contradict.

## Phase 4 — Counterparty Hazard

Unchanged from P351 and P400, and still entirely **ASSUMED**: no firm
publishes a denial rate, and no independent solvency data was located for
any of them. The survival priors (0.93 / 0.94 / 0.90) are P351's
trade-press figure adjusted by tenure, which is a judgement.

P351's structural finding stands and is reinforced: the payout horizon is
weeks, so an annual hazard barely compounds. Counterparty failure is not
the binding risk. **The binding risk is that Aurum cannot verify the
counterparty at all** — which is a different problem and has a different
remedy.

## Phase 5 — Economic Sustainability

Not verified, and stated as such. No firm published revenue composition,
and inferring it from fee schedules would be speculation of exactly the
kind this milestone exists to remove.

What *can* be said from verified rules: Topstep charges a recurring
subscription plus an activation fee and pays 90%; FTMO charges once,
refunds it on a 2-Step pass, and pays 80%. A programme that refunds its
fee must earn from something other than the fee — most plausibly the
spread on the simulated fill or the failure rate itself — and which of
those it is was **not established**.

## Phase 6 — Verified ELCE (illustration)

The gate refused all three firms before this table was produced:

> REFUSED — Topstep 100K: cannot price from unverified inputs — monthly_fee,
> activation_fee, min_trading_days.
> REFUSED — FTMO 100K: cannot price from unverified inputs — fee,
> funded_consistency_cap.
> REFUSED — Apex 100K: cannot price from unverified inputs — [all six].

| Firm | Combined pass | Attempts | Fee | Cycles | ELCE |
|---|---|---|---|---|---|
| FTMO 100K | 0.2481 | 4.03 | $1,637 | 1.517 | **+$3,824** |
| Topstep 100K | 0.2261 | 4.42 | $587 | 0.303 | **+$150** |

Apex is absent because it cannot be priced at all.

**Topstep crosses into positive territory** once its real drawdown rules
are modelled (P400: −$275). FTMO is essentially unchanged (P400: +$3,775),
because its terms were already close to right — P400 guessed that one
well.

## Phase 6B — The External Check

The only place in this series where reality gets to answer back.

| Risk/trade | Trades/day | Daily risk | Zero-edge pass |
|---|---|---|---|
| 0.25% | 3 | 0.75% | 0.1852 |
| 0.50% | 3 | 1.50% | 0.2261 |
| 0.75% | 3 | 2.25% | 0.1925 |
| 1.00% | 3 | 3.00% | 0.1998 |
| 1.50% | 3 | 4.50% | 0.1707 |
| 2.00% | 3 | 6.00% | 0.1712 |
| 0.50% | 1 | 0.50% | 0.2031 |
| 0.50% | 6 | 3.00% | 0.2112 |
| 0.50% | 12 | 6.00% | 0.1829 |
| 1.00% | 6 | 6.00% | 0.1541 |

**Disclosed: 16.8%. Modelled range: 0.154 – 0.226.** The disclosure sits
inside the range, near its lower half.

**What this does and does not establish.** It does not prove Topstep's
traders have no edge. The model has two free parameters a single disclosed
rate cannot separate — position size and per-trade edge — and 16.8% is
reproduced either by a zero-edge trader sizing at 1.5–6% daily risk, or by
a trader at −0.04R sizing conservatively. What it *does* establish is a
bound: across the entire plausible sizing grid, the population's aggregate
outcome is **at or below** what a disciplined trader with no edge would
achieve. There is no room in the disclosed number for a population edge.

**It also nearly caught me out.** P400's wrong model predicted 0.1673
against a disclosed 0.168 — a near-perfect match produced by the wrong
rules. Had I checked the disclosure before verifying the rules, I would
have declared the model validated and shipped two errors that happened to
cancel.

## Phase 7 — Edge Compatibility Matrix

Two independent gates: a rule about *when* you may hold, and a fact about
*what* you may hold. P400 checked only the first, which made every edge
look available at FTMO.

| Edge | Needs | Topstep | FTMO |
|---|---|---|---|
| Time-series momentum / trend | overnight, macro | **No** | **Yes** |
| Carry | overnight, macro | **No** | **Yes** |
| Cross-sectional momentum | overnight, equities | No | No |
| Volatility risk premium | overnight, options | No | No |
| Systematic futures | overnight, futures | No | No |
| Options-based carry | overnight, options | No | No |
| Opening range breakout | intraday | Yes | Yes |
| Short-term momentum | intraday | Yes | Yes |
| Intraday mean reversion | intraday | Yes | Yes |
| Intraday volatility | intraday | Yes | Yes |

**Topstep forbids 6 of 10. Neither venue can host 4 of 10.** The two
effects with the strongest survival evidence — trend following and carry —
are available on **FTMO only**, and only because it permits overnight
holds in macro instruments.

The four neither venue can host are the ones needing listed options or a
single-name equity cross-section. **Aurum's own options-flow data, the one
dataset it holds that touches a surviving edge, has no venue here to trade
it on.**

## Phase 8 — Execution Readiness

Re-verified against the current tree. The answer to "could Aurum place a
live trade tomorrow?" is **no**, and the gap is unchanged since M67.

| Capability | State |
|---|---|
| Simulated broker, ledger, positions, fills | Exists — `paper/` |
| Risk evaluation, drawdown enforcement | Exists — `risk/evaluator.py` |
| Venue constraint extension point | Exists — `risk/venue.py`, Protocol-typed, **zero implementations** |
| Trailing drawdown simulation | **Now exists** — `capital.challenge`, including end-of-day and lock semantics |
| Consistency-rule simulation | **Now exists** — `capital.challenge` |
| Position sizing | Exists — `risk/sizing.py` |
| **Network client to any venue** | **Does not exist. Zero outbound broker calls anywhere.** |
| Live monitoring, recovery | Does not exist |

P401 adds the trailing and consistency mechanics to the verified-rule
column. The missing piece is still one integration and one
`VenueConstraintCheck`.

## Phase 9 — Reality Stress Test

| Perturbation | Firm | ELCE |
|---|---|---|
| FTMO base (verified rules) | FTMO | +$3,824 |
| FTMO funded carries a 50% best-day rule | FTMO | +$3,715 |
| FTMO fee refund is not honoured | FTMO | +$3,284 |
| FTMO fee is 2× the aggregator figure | FTMO | +$2,188 |
| Topstep base (verified rules) | Topstep | +$150 |
| Topstep at −0.03 R net edge | Topstep | −$102 |
| Topstep fee is 2× the aggregator figure | Topstep | −$288 |

**FTMO's rank survives every perturbation tested**, including all three of
its unverified inputs failing simultaneously in the worst direction.
Topstep's small positive does not survive either a mild negative edge or a
fee twice the assumed one.

### What would destroy the thesis

- **FTMO's fee being materially higher than $540**, or the refund not
  applying to the account type Aurum would open. Both are UNVERIFIED and
  both are load-bearing for the dollar figure, though not for the rank.
- **Aurum being unable to execute forex/CFD.** The only venue that hosts
  the surviving edges is the one Aurum has never connected to.
- **A verified Topstep pass rate materially below 15%** would put the
  disclosed figure beneath the whole zero-edge range and establish a real
  behavioural deficit, which the barrier model does not contain.
- **The minimum-winning-days payout gate having a failure mode** rather
  than only a time cost. Unmodelled for both firms; it can only reduce.
- **Apex's real terms** being better than either — unknowable from here,
  and the reason its absence is a gap rather than a verdict.

## Phase 10 — Capital Acquisition Roadmap

| # | Step | Cost | Evidence level | Expected value | Risk |
|---|---|---|---|---|---|
| 1 | Retrieve FTMO's fee and funded-account rules from its own site | ~1 hour | Closes 2 of 2 remaining FTMO gaps | Makes FTMO priceable rather than illustrative | None |
| 2 | Confirm Aurum can execute forex/CFD | ~1 hour | Unknown today | Decides whether steps 3–7 exist at all | Discovery that it cannot |
| 3 | Replicate trend following on daily macro data | ~1 week | Known-positive control; never attempted | Diagnostic of Aurum, not of the market | Failure indicts the pipeline |
| 4 | Implement `VenueConstraintCheck` for FTMO | ~2 days | Seam exists since M67 | Enforces verified rules in code | Low |
| 5 | Paper-trade the mechanical rule | ~2 weeks | Produces the behavioural measurement no milestone could make | The one input every model has had to assume | Reveals adherence gap |
| 6 | Build the network client | ~1 week | Nothing exists today | Enables everything downstream | Integration risk |
| 7 | One evaluation, first payout taken uncompounded | $540 | Illustrated at +$3,824 | First real datum on the counterparty | Total loss of fee |

Steps 1 and 2 cost two hours and gate the other five. Step 3 is the first
time Aurum would test itself against an effect known to exist.

---

## The eighteen questions

**1. Which firms are actually trustworthy?** On evidence retrieved: FTMO
has independently attested payout totals and is the only one that does.
Topstep publishes checkable outcome statistics, which is the next best
thing. Neither has been transacted with, so "trustworthy" is stronger than
the evidence supports for either.

**2. Which should be avoided entirely?** None on evidence — but **Apex
cannot currently be assessed at all**, and a counterparty whose terms you
cannot read is not a counterparty you can price.

**3. Strongest payout evidence?** FTMO (independent attestation).

**4. Strongest economics?** Unknown. No firm published revenue
composition, and inferring it would be speculation.

**5. Highest Expected Lifetime Value?** FTMO, illustrated at +$3,824,
robust to every perturbation tested. Topstep +$150, not robust.

**6. Most compatible with persistent edges?** FTMO, and narrowly: it hosts
trend and carry; it cannot host the options or equity cross-section
strategies. Topstep hosts none of the six overnight edges.

**7. True counterparty risk?** Unquantified, and P351's structural point
holds — the payout horizon is short enough that annual hazard barely
compounds. The real exposure is unverifiability, not insolvency.

**8. What was wrong in P350/P351/P400?**
- P400 modelled Topstep's trail as intraday and unbounded; it is
  end-of-day and locks at breakeven. Worth six points of pass probability
  and the sign of Topstep's ELCE.
- P400 modelled FTMO with no minimum trading days; there are four.
- P400's FTMO column in the compatibility matrix was a tautology in my own
  code, making every edge look available there.
- P351's consistency-rule dominance was an artifact of an assumed 20–30%
  band; verified caps are 40–55%.
- P350's assumed 8%/10% geometry described FTMO, not the futures firms.

**9. What remains unknown?** Every firm's jurisdiction, ownership and
regulatory status. Every denial rate. Every revenue model. Apex entirely.
FTMO's fee and funded-stage consistency rule. Whether any real trader can
hold a mechanical rule.

**10. Highest-EV path to a first payout?** Verify FTMO's two open
parameters, confirm forex execution, then one 2-Step evaluation.

**11. To repeatable payouts?** The same account, payouts taken every 14
days and **not compounded** — compounding converts a short counterparty
exposure into a long one for no change in expectancy.

**12. Optimal portfolio structure?** One firm until a second is verified.
P400 measured diversification as costing 65% of expected value at a $5,000
budget; buying that with an unverifiable counterparty is not a hedge.

**13. Can Aurum execute live?** **No.** Zero outbound broker calls exist.

**14. Biggest bottleneck now?** Execution. Verification was the bottleneck
when P401 began; two hours of reading would close what remains of it. The
network client is weeks and nothing has started.

**15. What should Amir do next?** Open FTMO's pricing page and its funded-
account rules, and write down two numbers: the 2-Step $100K fee, and
whether the funded account carries a best-day rule. Then establish whether
Aurum can reach a forex/CFD venue at all.

**16. What should Aurum stop researching?** Novel intraday
microstructure. Six milestones, zero survivors, and the venue analysis now
shows the intraday-compatible edge families are also the ones with the
weakest survival evidence.

**17. What should Aurum accelerate?** The network client, and a
replication of trend following as a known-positive control.

**18. Shortest verified path to a self-funding Aurum?** Two hours of
reading → confirm forex execution → replicate one documented effect →
venue check → one integration → one evaluation → uncompounded payouts.
Nothing before the integration costs more than a week.

---

## Verdict

**Capital acquisition is verifiable in principle and was only partly
verified in practice.** Two of three firms yielded their rules to a
machine; the third refused. Not one firm could be priced from verified
inputs alone, and the gate says so by name rather than in a footnote.

The most valuable thing found was not a rule but a **method**: Topstep
publishes outcome statistics, and comparing a model against them caught
what internal consistency could not. It also demonstrated the failure mode
directly — P400's wrong model reproduced the disclosed figure almost
exactly, and would have been declared validated had the rules not been
checked first.

**Reproducibility.** Every figure reproduces from
`scripts/research/p401/reality.py`. Path simulation runs in float and
converts to `Decimal` — the disclosed boundary this platform crosses for
research statistics and never for money. P400's published numbers are
unchanged: the new drawdown flags default off, so that milestone
reproduces byte-identically.
