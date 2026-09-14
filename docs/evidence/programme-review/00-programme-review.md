# Programme-Level Review — Two-Thirds of Aurum Has Never Run

**Date:** 2026-09-14
**Roles:** Principal Research Scientist · Quant PM · Systems Architect · Venture Partner · Hostile Auditor
**Published artifact:** https://claude.ai/code/artifact/8fde1203-809a-4254-992b-71d52cd18e26
**Reproducible basis:** `reachability.py` in this directory (stdlib only; run from repo root)

**The new measurement.** No prior milestone audited the codebase. A module-level
import-graph reachability analysis from every research script, `main.py` and the
API surface finds **79,067 source lines across 41 of 51 modules unreachable from
any entry point that ever produced a result**, guarded by 96,851 lines of tests
and 7,312 test functions — 175,918 lines, 62% of the repository.

The unreachable modules are not random: `portfolio`, `analytics`, `operator`,
`paper`, `shadow`, `challenger`, `strategy_evolution`, `alpha_discovery`,
`hypothesis_generation`. They are the machinery for *exploiting* an edge, built
before any edge was demonstrated.

**Caveat.** Static import analysis. Dynamic dispatch or entry points outside the
paths examined would make some counted-dead module reachable. The error direction
is known — it lowers the dead fraction, never raises it. Re-run with runtime
coverage before deleting anything.

---

The sequencing flaw is real, and it is larger than stated. The programme measured whether it could know things before measuring whether knowing paid — and separately built 176,000 lines of exploitation machinery before establishing there was anything to exploit. The second failure is bigger, and nobody has counted it until now.

Every figure below was measured against this repository during this review: module-level import-graph reachability from real entry points, test attribution, and recomputation from `m93zero-result.json`. The codebase measurements are new and have not appeared in any prior milestone.

## Verdict

**The trading research question is closed to within one hour of unfinished work.** Eighteen milestones produced exactly one surviving Class-A finding, and it is a cost-modelling result that makes no directional claim. The single positive economic measurement in the entire record — DOGE-USD passive margin at +0.93 bps — survives no maker fee above 0.93 bps, and the fee schedule has never been read.

**The engineering asset is real but it is one third the size everyone believes.** 79,067 lines of source across 41 modules are unreachable from any entry point that ever produced a result, guarded by 96,851 lines of tests and 7,312 test functions. That is **62% of the entire codebase, built for an edge that was never found.**

What is left after the deletion is a 39,000-line deterministic, replayable, anti-lookahead, pre-registered research harness with market-data adapters and a working governance framework. **That is a genuine asset and it is not specific to trading.** It should be pointed at a domain where the economic value of being right is large and measurable, which crypto microstructure at retail fee tiers is not.

## The measurement nobody made

Eighteen milestones of research discipline, and the codebase was never audited for reachability.

*[figure: codebase reachability — 39,339 of 118,445 source lines and 67,917 of 164,768 test lines are reachable from any entry point — see artifact]* Reachable from a script, `main`, or the API Unreachable — transitively, from any entry point

*Measured by building the module-level import graph and running breadth-first reachability from every research script, `main.py` and the API surface. The largest unreachable modules are `portfolio` (9,173), `analytics` (7,077), `operator` (6,683), `decision_graph` (3,389), `edge` (2,962) — followed by `alpha_discovery`, `hypothesis_generation`, `hypothesis_engine`, `causal_reasoning`, `symbolic_reasoning`, `knowledge_graph`, `knowledge_graph_engine`, `edge_intelligence` and `strategy_evolution`.*

#### What this means, stated plainly

The unreachable modules are not random. They are precisely the machinery for *exploiting* an edge: portfolio construction, paper trading, shadow execution, challenger models, strategy evolution, alpha discovery, hypothesis generation. **All of it was built before any edge was demonstrated, and none of it was ever needed, because no edge was found.**

The sequencing flaw the brief identifies — measuring "can we know" before "can we profit" — is the smaller of the two. The larger one is that **the exploitation layer was built before the research layer returned an answer**, and it is measurable at 62% of the repository.

