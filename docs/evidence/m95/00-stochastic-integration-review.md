# M95 — Stochastic Process & Probabilistic Intelligence Integration: Review

**Date:** 2026-09-14
**Roles:** Principal Quant Researcher · Quant Architect · Statistical Physicist · Portfolio Scientist · Risk Researcher · Systems Auditor
**Published artifact:** https://claude.ai/code/artifact/b0046223-78a6-4378-8d5e-c239197d9706
**Reproducible basis:** `spec_coverage.py` in this directory (stdlib only; run from repo root)

**The finding that changes the exercise.** Phases 3, 4, 6, 7 and 8 of the M95
brief ask for systems that already exist in this repository: **33,000 source
lines, 32,339 test lines, 2,236 test functions — and 100% of it is unreachable
from any entry point that ever produced a result.** Monte Carlo is referenced in
53 files, Kelly in 4, CVaR in 6, Bayesian posteriors in 16. None of it runs.

**The principle that decides every item in the brief.** A probability
distribution is worth computing only if a decision consumes it *and* the forecast
can be calibrated against resolved outcomes. Price forecasts fail both tests —
there is no surviving edge, so no position, so nothing resolves. Execution-cost
forecasts pass both: any order consumes them, and they resolve on every quote
tick, thousands per hour, for free.

**Recommendation.** Do not design this again. Audit the existing 33,000 lines,
then build a forecast-calibration harness and point it at execution cost. Nine
engineer-weeks to M99, £0, every milestone able to fire a kill gate — and still
second in priority to reading the fee schedule, which takes an hour.

---

Phases 3, 4, 6, 7 and 8 of this brief ask for systems that are already written, already tested, and unreachable from any entry point that ever produced a result. Before designing them again, the question worth answering is why the first copy never executed.

Measured against this repository during this review: module-level import-graph reachability from every research script, `main.py` and the API surface, plus test attribution by import. The brief asks me to treat it as authoritative; I do, except where the repository contradicts it, and then I show the measurement.

## The finding that changes the exercise

| This brief asks me to design | Source LOC | Test LOC | Tests |
| --- | --- | --- | --- |
| **Phase 3** · Probabilistic Decision Engine — `decision_engine`, `decision_graph` | 4,754 | 8,653 | 593 |
| **Phase 4** · Monte Carlo Integration — `monte_carlo_scenario_engine`, `probability` | 2,717 | 1,910 | 142 |
| **Phase 6** · Participant Intelligence — `behavioural_finance`, `participants` | 1,557 | 1,168 | 71 |
| **Phase 7** · Execution Intelligence — `execution_analysis`, `orderflow` | 2,080 | 1,452 | 125 |
| **Phase 8** · Portfolio Intelligence — `portfolio`, `portfolio_intelligence` | 10,508 | 8,711 | 612 |
| Edge and validation machinery — `edge`, `edge_intelligence`, `paper`, `shadow`, `challenger` | 11,384 | 10,445 | 693 |
| **Total already written · 100% unreachable** | **33,000** | **32,339** | **2,236** |

None of it is reachable from anything that produced a result. **The proposal is not "make Aurum probabilistic" — Aurum was built probabilistic. The proposal is to build it probabilistic a second time, in a larger vocabulary, without first establishing why the first attempt never executed.**

## One test decides every item in this brief

The core thesis is correct. Markets are stochastic processes and price is a distribution. The thesis does not, by itself, imply that estimating the distribution is worth doing.

#### The test

**A probability distribution is worth computing only if a decision consumes it, and that decision measurably improves when it does.**

Not "is the process stochastic" — everything is. Not "can we estimate the distribution" — usually yes. The question is whether a decision exists downstream, and whether the forecast can be *calibrated* against resolved outcomes.

Apply it to the brief's own worked example:

P(up 1R)=0.42 P(flat)=0.33 P(down 1R)=0.25 EV=0.31R Tail risk=3.2%

