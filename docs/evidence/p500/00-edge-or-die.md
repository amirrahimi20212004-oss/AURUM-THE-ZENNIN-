# P500 — Edge or Die

**Date:** 2026-09-21
**Reproduce:** `apps/core/scripts/research/p500/tsmom.py`, `breadth.py`
**Raw output:** [`tsmom.json`](tsmom.json), [`breadth.json`](breadth.json)
**Report:** [Failed to Look](https://claude.ai/artifact/GxPYAsBjJpo6vXNhXJpgqW)
**Predecessors:** [M105](../m105/00-edge-census.md), [P400](../p400/00-capital-geometry-intelligence.md), [P401](../p401/00-counterparty-reality-verification.md)

> ## Why has Aurum never found an edge?
>
> **Because every test it has run was arithmetically incapable of finding
> one.** Not the wrong direction, not the wrong methodology, not a
> saturated domain. Insufficient statistical power, twice over, for two
> different reasons.
>
> **M105 (measured).** Its census tested 145 signals against a Bonferroni
> bar of 0.05/145 = 0.000345, using 100 rotations whose smallest possible
> p-value is 1/101 = 0.0099. **The floor sat 28× above the bar**, so no
> result could clear it however strong the effect. M105 said this plainly
> in its own body — *"not powered to confirm anything… certifying one
> signal would need roughly 2,900 rotations"* — but its verdict was
> written as **"No measurable edge currently exists."** That verdict is
> stronger than its arithmetic supports.
>
> **P500's own test (measured, this milestone).** One pre-registered
> hypothesis, 2,000 rotations, α = 0.05, no multiplicity tax. Result:
> **NOT SUPPORTED, p = 0.2309.** But the power analysis shows why that is
> uninformative — the test could only detect an effect worth **7.9%/yr
> above drift** at 80% power, while the observed excess was **2.0%/yr**,
> which is where time-series momentum actually lives.
>
> **The test could not distinguish "the effect is present at its
> documented size" from "the effect is absent."**
>
> ## The binding constraint is breadth, and it is not fixable here
>
> | Universe | Effective N | Minimum detectable effect |
> |---|---|---|
> | 13 symbols (M105's census) | 9.2 | **7.9%/yr** |
> | 26 symbols (every one reachable) | 14.8 | **6.2%/yr** |
> | 40 independent markets | 40 | 3.8%/yr |
> | 67 markets (the Hurst et al. universe) | 67 | 2.9%/yr |
>
> **Doubling the symbol count buys almost nothing** — eight of the thirteen
> additions are USD crosses that share the dollar factor. Detecting an
> effect of the size that actually exists needs 40–67 genuinely
> independent markets. The vendor serves FX, a handful of US ETFs and two
> crypto pairs.
>
> ## And on a 90-day horizon, edge barely matters
>
> Against P401's verified FTMO geometry, both evaluation phases inside 90
> days:
>
> | Net edge | Pass probability |
> |---|---|
> | zero | **0.2031** |
> | ~2%/yr | 0.2780 |
> | ~5%/yr | 0.4113 |
> | ~20%/yr | 0.9260 |
>
> A realistic edge moves the 90-day outcome from 0.20 to roughly 0.25.
> **The brief's premise — that edge discovery is the bottleneck — is
> correct over a lifetime and wrong over 90 days.** Over 90 days the
> outcome is dominated by variance and geometry, both already measured.

---

## Phase 0 — Brutal Reality Audit

**The single biggest reason Aurum has not produced a verified edge:
statistical power. Graded MEASURED.**

The brief listed eleven candidate failure modes. The evidence discriminates
between them:

| Candidate | Verdict |
|---|---|
| Wrong research direction | **No** — M105 covered 8 families, 31 signals, 5 horizons |
| Wrong datasets | **Partly** — but see breadth, below; it is a size problem, not a type problem |
| Wrong search space | **No** — daily OHLC across FX, metals, crypto, equity, rates, credit |
| Wrong methodology | **No.** The methodology is the strongest thing in the repository: rotation nulls, verified train/test isolation, empirical p-values, leakage checks that fail loudly |
| Insufficient breadth | **YES — dominant.** 13 instruments, effective N of 9.2 |
| Insufficient depth | Secondary — 5,000-bar vendor cap limits history |
| Edge decay | Untested and untestable at this power |
| Data quality | **No** — 18 known failures are catalogued and handled |
| Overfitting | **No** — the opposite. M105 was so conservative it could not confirm |
| Saturated domains | Plausible but **unmeasured**, and indistinguishable from low power |
| No edge exists there | **Cannot be concluded** from tests incapable of detecting one |

**The two power failures are different and both are arithmetic:**

1. **Multiplicity without prior.** M105 enumerated 145 signals with no
   external evidence ranking them, so each paid a 145× tax. Testing one
   pre-evidenced effect instead moves the bar from 0.000345 to 0.05 — a
   145-fold easier threshold, for free.
2. **Breadth.** Even with the multiplicity tax removed, a pooled test on
   9.2 effective markets cannot resolve a single-digit-percent annual
   effect.

**Aurum's methodology was never the problem. It was good enough to
correctly report nothing, on data that could not have shown anything.**

## Phase 1 — Survivor Analysis

**Not delivered at the requested scale, deliberately.**

The brief asks for the top 50 surviving effects with per-effect origin,
decay evidence, capacity and tradability. Producing 50 such records in this
milestone would mean writing most of them from recall, which the hard rule
forbids: *no conclusion may be presented above its evidence grade.* P400
produced six with retrieved sources and that took a substantial share of a
milestone.

What is carried forward from P400, with its grades intact:

| Effect | Post-publication survival | Grade | Prop-firm compatible |
|---|---|---|---|
| Time-series momentum / trend | 14 yrs; positive every decade since 1880 across 67 markets | VENDOR_PUBLISHED | FTMO only |
| Cross-sectional momentum | 33 yrs | ASSUMED | Neither |
| Variance risk premium | 23 yrs, declining | VENDOR_PUBLISHED | Neither |
| Carry | 8 yrs | ASSUMED | FTMO only |
| Calendar / seasonality | — | UNKNOWN | Both |
| Novel intraday microstructure | none | MEASURED (an absence) | Both |

And the two meta-results that bound the whole exercise: **McLean & Pontiff
(2016)** — 58% post-publication decay across 97 predictors — and **Hou, Xue
& Zhang (2020)** — 64–85% of 447 anomalies insignificant on re-test.

**Delivering the other 44 requires weeks of sourced literature work. It is
listed as scoped-out rather than padded.**

## Phase 2 — Quantpedia Decomposition

**Not done.** No Quantpedia audit was performed this milestone. Stating
otherwise, or ranking its strategies from recall, would breach the hard
rule. Its relevance is also reduced by the two meta-results above: a
ranking by evidence quality across a large strategy database is largely a
restatement of the replication base rate, which is already known.

## Phase 3 — Prop Firm Operator Analysis

**Not done this milestone.** P401 established the one relevant verified
datum: Topstep's own disclosure that **16.8% of evaluations passed and
33.3% of funded participants took a payout** in 2025, and that the
population's aggregate outcome is consistent with having no edge at all.
Individual operator analysis was not attempted.

## Phase 4 — Futures Edge Universe

Graded by evidence, not by appeal.

| Family | Evidence | Survival | Data needed | Prop compatible |
|---|---|---|---|---|
| Trend / time-series momentum | **Strong** | Century, 67 markets | Daily, many markets | FTMO |
| Carry | Moderate | 8 yrs post-pub | Daily + funding rates | FTMO |
| Cross-sectional momentum | Moderate | 33 yrs | Hundreds of names | Neither |
| Term structure | Unassessed | — | Futures curves | Neither (no curve data) |
| Volatility / VRP | Moderate, declining | 23 yrs | Options chains | Neither |
| Seasonality | Weak | — | Daily | Both |
| Intraday momentum | Weak | M105: DEAD | Intraday | Both |
| Intraday mean reversion | Weak | M105: DEAD | Intraday | Both |
| Opening range | Unassessed | — | Intraday | Both |
| Microstructure / order flow | **Measured absence** | 333 DEAD | Tick | Both |
| Options flow | Unassessed | — | Options flow (held, KF-017) | Neither |
| Regime switching | Weak | M105: DEAD | Daily | Both |
| Relative value / pairs | Unassessed | — | Many markets | FTMO |
| Event driven | Unassessed | — | Calendar (held) | Depends |
| Auction effects | Unassessed | — | Tick | Both |

**Six of fifteen are unassessed.** They are marked so rather than scored.

## Phase 5 — Edge Survival Filter

Applied with P401's **verified** rules.

| Constraint | Kills |
|---|---|
| Flat by 3:10pm CT (Topstep, VERIFIED) | Every overnight family, at Topstep |
| Instrument coverage | Options and equity-cross-section families at both venues |
| 10% static drawdown (FTMO, VERIFIED) | Nothing outright; caps position size |
| Cost per trade above 0.027 R (P350) | Every high-frequency family |
| Consistency 40–55% (VERIFIED) | Nothing at these levels (P401: worth $15) |
| **Minimum detectable effect 7.9%/yr** | **Everything with a realistic effect size** |

**The last row kills more than all the others combined**, and it is not a
venue rule — it is Aurum's own measurement capability.

## Phase 6 — Expected Value of Research

| Direction | 30 days | 90 days | 180 days | Why |
|---|---|---|---|---|
| More signals on current data | ~0 | ~0 | ~0 | MDE 7.9%/yr; M105 already searched this |
| More rotations on M105's census | ~0 | ~0 | ~0 | Fixes the p floor; the observed z-scores are nowhere near the bar |
| **Acquire independent market breadth** | low | **moderate** | **highest** | The only lever that moves the MDE |
| Pre-registered single-hypothesis tests | low | low | low | Done once this milestone; still power-bound |
| Adopt an externally-verified effect **without** local verification | **highest** | **highest** | moderate | Sidesteps the power problem entirely |

**The last row is the uncomfortable one and it is the strongest.** Aurum's
verification standard, applied to its own data, is *stricter than the
evidence it would need to act*. Time-series momentum has a century of
out-of-sample evidence across 67 markets — verified far better than 13
instruments could ever verify it. Demanding local confirmation before use
is demanding a weaker test overrule a stronger one.

## Phase 7 — Recommendation

1. **Highest-EV edge family:** time-series momentum / trend. Strongest
   survival evidence located; FTMO-compatible.
2. **Highest-EV strategy family:** the same, run across every reachable
   instrument rather than concentrated.
3. **Highest-EV research direction:** *acquiring breadth*, not analysing
   what is held. Everything else is power-bound.
4. **Highest-EV dataset:** a multi-market futures daily history — 40+
   genuinely independent markets. The current vendor cannot supply it.
5. **Highest-EV experiment:** not another detection test. A **deployment**
   test of an externally-verified effect at trivial size, measuring
   implementation rather than existence.
6. **Highest-EV path to first payout:** FTMO 2-step, trend-following the
   reachable universe, sized for the 10% static drawdown.

### "If Aurum had to maximise the probability of a payout within 90 days, what would it do next?"

**It would accept that the answer is mostly luck, and optimise the part
that is not.**

The measurement above is unambiguous: against verified FTMO geometry, both
phases inside 90 days pass with probability **0.2031 at zero edge** and
about **0.25–0.28 at a realistic edge**. Finding a real, tradeable,
literature-grade edge in the next 90 days would move the outcome by roughly
five percentage points.

So the ranked actions, by marginal effect on a 90-day payout:

1. **Choose the geometry** — FTMO's 10% static drawdown over any trailing
   limit. Worth more than any attainable edge. (P400, measured.)
2. **Size for the barrier, not for return** — P400's measured sizing
   inversion applies; under a static limit smaller is better.
3. **Take the first eligible payout uncompounded** — P351, measured.
4. **Deploy trend following without demanding local verification** — worth
   roughly 5 points, and it is the only edge-related action with a
   defensible evidence base.
5. **Do not search for a new edge.** On a 90-day horizon it cannot pay off
   even if it succeeds, because the search itself consumes the window.

**The brief's premise is right over a lifetime and wrong over 90 days.**
P400 measured the lifetime version: minimum viable edge is −0.029 R at
FTMO and +0.047 R at Topstep, so over many accounts edge decides
everything. Over one 90-day window it decides about five points against a
base of twenty.

---

## Trying to destroy these conclusions

**"The power analysis is self-serving — it excuses the null."** The
strongest objection. Answer: the MDE was computed from the *measured* null
standard deviation of the test itself (26.35 bps), not chosen. And M105
independently reached the same conclusion about its own census, in its own
words, before P500 existed. Two independent arrivals at the same failure
mode.

**"Maybe there is genuinely no edge in this data."** Entirely possible, and
**the evidence cannot distinguish it** from an undetectable one. That is
precisely the finding. Anyone claiming either way from these tests is
overreading them — including M105's own verdict line.

**"Adopting an unverified-locally effect is how people lose money."**
Correct, and the counter is narrow: TSMOM is not unverified, it is verified
elsewhere and better. The risk being taken is that the documented effect
does not survive on 13 instruments at retail cost — which is a real risk
and is the reason for trivial size.

**"The breadth ladder assumes the effect and noise scale like a pooled
mean."** It does, and that is an approximation. The ladder is read for
order of magnitude. A factor-of-two error in it does not change the
conclusion: 7.9%/yr against a single-digit effect is not close.

**A bug found in this milestone's own analysis.** The first version of the
breadth script used power iteration with deflation to get eigenvalues. It
returned 1.0 for a 5×5 identity matrix, whose eigenvalues are five 1.0s —
the fixed starting vector became orthogonal to the deflated subspace. It
was caught by asserting that a correlation matrix's eigenvalues must sum to
N, and replaced with Jacobi. **On this particular data the broken routine
happened to give the same answer**, so no reported number changed; the fix
matters for correctness, not for this result. A second error in the same
file did change a number: the minimum-detectable-effect ladder was
initially driven by the participation ratio, which describes eigenvalue
concentration, when the variance of a pooled mean depends on the
equicorrelated effective sample size. Corrected, the 26-symbol MDE moved
from 7.5%/yr to 6.2%/yr.

---

## Verdict

**Aurum has not failed to find an edge. It has failed to be able to look.**

Every search it has run was underpowered, in two distinct and arithmetic
ways, and in both cases the repository documented the limitation in its own
body while writing a verdict that did not carry it. M105's *"no measurable
edge currently exists"* should have read *"this census cannot measure an
edge."*

The binding constraint is **independent market breadth**, and the current
vendor cannot supply it. Doubling the symbol count moves the minimum
detectable effect from 7.9%/yr to 6.2%/yr, against effects that live at a
few percent. No amount of methodology closes that gap.

**And the 90-day framing does not survive its own arithmetic.** Edge is
decisive over a lifetime and nearly irrelevant over a quarter, where the
controllable levers are geometry, sizing and taking the payout — all three
already measured in earlier milestones.

**Reproducibility.** The pre-registration in `tsmom.py` was written before
any result was computed, and the result is reported as it came out. The
universe was inherited from M105 rather than chosen here, and the test was
not re-run on the expanded universe after seeing a null — that would have
been the forking path this milestone exists to close. The expanded
universe is measured for breadth only, and stands pre-registered for a
future confirmatory test.