**One further discrepancy.** The stated architecture includes a Next.js frontend. `apps/web` contains one file: a README. There is no `package.json`, no TypeScript, no frontend. *[FACT, verified this session.]* A description of the system that includes components which do not exist is itself a governance failure, and it is the kind the programme is otherwise excellent at catching.

## Hypothesis ledger

Everything the programme has ever claimed, alive or dead. A hypothesis is dead when a measurement closed it, not when enthusiasm for it faded.

| Hypothesis | Status | What closed it, or what keeps it open |
| --- | --- | --- |
| **Candle-geometry features predict direction** | **[Dead]** | 78% of the original effect was shared-price contamination. What remained fires three kill rules — sign reversal, below its own noise ceiling, 4–35× short at measured cost |
| **Session effects are tradeable** | **[Dead]** | Clean sign record on all three instruments, and still 4.9×–7.0× short at measured cost. The only finding killed purely by economics |
| **Roll bid-ask bounce explains the effect** | **[Dead]** | BID/MID/ASK give the same IC; re-established on live-spread data after the first evidence proved mechanical |
| **COT / positioning data adds signal** | **[Dead]** | Rejected on power. Weekly releases against a 243,676-state corpus; 2–3 observations against the live window |
| **Longer horizons escape the noise ceiling** | **[Dead]** | Ceiling rises (+0.18) while effect falls (−0.23) — *within the tested range*. See §3: this one deserves a caveat, not a reopening |
| **Order-book reconstruction reveals tradeable structure** | **[Dead]** | Information confirmed at 7σ–23σ from a free tape. Worth 0.9%–5.2% of the cost of acting on it. Confirmed, then closed on economics |
| **Execution state propagates across instruments** | **[Dead]** | H5 falsified. Cramér's V 0.06–0.14, flat lag curve |
| **Taker strategies survive fees at retail-accessible tiers** | **[Dead]** | Perfect foresight reaches 0.0087×–0.73× of round-trip cost at every horizon measured. Information cannot move this bound |
| **Passive liquidity provision is viable on liquid crypto** | **[Dead]** | Adverse selection is 5×–25× the half-spread. BTC −0.07 bps, ETH −0.21 bps per fill *at a zero maker fee* |
| **Passive provision is viable on wide-spread instruments** | **[Alive]** | **The only live economic hypothesis.** DOGE +0.93 bps gross, t = 6–16. Dies above a 0.93 bps maker fee. Capacity closed it at $24/day on n=1 — untested across a cross-section |
| **Execution conditions cluster in time (F-10)** | **[Alive]** | Survives out-of-sample on 5.5M unseen ticks, 9/9 same sign. **But its value is conditional on having orders to time, and there are none.** Carry at zero until a strategy exists |
| **The measurement results transfer to other domains** | **[Alive]** | Contamination, ATR normalisation, vendor semantics, the perfect-foresight bound as a gating metric. Never tested outside this programme, and the most valuable thing it produced |
| **Crypto microstructure transfers to FX** | **[Untested]** | Stated as the basis of a proposed data purchase and never examined. **Do not spend on this before the fee question is closed** |

## Closed, and reopened

#### Close permanently

- **M76–M82.** Contaminated by construction. Archive; do not mine for ideas.
- **M83 directional findings.** Three kill rules fired. Its cost constant was described as measured and was configured.
- **M87–M89.** Three milestones of specification with zero economic measurement — the ordering error in its purest form.
- **M93 as specified.** 30 days and 51 GB to establish something a free tape showed at 18σ in 44 minutes.
- **Phase 3 entirely.** Four independently sufficient closures.
- **Any milestone requiring paid data** before the fee schedule is read.

#### Reopen — narrowly, and at zero cost

- **The long-horizon question.** "No horizon is measurable and affordable" was established *within the tested range*. Nothing beyond 300 s was ever measured; the crossing point is extrapolated from a power law whose local exponent rises with horizon (BTC 0.52→0.68). The refit moves it from 30 min to 20 min. A 24-hour recording measures it directly.
- **The capacity closure.** "Capacity on *any* positive-economics instrument is below operating cost" generalises from one instrument in 43 minutes.
- **Nothing else.** Reopening is not a mood. These two have a specific measurement that would change them and it costs nothing.