This output presupposes three things: a directional position, a risk unit `R`, and a sizing decision that consumes the distribution. **None of the three exists.** No directional edge survives; no edge means no position; no position means `R` is a unit with no referent and `EV=0.31R` is a number multiplied by nothing.

That is not a criticism of the format. The format is right. **It is the correct output of a system that has something to decide, attached to a system that does not.**

### Two loops, one of them broken

**[figure: the forecast-calibration loop — broken for price forecasts, closed for execution-cost forecasts — see artifact]* A probabilistic forecast is unfalsifiable without a stream of resolved outcomes to calibrate against. Price forecasts have none — there are no positions and no trades. Cost forecasts resolve on every quote update, for free, continuously.*

## Subsystem audit

All seventeen subsystems, with a fifth column the brief did not ask for and which decides every row: **does the decision that consumes this distribution actually exist?**

| Subsystem | Uncertainty | Best process | Decision exists? | Tier |
| --- | --- | --- | --- | --- |
| **Execution Intelligence** | Spread, markout, fill cost — measurably non-stationary and clustered | Semi-Markov on execution state; empirical conditional cost distribution | **Yes** — any order at all consumes it | Build |
| **Market Intelligence** | Volatility clustering, measured at +0.318 against \|forward return\| — 25× any directional effect | GARCH family, or simply a rolling empirical quantile | **Partly** — only as an input to cost, not to sizing | Conditional |
| **Regime Intelligence** | Latent execution state, already shown persistent at 5.5× a first-order Markov prediction | Markov / semi-Markov chain with duration modelling | **Yes**, if scoped to execution rather than price regimes | Build |
| **Signal Layer** | Direction | Any — the model is not the constraint | **No.** No surviving directional edge | Zero |
| **Edge Detection** | Whether an effect is real | Permutation and Markov surrogate nulls — *already built and already used* | Yes, and it exists | Keep |
| **Feature Intelligence** | Feature-target dependence | Mutual information with permutation null | Only if a feature feeds a decision. None does | Zero |
| **Portfolio Intelligence** | Joint return distribution, tail dependence | Copulas, multivariate diffusions, CVaR | **No.** There is no portfolio. 10,508 LOC already written for one | Zero |
| **Risk Intelligence** | Loss distribution | Extreme value theory, CVaR | **No positions to be at risk.** Account-level limits are a constant, not a distribution | Zero |
| **Capital Governance** | Allocation under uncertainty | Bayesian allocation, Kelly extensions | **No.** Nothing to allocate to | Zero |
| **Portfolio Optimizer** | Weight vector under a return distribution | Robust / entropy / CVaR optimisation | **No.** Zero assets with positive expected return | Zero |
| **Risk Modulator** | Size scaling | Volatility targeting | **No** — and a levelled or modulated hard limit is a defect, not a feature | Zero |
| **Decision Gate** | Accept / reject under uncertainty | Bayesian decision theory with an explicit loss function | **Yes** — for research gating, which is the one decision being made | Conditional |
| **Simulation Engine** | Path generation | Bootstrap of real paths, not a parametric SDE | Yes, but it consumes a strategy and there is none | Conditional |
| **Replay Engine** | None — determinism is the point | **No stochastic model belongs here at all** | n/a — injecting randomness would destroy the asset | Never |
| **Research Engine** | False-discovery rate across many tests | BH-FDR, block permutation — *already built and used* | Yes, and it exists | Keep |
| **Participant Intelligence** | Aggressor flow arrival, clustering | Hawkes / marked point process | **Only as a cost input.** As a directional input, no decision exists | Conditional |
| **AI Agent Plane** | Model output reliability | Calibration, not a stochastic process | Yes — and see Phase 9, where the honest answer is small | Conditional |

**Three subsystems to build, five conditional, eight at zero, one that must never be stochastic.** The pattern is not arbitrary: every "build" row is about *cost*, and every "zero" row is about *direction or position*.

## The process library, ranked honestly

