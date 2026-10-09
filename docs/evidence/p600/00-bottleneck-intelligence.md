# P600 — Bottleneck Intelligence

**Date:** 2026-09-22
**Reproduce:** `apps/core/scripts/research/p600/bottleneck.py`, `waste.py`
**Raw output:** [`bottleneck.json`](bottleneck.json), [`waste.json`](waste.json)
**Report:** [Absence or Blindness](https://claude.ai/artifact/6baR1yu7KFZ1nfG5gqntZy)
**Predecessors:** [M105](../m105/00-edge-census.md), [P400](../p400/00-capital-geometry-intelligence.md), [P401](../p401/00-counterparty-reality-verification.md), [P500](../p500/00-edge-or-die.md)

> ## What is the single largest bottleneck?
>
> **Aurum cannot tell the difference between "there is no edge in this
> data" and "the test is too weak to see one." Every action downstream
> depends on which is true, and nothing in the repository separates them.**
> `MEASURED`
>
> This is not the same claim P500 made, and measuring it falsified two of
> P500's own statements.
>
> **P500 said every test Aurum ran was "arithmetically incapable" of
> finding an edge. Only one was.** Recomputing each study's empirical
> p-floor against its own significance bar:
>
> | Study | Rotations | p floor | Its bar | Gate reachable? |
> |---|---|---|---|---|
> | M105 | 100 | 0.00990 | 0.000345 | **NO — 28.7× out of reach** |
> | M107 | 800 | 0.00125 | 0.00208 | yes |
> | M109 | 1,079 | 0.00093 | 0.05 | yes |
> | P500 | 2,000 | 0.00050 | 0.05 | yes |
>
> **Three of the four could have confirmed and did not.** M105's failure
> was arithmetic; the others' was power against a small effect. Those are
> different diseases with different cures, and P500 merged them.
>
> **The quantity that actually governs everything: 0.155.** `MEASURED`
>
> P500 measured a minimum detectable effect of 7.9%/yr at 80% power and an
> observed excess of 2.0%/yr. Those two numbers fix the implied power of
> the test against the effect it was looking for:
>
> **If time-series momentum is real and exactly as documented, rerunning
> Aurum's own test on its own data confirms it 15.5% of the time.** The
> other 84.5% of the time it returns a null that means nothing.
>
> That single number bounds every further search on this data, and it is
> why more research is not the answer.
>
> ## The one experiment worth running
>
> **Plant a synthetic 2%/yr effect in the real price series and see whether
> the existing pipeline finds it.**
>
> It is the only remaining uncertainty whose answer changes an action:
>
> * Pipeline **finds** the planted effect → the instrument works at the
>   relevant scale → the null on real data becomes evidence of absence →
>   **stop deploying TSMOM, it is not there.**
> * Pipeline **misses** it → confirmed blind → **stop searching this data
>   entirely**, and every null in the repository is uninformative rather
>   than negative.
>
> No new data, no new infrastructure, no broker, roughly 40 lines built on
> `tsmom.py`'s existing harness. It is a calibration of the instrument, so
> it carries no multiplicity tax and no forking path.

---

## Phase 0 — State of the evidence

Grades are the brief's: `MEASURED` (this repository computed it),
`VERIFIED` (a primary source states it), `ASSUMED`, `INVALIDATED`,
`INCONCLUSIVE`. Every row cites the document that established it.

### What we actually know

| Finding | Grade | Source |
|---|---|---|
| The vendor serves OHLC(V) only — trades, ticks, quotes, depth, book all return HTTP 404 | `MEASURED` | M103 |
| Every vendor endpoint silently caps at 5,000 rows | `MEASURED` | M107 |
| 527,818,234 rows of non-price data are reachable; 17 of 21 sources were never referenced by any code | `MEASURED` | M106 |
| 211,829 ternary forecasts across 102 producer cells → **0 cells ACTIVE** | `MEASURED` | M102 |
| 145 candidate edges across 8 families → **0 SUPPORTED** | `MEASURED` | M105 |
| Macro surprises carry no measurable information about 5-day returns (p = 0.68, 0.61, 0.18) | `MEASURED` | M107 |
| Information does not lead anywhere — all 10 pre-registered pairs return best lag exactly 0 minutes | `MEASURED` | M108 |
| Volatility does not explain information persistence (Spearman +0.229, p = 0.434, sign opposite to hypothesis) | `MEASURED` | M109 |
| Insider filings cannot be dated without leaking — median lag 1,499 days against a 2-day statutory requirement | `MEASURED` | M107 |
| Minimum viable edge: −0.0287 R at FTMO, −0.0013 R at Apex, **+0.0474 R at Topstep** | `MEASURED` | P400 |
| Topstep: 16.8% of evaluations passed, 33.3% of funded took a payout, 2025 | `VERIFIED` | P401 |
| FTMO 100K: 10% target / 10% total drawdown / 5% daily / no time limit / 80% split | `VERIFIED` | P401 |
| Topstep's trailing limit is end-of-day and locks at the starting balance | `VERIFIED` | P401 |
| OANDA's LIVE and PRACTICE endpoints are byte-identical — nothing on the wire says which you reached | `MEASURED` | P404 |
| TSMOM on 13 instruments, 2,567 non-overlapping blocks: p = 0.2309, NOT SUPPORTED | `MEASURED` | P500 |
| Effective independent breadth: 9.2 of 13 held, 14.8 of 26 reachable | `MEASURED` | P500 |
| **Implied power of Aurum's own test against a 2%/yr effect: 0.155** | `MEASURED` | **P600** |
| **56.7% of source is unreachable; 166,527 lines of dead weight** | `MEASURED` | **P600** |

### What we only think we know

| Belief | Grade | Why it is not better than this |
|---|---|---|
| Time-series momentum exists and is tradable | `ASSUMED` | Documented externally; **never verified on Aurum's data**, and the test that tried had 15.5% power |
| Round-trip cost is below the 0.027 R break-even | `ASSUMED` | P350 computed the threshold; no broker has ever quoted Aurum a real fill |
| An edge exists in this data at all | `INCONCLUSIVE` | The central finding — no test run can discriminate this |
| Apex's rules are as P400 modelled | `ASSUMED` | `apextraderfunding.com` returned HTTP 403 to every request (P401) |
| The breadth ladder's pooled-mean scaling holds | `ASSUMED` | P500 disclosed this as its weakest assumption; the planted-effect test would measure it |

### What has already been disproven

| Claim | Grade | Disproven by |
|---|---|---|
| "Capital-first: acquire funded accounts, edge is optional" | `INVALIDATED` | P400 — true only against FTMO-shaped geometry; Topstep needs +0.047 R |
| "Aurum ran out of information" (M105's recommendation) | `INVALIDATED` | M106 — 527M rows were already reachable |
| Information leads from one market to another | `INVALIDATED` | M108 — zero leading relationships across 10 pairs |
| Volatility governs information decay | `INVALIDATED` | M109 — a negative **with** power, not a ceiling |
| Six parametric "discoveries" in the causal engine | `INVALIDATED` | M104 — artifacts of the test, caught by its own apparatus |
| Intraday momentum / mean reversion / regime switching | `INVALIDATED` | M105 — all DEAD |
| **"Every test Aurum has run was arithmetically incapable of finding an edge"** | `INVALIDATED` | **P600 — true of M105 only; M107, M109 and P500 all had reachable gates** |
| **P500's "90-day" pass probabilities** | `INVALIDATED` | **P600 — they are 180-day figures; see Phase 2** |

## Phase 1 — The bottleneck tree

Probability is given only where evidence discriminates. Where it does not,
the row says so rather than inventing a number.

| # | Candidate | P(dominant) | Evidence for | Evidence against |
|---|---|---|---|---|
| A | No edge exists in this data | **not separable from I** | 145 candidates, 0 supported (M105); 0 of 102 cells active (M102) | Every test that looked was underpowered against a realistic effect |
| B | Edge exists, evidence weak | folded into I | — | "Weak evidence" and "weak test" are the same observation here |
| C | Edge exists but too small | **not separable from I** | Observed excess 2.0%/yr vs MDE 7.9%/yr (P500) | Cannot be distinguished from absence at this power |
| D | Cannot survive costs | **low** | P350: break-even at 0.027 R | Never measured against a real broker fill — genuine open unknown |
| E | Cannot survive prop rules | **~0** | Topstep's 3:10pm flat rule kills overnight families | P401 verified FTMO's rules permit TSMOM; the constraint is not binding there |
| F | Lacks capital | **low** | — | **Corrected by P700.** The fee is ~$540, UNVERIFIED as to amount and refunded with the first Reward withdrawal. The original entry here read `phases[0].fee`, a deliberate zero |
| G | Lacks execution | **~0** | `execution` module is unreachable today (P600) | P404 exchanged real packets; the gap is an account token, ~15 min |
| H | Lacks discipline | **~0** | — | Nothing is deployed; there is no behaviour to be undisciplined about |
| I | Insufficient statistical power | **dominant** | Implied power 0.155 (P600); MDE 7.9%/yr vs 2.0%/yr effect (P500) | M107, M109 had reachable gates and still found nothing |
| **K** | **Cannot discriminate A from I** | **the actual bottleneck** | **No test in the repository separates them, and every action depends on which holds** | — |

**K is added by this milestone.** It is not a tenth alternative alongside
A–J; it is the observation that A, C and I cannot be told apart, which is
strictly worse than any one of them being true. If A were known, the right
action is to stop. If I were known, the right action is to acquire breadth
or deploy on external evidence. Not knowing which means no action is
justified — and that is the state Aurum has been in for every milestone
since M102.

## Phase 2 — Value of information

An uncertainty is worth something only if resolving it changes an action.
Computed by evaluating the action under each possible answer.

| Rank | Uncertainty | Changes an action? | Why |
|---|---|---|---|
| **1** | **Can the pipeline detect a planted 2%/yr effect?** | **YES** | The only thing that separates A from I. Both answers redirect the programme |
| **2** | What is the true round-trip cost at a real broker? | **YES** | Above 0.027 R makes deployment negative-EV regardless of edge (P350) |
| 3 | Does TSMOM survive on 26 symbols? | no | Power there is still only **0.20** — both outcomes leave the same action |
| 4 | Does TSMOM survive prop-firm rules? | no | Already answered for FTMO by P401 + P500 |
| 5 | Can Aurum place a real order? | no | P404 answered it; gates nothing until there is something to trade |
| 6 | Would more rotations rescue M105? | no | Fixes the floor; M105's observed z-scores are nowhere near its bar |

### Two corrections to P500, found by recomputation

**P500's pass probabilities are 180-day figures labelled 90-day.**
FTMO's challenge has no time limit (`max_days=None`, verified in P401), so
the 90 days comes from the question and how two sequential phases share it
has to be stated. P500 gave *each* phase the full 90 days. Recomputed:

| Net edge | P500 published as "90-day" | Actually (180d) | Corrected 90-day | Overstated by |
|---|---|---|---|---|
| zero | 0.2031 | 0.2050 | **0.1686** | +0.0345 |
| ~2%/yr | 0.2780 | 0.2791 | **0.2331** | +0.0449 |
| ~5%/yr | 0.4113 | 0.4122 | **0.3513** | +0.0600 |
| ~20%/yr | 0.9260 | 0.9260 | **0.9066** | +0.0194 |

P500's figures match the per-phase reading to within 0.0019 — Monte Carlo
noise — which is what establishes the diagnosis rather than merely
suggesting it. The corrected 90-day column splits the window at phase one's
median days-to-pass.

**P500's qualitative conclusion survives.** The documented edge is worth
+0.065 at 90 days and +0.074 at 180. Under 8 points either way, so "edge
barely moves a quarter" holds; the base rate it was measured against did
not.

## Phase 3 — The single most important question

> **Can Aurum's pipeline detect an effect of the size it is looking for,
> when one is known to be present?**

**Quantitative justification.** Every other candidate question has been
computed above to leave the action unchanged. This one does not, and the
asymmetry is large:

* Cost of running it: one script, no new data, no new dependency.
* Value if the pipeline **passes**: every null in the repository converts
  from uninformative to informative. M102's 0-of-102, M105's 0-of-145 and
  P500's p = 0.2309 become evidence of absence. The correct action becomes
  *stop*, which saves the entire remaining research budget.
* Value if the pipeline **fails**: confirms that 15.5% implied power is
  real rather than an artifact of the pooled-mean approximation P500
  flagged as its weakest assumption. The correct action becomes *acquire
  breadth or deploy on external evidence only*, and no further search on
  this data is ever justified.

**There is no outcome in which the result does not redirect the
programme.** No other open question in the repository has that property.

## Phase 4 — The minimum test, designed not built

**Hypothesis.** If a time-series momentum effect of +2.0%/yr above drift is
present in the data, `tsmom.py`'s existing harness detects it at p ≤ 0.05
one-sided.

**Data required.** None beyond what is already cached — the same 13
instruments and 2,567 non-overlapping blocks P500 used.

**Method.** For each instrument, add a deterministic drift of
+2.0%/yr × (the true TSMOM signal at that bar) to the forward return, then
run the unmodified rotation test. The planting uses the same seeded LCG the
repository already uses, so the whole thing re-runs byte-identically.

**Sample and power.** Fixed by the existing data; that is the point. The
test measures what power that sample actually delivers rather than
assuming it.

**Success criteria.** Planted effect recovered at p ≤ 0.05 in ≥ 80% of
independent plantings. Run ≥ 20 plantings at distinct seeds to estimate the
detection rate with a standard error near 0.09.

**Failure criteria.** Detection rate materially below 0.80 — and the
measured rate is then the honest power figure, replacing P500's analytic
0.155.

**Expected outcome, stated in advance.** P500's arithmetic predicts a
detection rate near **0.155**. A measured rate close to that confirms the
analytic model. A materially higher rate would falsify the breadth ladder
and mean the data is more informative than P500 concluded. Both are useful;
that is the property being bought.

**Negative control, required.** Run the identical procedure with a planted
effect of **zero**. The detection rate there must land near α = 0.05. If it
does not, the harness has a false-positive problem and every prior null is
suspect for the opposite reason.

## Phase 5 — Waste audit

Measured from git and from the static import audit, not estimated.
**Elapsed hours are wall-clock between commits — an upper bound that
includes every gap and every night — and are not a measurement of effort.**

| Milestone | Elapsed h (bound) | Source + | Doc lines | Module reachable today | Cited later |
|---|---|---|---|---|---|
| M101 | 1.7 | 3,696 | 183 | yes | 1 |
| M102 | 0.1 | 0 | 226 | yes | 5 |
| M103 | 0.0 | 2,229 | 138 | yes | 4 |
| M104 | 9.0 | 2,243 | 302 | yes | 6 |
| M105 | 5.2 | 939 | 267 | n/a | 6 |
| M106 | 6.1 | 1,523 | 441 | n/a | 1 |
| M107 | 0.7 | 2,820 | 232 | n/a | 2 |
| M108 | 5.3 | 4,627 | 349 | n/a | 3 |
| M109 | 96.4 | 3,638 | 364 | n/a | 2 |
| P350 | 10.2 | 2,071 | 313 | yes | 7 |
| P351 | 0.0 | 749 | 343 | yes | 6 |
| P400 | 11.0 | 2,451 | 473 | yes | 5 |
| P401 | 12.9 | 1,313 | 415 | yes | 4 |
| **P402** | 2.5 | 1,865 | 472 | **NO** | 2 |
| **P403** | 2.9 | 397 | 386 | **NO** | 1 |
| **P404** | 1.5 | 1,046 | 313 | **NO** | 0 |
| P500 | 4.1 | 605 | 321 | n/a | 0 |
| **Total** | **169.6** | **32,212** | **5,538** | | |

**The largest single waste item is not a milestone — it is the inheritance.**

```
modules                     21/60 reachable
source reachable              56,809  (43.3%)
source UNREACHABLE            74,251  (56.7%)
tests guarding dead code      92,276  (7,020 test functions)
total dead weight            166,527 lines
```

**166,527 lines that nothing can call, guarded by 7,020 tests that run on
every commit.**

M104 measured this a week ago at 72,439 unreachable lines (60.0%, 14 of 52
modules). It is 74,251 now (56.7%, 21 of 60). **The percentage fell only
because the reachable half grew — the dead half grew too, by 1,812 lines.**
That is exactly the size of `aurum_core.execution`, which P402–P404 added
and nothing calls.

**Research that produced reports but no action.** The execution line —
P402, P403, P404 — produced 3,308 source lines and 1,171 documentation
lines, and `aurum_core.execution` **is in the unreachable set today.**
P404 is cited by nothing. The work is correct and was well-executed; it
answered a question that was never the bottleneck, which is the definition
this audit uses.

**Research that reduced uncertainty most per hour.** M103 (what the vendor
actually serves, 0.0 h elapsed, cited 4×), M106 (17 unused sources, cited
1× but invalidated M105's central recommendation), P401 (primary-source
verification, cited 4×), P350/P351 (cited 7× and 6×).

**Caveats, stated rather than hidden.** M100 is absent because no commit
subject names it — its evidence landed under a `feat(forecast)` subject, so
the matcher cannot attribute it. M109's 96.4 h is a four-day calendar gap,
not four days of work. P500's zero citations are trivially true: nothing
followed it until this document.

## Phase 6 — Capital reality check

**If Aurum stopped all research today and traded only externally documented
effects, would expected capital growth be higher or lower than continuing
edge research?**

**Higher — but for an uncomfortable reason: the two actions are the same
action, and research costs the window.** `MEASURED`

| | 90-day pass probability |
|---|---|
| Deploy the documented effect now | **0.2331** |
| Research first, then deploy — search confirms (p = 0.155) | 0.2331 |
| Research first, then deploy — search returns a null (p = 0.845) | 0.2331 |

The figure does not move because **the action does not change on either
outcome.** A confirmation would not alter what gets deployed. A null from a
test with 15.5% power is not evidence of absence, so it would not either.
Research consumes the 90 days and returns nothing that redirects anything.

Two facts make this sharper than it looks:

* ~~**The FTMO 100K challenge fee, as verified in P401, is $0.** The capital
  barrier that the whole prop-firm thesis was built around does not exist
  at this counterparty.~~
  **WITHDRAWN BY P700 (2026-09-23).** Both sentences are wrong. This
  milestone read `ftmo_verified().phases[0].fee`, which P401 sets to zero
  *by design* so that a two-phase programme is not charged twice; the same
  record carries `FeeSchedule(kind="ONE_TIME", amount=540,
  refunded_on_pass=True)` and lists "fee is UNVERIFIED (price page not
  retrieved)" in its own `unmodelled` tuple. The fee is an aggregator
  figure of about 540 units, graded UNVERIFIED, and refunded with the
  first Reward withdrawal on the 2-Step — a conditional deposit, not an
  absent barrier. P700 re-priced the decision against the **breakeven
  fee** rather than any point figure and found it to be 719 at the joint
  optimum over sizing and payout target; see
  `docs/evidence/p700/00-capital-acquisition-reset.md`.
* **The documented edge is worth +0.065 on a 90-day pass probability of
  0.1686.** Most of the outcome is variance and geometry, both already
  measured.

**This is not an argument that research is worthless.** It is an argument
that *this* research, on *this* data, at *this* power, cannot pay for the
window it consumes. The planted-effect test is the exception precisely
because it costs no window.

## Phase 7 — Final verdict

**1. What is Aurum's dominant bottleneck?**

Aurum cannot distinguish "no edge exists in this data" from "the test
cannot see one." Every downstream action depends on which is true, and no
measurement in the repository separates them.

**2. How confident are you?**

The bottleneck statement is `MEASURED` — it follows from the implied power
of 0.155, which is arithmetic on two figures P500 measured. What remains
genuinely uncertain is which of A or I is actually true, and that is the
point rather than a hedge.

The confidence is *lower* than P500's was, and deliberately so. P500 said
power was the whole problem. Measuring each study's gate showed three of
four were reachable, so "underpowered" cannot be the complete explanation.

**3. What evidence supports it?**

Implied power 0.155 against the effect being sought (P600). MDE 7.9%/yr
against an observed excess of 2.0%/yr (P500). Effective breadth 9.2 of 13
instruments (P500). 0 of 102 producer cells active (M102). 0 of 145
candidates supported (M105).

**4. What evidence contradicts it?**

**The strongest counter-evidence is real and is recorded here rather than
argued away.** M107 and M109 both had reachable gates — M107's floor of
0.00125 sat below its 0.00208 bar, M109's 0.00093 below 0.05 — and both
returned clean negatives. If the apparatus can produce a real negative when
properly powered, then at least some of Aurum's nulls are genuine findings
about markets and not artifacts of weak tests. That is direct evidence for
candidate A over candidate I, and it is why A and I are reported as
inseparable rather than I being declared the winner.

A second contradiction: M108's zero-lag result and M109's volatility
negative were both *positive* demonstrations that the apparatus recovers
structure when structure is there — GLD against spot gold at r = 0.970,
SPY against QQQ at r = 0.921. A blind instrument does not do that.

**5. What single experiment should be run next?**

Plant a synthetic 2.0%/yr time-series momentum effect in the real price
series and measure how often `tsmom.py`'s unmodified harness recovers it,
across ≥ 20 seeds, with a zero-effect negative control.

**6. Why is that experiment more valuable than every alternative?**

Because it is the only remaining question whose two possible answers lead
to different actions, and because it resolves the contradiction in answer 4
directly. M107 and M109 having reachable gates is the best argument that
Aurum's nulls are real; a planted-effect test settles whether that
generalises to the TSMOM harness at the relevant effect size. Every other
open question was computed above to leave the action unchanged.

---

## Trying to destroy these conclusions

**"You are grading your own prior work, and conveniently found it wrong."**
The two corrections were produced by running code, not by rereading prose.
The 180-day diagnosis was established by finding the parameterisation that
reproduces P500's published numbers to within 0.0019 — a positive
identification, not an assertion that they looked wrong.

**"The implied-power figure inherits P500's pooled-mean assumption."**
Correct, and it is the load-bearing weakness. P500 flagged that assumption
itself. The experiment designed in Phase 4 exists specifically to replace
the analytic 0.155 with a measured rate, which is why it ranks first.

**"'Cannot discriminate' is a cop-out that avoids naming a bottleneck."**
It is a stronger claim than naming one, and it is falsifiable: exhibit any
measurement in this repository that separates A from I and the finding
fails. Phase 1 enumerates every candidate and none does.

**"The waste audit's decision-value proxy is crude."** It is. "Reachable
today" and "cited by a later milestone" are proxies, not measurements of
worth, and a study that leaves no library behind is not thereby wasteful —
M105 and M109 left none and are cited six and two times. The proxy is
stated so it can be disagreed with, and the one conclusion it carries is
narrow: `aurum_core.execution` is unreachable and P404 is uncited.

**A limitation of this milestone's own method.** The Phase 1 probability
column is not a calibrated posterior. It ranks candidates by whether
evidence discriminates them, and says "not separable" where nothing does.
Reading those entries as probabilities would overstate what was computed.

---

## Verdict

**The bottleneck is not that Aurum lacks an edge. It is that Aurum cannot
find out.**

Six milestones of execution, verification and geometry work were correct
and answered questions that were never binding. The one question that binds
has never been asked: *does the instrument work at the scale being
measured?* It costs one script and no new data, and both of its answers
change what Aurum should do next.

**Reproducibility.** Every figure re-runs from the two scripts named at the
top. The waste audit's git measurements re-derive from the repository's own
history; the reachability figures come from `programme-review/reachability.py`
run today, not quoted from M104. P500's correction is reproduced by the
`split` / `median` / `perphase` rows in `bottleneck.json`.