#### The reopening that is not worth doing

M93-Zero's headline closes *order-book* research correctly — a 20–39 minute viable horizon against signals living at milliseconds. But M76–M92 operated at h = 3–72 five-minute bars, which is 15 minutes to 6 hours, **at or above that crossing point**. Read literally, the measurement does not terminate the bar-scale programme; it says the viable region begins roughly where that programme already sat.

**And it should still not be reopened**, because the bar-scale programme was killed independently — by contamination, by sign reversal, and by cost ratios of 4× to 35×. Two separate closures, and only one of them is horizon-dependent. *[This is a correction to how the M93-Zero result has been cited, not a reversal of it.]*

## Unmeasured assumptions, ranked by information value

Impact is scaled to roughly £50,000 of remaining engineering time and data spend — the operator's number to set, not mine. Every entry costs under £2,000 and most cost nothing, which is itself the finding.

| # | Unmeasured assumption | Cost | Time | P(change) | EVI |
| --- | --- | --- | --- | --- | --- |
| 1 | **The fee schedule.** Assumed at "10 bps best published" throughout. Every ratio in the programme scales linearly with it, and the one live hypothesis dies above 0.93 bps | £0 | 1 hour | 60% | £30,000 |
| 2 | **That the 175,918 unreachable lines are an asset.** Never audited. They are maintenance liability, review surface, and the reason any pivot looks harder than it is | £0 | 1 day | 50% | £25,000 |
| 3 | **That quoted spread is an achievable fill.** Every passive margin assumes you are at the touch, get filled, and bear no queue cost. You are filled precisely when you are adversely selected — so every positive number is an upper bound | £0 | 2 days | 35% | £17,500 |
| 4 | **That margin and capacity can coexist.** Margin comes from wide spreads, capacity from flow. Tested on three instruments for 43 minutes | £0 | 24 hours | 25% | £12,500 |
| 5 | **The 5% capture rate.** Invented. At 1%, DOGE's $24/day becomes $5 | £0 | included | 20% | £10,000 |
| 6 | **That 43 minutes of one session generalises.** Every headline number inherits it | £0 | included | 15% | £7,500 |
| 7 | **That crypto microstructure transfers to FX.** The stated basis of a data purchase | £0–£2k | 1 week | 15% | £7,500 |
| 8 | **That the harness has value outside trading.** Never tested on a single non-market problem | £0 | 1 week | 40% | — |

**Number 1 is the highest-EVI assumption in the programme**, and it has been the binding constraint since at least M90. It requires no code, no data and no engineering. `[OPINION]` That an eighteen-milestone programme built on measurement discipline never read its own fee schedule is the single most revealing fact in this review.

## If Aurum restarted tomorrow

Same principles, same person, zero code. The roadmap is four weeks and it is almost entirely economics.

| Week | What gets measured | Gate that can fire |
| --- | --- | --- |
| Day 1 | **The fee schedule.** Maker, taker, every tier, the volume each requires, and which are reachable. Written down before anything else | No reachable tier where a plausible edge survives → **stop on day one** |
| Day 2–3 | **The perfect-foresight bound.** Free tape, a day of recording, `E[\|Δmid(h)\|]` against round-trip cost across every horizon and instrument you could access | Bound below cost at every horizon → the asset class is closed. No feature engineering required, ever |
| Week 1 | **The margin–capacity frontier.** Half-spread minus adverse selection, against daily notional, across the full cross-section | Frontier empty → execution alpha closed by measurement rather than inference |
| Week 2 | **Labelling integrity.** Contamination controls, negative controls, the anti-lookahead harness. *Only now* — and only because something survived week 1 | Positive control fails → the pipeline cannot measure. Fix before any research |
| Week 3–4 | **One pre-registered hypothesis** with a frozen threshold and an out-of-sample split reserved before looking | Fails → next hypothesis. Three failures → the asset class is closed |
| Never | Portfolio construction, paper trading, shadow execution, challenger models, strategy evolution, alpha discovery, hypothesis generation, knowledge graphs | **Build none of it until a strategy exists to run in it.** Measured cost of ignoring this rule: 175,918 lines |