Thirty-six families, scored on the one criterion that discriminates: does a decision consume the output, and can the forecast be calibrated against resolved outcomes? Research value and mathematical interest are deliberately excluded — they do not discriminate, because every model on the list is interesting.

| P | Process | What it is for, here | Data | Effort | Tier |
| --- | --- | --- | --- | --- | --- |
| 1 | **Empirical conditional distributions** | Cost and markout conditional on execution state. Non-parametric, no distributional assumption, directly calibratable. **Not on the brief's list, and it beats everything on it** | Free tape | Days | Build |
| 2 | **Markov / semi-Markov chains** | Execution-state transition and duration. **The only stochastic model in this programme that has ever produced a surviving result** — persistence at 5.5× the first-order prediction, held out-of-sample 9/9 on 5.5M unseen ticks | Free tape | Days | Build |
| 3 | **Hawkes / marked point processes** | Self-exciting order and trade arrivals. Feeds fill probability, which feeds cost. The clustering is visible in the tape | Free tape | 2–3 weeks | Build |
| 4 | **GARCH / EGARCH** | Volatility clustering is real here (+0.318, 25× any directional effect). Its only live consumer is spread forecasting | Bars | Days | Conditional |
| 5 | **Hidden Markov models** | Latent regimes. Worth it only if the observed-state Markov chain at #2 proves insufficient — test that first, it is far cheaper | Bars / tape | 2–4 weeks | Conditional |
| 6 | **Monte Carlo / bootstrap** | Uncertainty propagation. **Already exists in 53 files.** Prefer block bootstrap of real paths over any parametric generator — it inherits the true dependence structure for free | Any | *Exists* | Audit first |
| 7 | **Poisson / Cox processes** | Baseline arrival model. Useful mainly as the null that Hawkes must beat | Free tape | Days | Conditional |
| 8 | **Kalman / state-space** | Latent state tracking with clean uncertainty. Genuinely elegant; no decision consumes its output today | Bars | 1–2 weeks | Zero |
| 9–14 | **GBM, Brownian, arithmetic BM, random walk, Ornstein-Uhlenbeck, mean-reverting diffusion** | Price-path generators for option pricing and strategy simulation. No options are priced and no strategy is simulated. **OU additionally assumes mean reversion that no surviving finding supports** | Bars | Days | Zero |
| 15–20 | **Heston, SABR, jump diffusion, Merton, variance gamma, Lévy** | Option-surface and heavy-tail pricing models. They require an option book to calibrate against and a pricing decision to serve. Aurum has neither, and the options module holds no open interest | Option chains | Months | Zero |
| 21–24 | **Copulas, multivariate diffusions, correlation processes, Gaussian processes** | Joint and tail dependence across assets. Requires a portfolio. There is no portfolio, and 10,508 lines were already written for one | Panel | Months | Zero |
| 25–28 | **Particle filters, FIGARCH, birth-death processes, Bayesian state models** | High sophistication, high parameter count, no live consumer. Particle filters in particular are where research programmes go to look busy | Various | Months | Zero |
| 29–33 | **Regime switching, queue dynamics, order arrival, liquidity processes, microstructure models** | Real and relevant in principle. In practice they are subsumed by #1–#3 at a fraction of the cost — and the measured evidence says the book beyond 10 bp of mid, which is 98.96% of orders, never moves | MBO | Months | Zero |

#### The honest caveat on every "Zero"

None of these models is bad. **Their priority is zero *conditional on there being no edge and no positions***, and that condition is the programme's state today, not a property of the mathematics. If a fee-surviving edge is ever established, roughly eight of them become immediately relevant — GARCH and HMM first, then Kelly-family sizing, then copulas if more than one instrument is ever traded.

The failure mode this ranking guards against is not "wrong model". It is **building the consumer before the producer**, which is measurably the programme's existing habit at 33,000 lines.

## The engines, scoped to what can be validated

Each requested engine, with what it should actually be. Where an engine already exists, the answer is an audit, not a build.

| Requested | Honest scope | Verdict |
| --- | --- | --- |
| **Probabilistic Decision Engine** `(Ph 3)` | 4,754 LOC exist, unreachable. The one decision being made today is *research gating* — proceed, kill, or measure more. That is a Bayesian decision problem with an explicit loss function and it is worth formalising | Audit, then narrow |
| **Expected Value Engine** `(Ph 3)` | EV of a *research action*, not of a trade. That is the EVI table the programme already produces by hand, and formalising it is a week of work with a real consumer | Build, small |
| **Distribution Forecast Engine** `(Ph 3)` | Scope to **execution cost**. Emit a full conditional distribution over cost, not a point estimate. Validated by PIT / reliability diagram on resolved quote ticks | Build |
| **Tail Risk Engine** `(Ph 3)` | Tail *cost*, not tail P&L. p95 and p99 of the cost distribution is an operationally real number; tail P&L on zero positions is not | Build, as cost |
| **Scenario / Outcome Tree / Path Simulator** `(Ph 3)` | Block bootstrap of real recorded paths. Never a parametric SDE — a fitted GBM discards exactly the dependence structure that matters and replaces it with an assumption | Conditional |
| **Monte Carlo integration** `(Ph 4)` | 2,717 LOC exist across two modules and Monte Carlo is referenced in 53 files, none reachable. **Audit before writing a line.** On the specific questions: seeds are content-addressed and stored, not paths; replay re-runs from seed + config hash; N is set by the width of the confidence interval you need, not by a round number | Do not rebuild |
| **HMM / Bayesian Regime Engines** `(Ph 5)` | Test the *observed-state* Markov chain first — it already works, it is two orders of magnitude cheaper, and an HMM that cannot beat it is a fitted null. Transition-matrix and persistence engines are the cheap half and should ship first | Build observed first |
| **Participant models** `(Ph 6)` | Retail / institutional / market-maker labels are **not observable in this data** — the venue's `side` field is the maker's, and the LSE crypto feed has no side at all. Model aggressor *flow*, which is observable, not participant *identity*, which is not | Reject as specified |
| **Execution engines** `(Ph 7)` | **This is the whole milestone.** Fill probability, expected cost, cost tail — all consume resolved outcomes that arrive thousands per hour for free | Build |
| **Probabilistic portfolio optimiser** `(Ph 8)` | 10,508 LOC exist. Zero assets with positive expected return. Kelly on a negative-EV asset sizes to zero, which is the correct answer and requires no engine | Zero |
| **Probability-aware agents** `(Ph 9)` | The useful 10% is **calibration**: when an agent says 70%, measure whether 70% of those are right, and report Brier score and reliability. The rest — belief networks, posterior updating over market state — is unfalsifiable without resolved outcomes. **Overconfidence is not fixed by adding a probability; it is fixed by scoring the probability** | Build calibration only |

## Hostile audit

Attacking the proposal, including the narrow version I am recommending.

#### Against the brief as written

- **False precision is worse than a point estimate.** A wrong point forecast is visibly wrong. A wrong distribution carries an implicit claim of calibration that nobody checks, and looks more rigorous while being less falsifiable.
- **Parameter count explodes.** Heston has five parameters plus a correlation; fitted to 43 minutes of tape they are noise with decimal places. The programme has already retracted results computed on a contaminated pool.
- **Research theatre has a measurable base rate here: 33,000 lines.** Every module in that number was written in good faith, tested thoroughly, and never executed.
- **Seventeen subsystems × thirty-six models is a multiple-testing surface**, not an architecture. Specify the decision first and the model list collapses to three.
- **The Replay Engine must never become stochastic.** Determinism is the programme's most valuable asset. Randomness belongs in the scenario layer above it, never inside it.

#### Against my own recommendation