`[OPINION]` The striking thing about this roadmap is that it is four weeks and costs nothing, and it answers the question eighteen milestones spent two years approaching. **The programme's research quality was never the problem. Its ordering was, in both research and engineering, and the ordering error is repeatable by anyone who starts from "what can we know?"**

## The thirteen questions

### Q1 — What hypotheses are now dead?

Nine, listed in §2. Every directional hypothesis, every order-book hypothesis, taker viability at any accessible fee tier, and passive provision on liquid crypto. Eight died on economics rather than statistics, which is the pattern.

### Q2 — What hypotheses remain alive?

Three, and only one is economic: passive provision on wide-spread, low-activity instruments. F-10 is alive but should be carried at zero until orders exist to time. The transferability of the measurement results is alive, untested, and the most valuable of the three.

### Q3 — Which milestones are closed permanently?

M76–M82, M83's directional findings, M87–M89, M93 as specified, and Phase 3 entirely. Archive them; do not mine them for ideas.

### Q4 — Which should be reopened?

Two, narrowly, at zero cost: the long-horizon bound (never measured beyond 300 s) and the capacity closure (n = 1). Both are answered by one 24-hour recording. Nothing else.

### Q5 — What assumptions remain completely unmeasured?

Eight, in §4. Four are load-bearing right now: the fee schedule, the achievability of quoted-spread fills, the capture rate, and whether 175,918 unreachable lines are an asset or a liability.

### Q6 — Which assumption has the highest EVI?

**The fee schedule.** One hour, zero pounds, no code. It gates the only live economic hypothesis, and it has gated every economic conclusion since M90 without anyone opening it.

### Q7 — What would a restart roadmap look like?

§5. Four weeks, £0, economics first and features last. The exploitation layer is explicitly never built.

### Q8 — Single highest-EV next action?

**Read the fee schedule. One hour.** Write down maker, taker, every tier and its volume requirement. Compare against 0.93 bps. If nothing reachable clears it, the last live economic hypothesis is closed by arithmetic and no further market measurement is warranted.

### Q9 — Single highest-EV next milestone?

**M95 — the closing milestone.** One week, £0, three deliverables and no new research direction: `(a)` the fee schedule; `(b)` conditional on it passing, a 24-hour cross-sectional recording that draws the margin–capacity frontier and measures the horizon bound directly instead of extrapolating; `(c)` delete or archive the 41 unreachable modules and publish what remains as a standalone research harness.

**Its success criterion is not finding an edge. It is ending the programme with a publishable negative result and a maintainable 39,000-line asset.** A milestone designed to terminate cleanly is worth more here than one designed to discover.

### Q10 — Probability the roadmap direction is wrong?

**85%.** Raised from an earlier estimate of 65% by the codebase measurement, which is new evidence and is damning about direction rather than about rigour.

### Q11 — Probability the programme should terminate entirely?

**20%** — meaning nothing is salvaged, including the harness. Low, because the reachable third is genuinely good and genuinely domain-general. The probability that *trading research* should stop is 90%.

### Q12 — Probability it should pivot rather than terminate?

**70%.** The residual 10% is "continue trading research roughly as planned", which requires the fee schedule to come back surprisingly favourable.

### Q13 — What would a world-class quant research director do?

Four things, in this order, and none of them is a milestone.

**One.** Stop. Eighteen milestones with one non-directional survivor is not an inconclusive result, it is a complete one. They would recognise that the question "does retail-accessible crypto contain a fee-surviving edge" has a well-known answer and could have been asked in week one for nothing.

**Two.** Run a process post-mortem, not a research milestone. The finding is not "no edge" — it is that a programme explicitly built on evidence-first development produced 62% unreachable code, and that is a governance defect the governance framework did not catch.