- **A better cost forecast may still be worth nothing.** If cost is 20×–1000× any available signal, forecasting it precisely changes no decision — you skip either way. *This is the strongest objection and it is not fully answered.*
- **Execution-state persistence was measured on one venue in one window.** Out-of-sample validation used the same instrument and the same feed.
- **Calibration on cost is easy precisely because cost is easy.** Demonstrating a well-calibrated cost model proves the harness works, not that the programme has a future.
- **It is still building machinery.** The strictly cheaper action is to read the fee schedule, which decides whether any execution work has a purpose, and costs an hour.

#### What should not be built, delayed, or ever attempted

**Never:** a stochastic replay engine; participant-identity models on data with no participant identity; a portfolio optimiser with no portfolio; risk modulation of a hard limit.

**Not now:** Heston, SABR, variance gamma, Lévy, copulas, particle filters, FIGARCH, multivariate diffusions, Gaussian processes, birth-death processes, Kelly-family sizing, CVaR optimisation — all reopen immediately if a fee-surviving edge is established, and all are pure cost until then.

**Audit rather than build:** everything in Phases 3, 4, 6, 7 and 8, because it already exists.

## Final deliverable

### Quick wins · under 30 days

- **Read the fee schedule (1 hour, £0).** It decides whether execution work has a purpose at all. It is cheaper than every item below and gates all of them.
- **Audit the 33,000 existing lines (2 days, £0).** Which of `monte_carlo_scenario_engine`, `probability`, `decision_engine` and `portfolio` works? What would it take to reach it? **The answer may be that Phases 3, 4 and 8 are already delivered and merely unwired.**
- **Forecast-calibration harness (1 week, £0).** PIT histograms, reliability diagrams, Brier and CRPS scores, run continuously against resolved outcomes. **Domain-general, and it is the precondition for every other item in this brief.**
- **Empirical conditional cost distribution (1 week, £0).** Full distribution over cost conditional on execution state, scored by the harness above.

### Medium · under 90 days

- **Semi-Markov execution-state engine** — transition matrix plus duration modelling, extending the one stochastic result that survived. Validated out-of-sample on a second venue, which the original never was.
- **Hawkes arrival model** against a Poisson null, feeding fill probability.
- **Expected-value-of-research engine** — formalise the EVI table the programme produces by hand. Small, real consumer, and it improves the one decision actually being made.

### Long term · beyond 12 months

Nothing on this list should be scheduled beyond 12 months, because **nothing here has a 12-month payoff that is not conditional on an edge that does not exist**. Scheduling long-term stochastic research today is how the 33,000 lines came to be written.

### M95 → M110, honestly

#### The roadmap does not extend to M110

A sixteen-milestone roadmap presumes sixteen milestones of work whose value does not depend on an unanswered question. **Everything past M97 is conditional on a fee schedule nobody has read.** Publishing M98–M110 now would be a commitment device against terminating, which is the opposite of what the evidence supports.

| ID | Milestone | Cost | Time | Gate |
| --- | --- | --- | --- | --- |
| M95 | **Fee schedule + existing-code audit.** No new code | £0 | 3 days | No reachable fee tier makes execution work pay → stop here |
| M96 | **Forecast-calibration harness.** PIT, reliability, Brier, CRPS | £0 | 1 week | Cannot calibrate against a known-good synthetic → the harness is wrong, fix before use |
| M97 | **Conditional cost distribution**, scored by M96 | £0 | 1 week | Not better calibrated than an unconditional baseline → execution state adds nothing. **Terminate the line** |
| M98 | **Semi-Markov engine**, validated on a second venue | £0 | 3 weeks | Does not replicate off-venue → the original result was venue-specific |
| M99 | **Hawkes vs Poisson** arrival model → fill probability | £0 | 3 weeks | Hawkes does not beat Poisson out-of-sample → use Poisson and move on |
| M100+ | **Unscheduled, deliberately.** Determined by M95's answer, not by this document | — | — | Any milestone proposed before M95 reports → reject on ordering grounds |

### Infrastructure, data and effort

- **Data:** the free unauthenticated exchange tape. Nothing on the M95–M99 path requires a paid feed, MBO, or a persistent host. Anything that does should be rejected until M95 reports.
- **Infrastructure:** one machine. Content-addressed seeds and config hashes for reproducibility — store the seed and the fingerprint, never the generated paths, which are recoverable and enormous.
- **Effort:** roughly 9 engineer-weeks for M95–M99 in total. For comparison, the existing unreachable implementation of Phases 3, 4, 6, 7 and 8 represents substantially more than that, already spent.

### Probabilities

| Question | P | Basis |
| --- | --- | --- |
| **Stochastic integration materially improves Aurum — as specified** | 10% | Seventeen subsystems, thirty-six models, and no decision consuming the output. The identical bet was already made at 33,000 lines and returned nothing |
| **— narrowly scoped to execution cost** | 45% | One decision exists, outcomes resolve continuously and free, and the one stochastic model this programme ever validated points here |
| **It becomes research theatre** | 75% | The base rate is measured, not estimated. Sophistication is the mechanism: a distribution is harder to falsify than a point estimate, so it survives review longer while meaning less |
| **Calibration harness survives production** | 70% | Small, domain-general, and useful even if every model above it is discarded |
| **Conditional cost distribution survives** | 50% | Depends entirely on the fee schedule |
| **Semi-Markov execution engine survives** | 35% | Extends a real result; the out-of-venue replication is untested and is where it most likely breaks |
| **Hawkes model survives** | 20% | Frequently fails to beat a well-specified Poisson null out-of-sample |
| **Any Phase 8 portfolio component survives** | 5% | Requires a portfolio. A prior copy already exists and did not survive |
| **Any option-surface model (Heston, SABR, Lévy) survives** | 2% | Requires an option book to calibrate against and a pricing decision to serve. Neither exists |

#### Executive summary in one paragraph

The core thesis is right and the conclusion drawn from it does not follow. Markets are stochastic processes; that does not make estimating their distributions valuable, because **a distribution is worth computing only when a decision consumes it and a resolved outcome can calibrate it.** Measured against this repository, five of the ten phases in this brief are already implemented — 33,000 source lines, 32,339 test lines, 2,236 test functions — and none of it is reachable from anything that produced a result. The correct response is therefore not to design it again in a larger vocabulary. It is to build the one thing that would have prevented the first copy: **a calibration harness that scores probabilistic forecasts against resolved outcomes**, pointed at the only forecast in this brief that resolves continuously and free, which is execution cost. That is nine engineer-weeks to M99, costs nothing, and every milestone in it can fire a kill gate. `[OPINION]` And it is still second in priority to reading the fee schedule, which takes an hour and decides whether any of it has a purpose.

**What was measured.** Module-level import-graph reachability across 51 modules from every research script, `main.py` and the API surface; per-module source and test line counts; test-function attribution by import; and keyword surveys for existing stochastic implementations. The mapping of this brief's phases onto existing modules, and the 33,000 / 32,339 / 2,236 figures, were produced during this review.

**Where this could be wrong.** Reachability is static — dynamic dispatch or entry points outside the examined paths would make some counted-dead module reachable, which lowers the figure but does not reverse it. The claim "no surviving directional edge" is taken from the programme's own finding inventory and I re-derived only the execution economics, not the directional results. **If a fee-surviving edge does exist and the inventory is wrong, roughly eight of the zero-priority models move to the top of the list immediately** — the ranking is conditional on programme state, not on mathematics.

**On the brief's framing.** It asked me to treat itself as authoritative and to assume no prior documents. I did, except where the repository contradicts it — and there I showed the measurement rather than the assertion, because the brief also asked me to be ruthless, to prefer truth over optimism, and not to assume stochastic models create edge. Those instructions point the same way. `[OPINION]` This is not an independent review; it was produced by the same system that wrote several documents it draws on.