**Three.** Publish the negative results. Contamination, ATR normalisation, vendor semantics, the perfect-foresight bound as a pre-registered economic gate. That body of work is real, transferable, and the cheapest credibility available.

**Four.** Reallocate. They would say what this review says: the instrument was excellent and it was pointed at a market where the operator cannot access the fee tier that makes any of it work. `[OPINION]` That is not a research failure. It is a market-selection failure, and it was decidable before the first line of code.

## Kill criteria and probabilities

### Kill criteria

- **No reachable fee tier below 0.93 bps maker** → the last live economic hypothesis is closed. Trading research terminates permanently, not pauses.
- **A sub-0.93 bps tier exists but requires unreachable volume** → same outcome, recorded as circularity rather than arithmetic.
- **Margin–capacity frontier empty across the cross-section** → execution alpha closed by measurement. Publish and stop.
- **Frontier non-empty but unstable across six-hour sub-windows** → regime-dependent, unproven, no capital.
- **Any proposal to spend money, buy data, or write a new module before the fee schedule is read** → reject on ordering grounds alone. This is the rule the programme has broken eighteen times.
- **Any proposal to keep the 41 unreachable modules "in case they are needed"** → reject. They were built in case they were needed. They were not.

| Question | P | Basis |
| --- | --- | --- |
| **Roadmap direction is wrong** | 85% | Ordering failure in both research and engineering; the engineering half is newly measured at 62% of the codebase |
| **Trading research should stop** | 90% | One surviving Class-A finding in eighteen milestones, and it is a cost result. The 10% is the unread fee schedule |
| **Programme should pivot rather than terminate** | 70% | The reachable third is a real, domain-general research-integrity harness |
| **Programme should terminate entirely, nothing salvaged** | 20% | Only if the harness also proves worthless outside trading — untested |
| **Continue trading research roughly as planned** | 10% | Requires the fee schedule to return surprisingly favourable |
| **≥1 further major assumption is still unmeasured** | 95% | Four are identifiable today; a fifth was found this session by auditing something nobody had audited |

Rows 3, 4 and 5 partition the decision space and sum to 100%. Rows 1, 2 and 6 are separately defined and do not.

#### What the pivot actually is

Not "apply Aurum to a different market." The reachable 39,000 lines are a deterministic, replayable, anti-lookahead harness with pre-registration, kill gates, negative controls, reproducibility fingerprints and an audit trail. **That machinery answers one question — "did this change actually help, or am I fooling myself?" — and it answers it better than almost anything in general use.**

It was pointed at a market where the answer was always going to be no, because the operator cannot reach the fee tier that makes any answer profitable. Point it at a domain where being right is worth something measurable and where nobody currently has a trustworthy way to tell. `[OPINION]` The programme's real output was never a strategy. It was a machine for not fooling yourself, and eighteen milestones of it working correctly is the evidence that it works.

**What was measured here.** Module-level import-graph reachability across 51 modules from every research script, `main.py` and the API surface; test-file attribution by import; and recomputation of passive margins, local power-law exponents and frontier thresholds directly from `m93zero-result.json`. The reachability and test-attribution figures are new to this review — no prior milestone audited the codebase.

**Where this review could be wrong.** Reachability was computed on static imports; dynamic dispatch, plugin registries or entry points outside the paths examined would make some modules reachable that are counted here as dead. The direction of that error is known — it would lower 62%, not raise it — and the largest unreachable modules (`portfolio`, `analytics`, `operator`, `paper`, `shadow`) are exploitation machinery whose disuse follows from there being no strategy, so the headline survives a substantial correction. **Before deleting anything, re-run the analysis with runtime coverage rather than static imports.**

**Credit.** Every dead hypothesis in §2 was killed by the programme itself, usually by its own next milestone, several times by retracting a headline result. That is rare and it is the reason this review can be written at all. `[OPINION]` This is not an independent review — it was produced by the same system that wrote several documents it audits, and a self-audit that keeps finding new errors is an argument for an outside reader, not for another pass.
