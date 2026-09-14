# M96 — Component Register: What Exists, What Works, What to Build

**Date:** 2026-09-14
**Roles:** Chief Quant Research Officer · Chief Systems Architect · Hostile External Reviewer
**Published artifact:** https://claude.ai/code/artifact/d221a269-9e1e-4ffa-9b05-4c3f554e7e14
**Reproducible basis:** `component_register.py` in this directory (stdlib only; run from repo root)

**Headline.** The self-calibrating layer this brief asks for is largely already
built. `edge/calibration.py` implements Brier, expected and maximum calibration
error, reliability buckets, calibration ratio, calibration reports and both
probability and confidence drift — **4 of the 7 required metrics — and 166 tests
pass, 0 fail, with no database.** The 3 missing (PIT, CRPS, log loss) are exactly
the distributional ones, missing because everything Aurum scores today is binary.

**On duplication.** I predicted two competing calibration implementations.
`probability/calibration.py` turned out to be a 55-line deliberate re-export whose
docstring explains that reimplementation "would create exactly the
two-parallel-computations risk this platform's own single-source-of-truth
discipline exists to prevent." The governance principle worked; my suspicion did
not. Symbol-overlap across ten suspected duplicate pairs is zero in most cases.

**The duplication that is real:** `Base`, `get_engine` and `session_scope` are each
defined in **30 modules** instead of `common/`; `LifecycleError` in 16;
`assert_legal_transition` in 10. Related finding: **16,542 tests collect but only
4,303 run in a clean checkout** — the rest are gated behind Postgres. Both are the
same defect: database access made a module-level concern instead of an injected one.

> **ERRATUM — 2026-09-14.** The "only 4,303 run" claim above is **wrong**, and so is
> the cause attributed to it. 4,303 was an artefact of running pytest with
> `--junit-xml`, which crashes the terminal reporter partway through and truncates
> the session (now recorded as **KF-010**). Run without it, the suite completes:
> **16,574 collected, 13,250 passed, 3,324 skipped, 0 failed, 18 collection errors.**
> About 80% of the suite does run without a database, not 26%. The 30 copies of
> `Base`/`get_engine`/`session_scope` are still real and still worth consolidating;
> the test-gating consequence I attached to them was not.

---

Four of the seven metrics you specified exist and work today. The three that are missing are exactly the three you need — and they are missing for a reason worth understanding, not an oversight worth scolding.

Everything below was measured against this repository during this review: the test suite was executed, module APIs were read, and symbol-level overlap between suspected duplicate pairs was computed. Where I predicted duplication and found none, I say so.

Calibration tests

166

pass, 0 fail, no database required

Metrics you asked for

4 / 7

already implemented in `edge/calibration.py`

Genuinely missing

3

PIT · CRPS · log loss — all distributional

Real duplication found

30×

`Base`, `get_engine`, `session_scope` — copied, not shared

Suite that runs clean

26%

4,303 of 16,542 tests; the rest need Postgres

## What already exists, and what already works

I expected to find two competing calibration implementations. I found one implementation and one deliberate re-export with a written rationale. That is the opposite of the failure mode I was looking for.

#### `edge/calibration.py` — built, tested, and it is most of what you asked for

compute_brier_score · compute_calibration_error · compute_expected_calibration_error · compute_maximum_calibration_error · compute_probability_buckets · compute_calibration_ratio · compute_observed_win_rate · compute_estimated_probability · compute_confidence_distribution · generate_calibration_report · compute_probability_drift · compute_confidence_drift

**`compute_probability_buckets` is a reliability diagram.** `compute_probability_drift` and `compute_confidence_drift` are forecast drift. ECE and MCE are calibration error. Brier is Brier.

#### `probability/calibration.py` — 55 lines, and every one of them is an import

Its module docstring states that it "computes nothing of its own", that it is a "thin, direct re-export" of `edge.calibration`, and that reimplementing these a second way "would create exactly the two-parallel-computations risk this platform's own single-source-of-truth discipline exists to prevent." It cites the milestone and the ADR.

**I went looking for duplication and found a module written specifically to prevent it.** Whoever wrote that was right, and the governance principle worked.

The wider `probability/` package (1,339 lines) implements Beta-Binomial posteriors with sequential updating, posterior mean and variance, confidence intervals, data-freshness tracking, grouped and ranked probability estimates, frequentist rates, evidence grading with minimum-sample enforcement, and `count_resolved_binary_observations` — an explicit, first-class notion of an outcome having *resolved*.

**That last function is the important one.** It means the architecture already encodes your second condition — *outcome eventually resolves* — as a type-level concept rather than an aspiration.

### The gap, stated exactly

| Metric you specified | Exists? | Where, or what is needed |
| --- | --- | --- |
| **Reliability diagrams** | YES | `compute_probability_buckets` + `ProbabilityBucket` |
| **Brier Score** | YES | `compute_brier_score` |
| **Calibration Error** | YES | `compute_expected_calibration_error`, `compute_maximum_calibration_error` |
| **Forecast Drift** | YES | `compute_probability_drift`, `compute_confidence_drift` |
| **PIT** | NO | Requires a *distributional* forecast. Everything above is binary |
| **CRPS** | NO | Same. CRPS is the distributional generalisation of Brier |
| **Log Loss** | NO | Trivially addable; genuinely useful for sharpness against Brier |

**The three missing metrics are missing for one coherent reason: everything Aurum calibrates today is a binary win/loss event, and all three are for continuous or distributional forecasts.** That is not an oversight. It is a faithful reflection of the fact that Aurum has never had a distributional forecast to score.

## What is actually duplicated

Not the modules I suspected. I tested thirteen suspicious pairs for public-symbol overlap. Eleven share nothing at all.

| Suspected pair | Symbols A | Symbols B | Shared | Verdict |
| --- | --- | --- | --- | --- |
| `hypothesis_engine` / `hypothesis_generation` | 43 | 64 | 0 | Not duplicated |
| `knowledge_graph` / `knowledge_graph_engine` | 43 | 73 | 0 | Not duplicated |
| `edge` / `edge_intelligence` | 70 | 59 | 0 | Not duplicated |
| `decision_engine` / `decision_graph` | 63 | 82 | 0 | Not duplicated |
| `monte_carlo_scenario_engine` / `probability` | 65 | 45 | 0 | Not duplicated |
| `portfolio` / `portfolio_intelligence` | 309 | 62 | 5 | Only boilerplate |
| `paper` / `shadow` | 66 | 65 | 6 | Only boilerplate |

#### The duplication that is real, and mechanical

| Symbol | Defined in |
| --- | --- |
| `class Base` | 30 modules |
| `def get_engine` | 30 modules |
| `def session_scope` | 30 modules |
| `class LifecycleError` | 16 modules |
| `def assert_legal_transition` | 10 modules |

**The same SQLAlchemy scaffolding is written out thirty times instead of living in `common/`.** This is a day's work to fix, it touches nothing behavioural, and it is the only duplication in the codebase that a measurement supports.

#### The related finding: 74% of the test suite never runs

16,542 tests are collected. **4,303 execute in a clean checkout; 3,432 pass, 0 fail, 853 skip, and 18 files fail to collect entirely** — all with SQLAlchemy connection errors. The remaining ~12,200 tests are gated behind a Postgres instance that a fresh clone does not have.

`[INFERENCE]` The thirty copies of `get_engine` and the 74% un-runnable suite are the same defect seen from two directions: **database access was made a module-level concern instead of an injected one.** Fixing the first largely fixes the second.

## The self-calibrating loop, annotated with what exists

You specified Forecast → Decision → Outcome → Scoring → Calibration Update → Research Registry. Five of the six stages have code. One link is the entire problem.

**[figure: the calibration loop annotated with existing code — five of six stages implemented, the outcome stage has no source — see artifact]* Stage code located by reading module APIs. `probability/engine.py` emits estimates, `probability/bayesian.py` updates posteriors from scored history, `edge/calibration.py` scores. The dashed stage has no implementation because it has no input.*

## Stochastic families against your four conditions

Your test is the right one and it does almost all the work. **Consumed by a decision · outcome resolves · calibration measurable · decision quality can improve.** A family failing any one is DELETE or DEFER, not BUILD.

| Family | Decision | Resolves | Calib. | Aurum equivalent | Rank |
| --- | --- | --- | --- | --- | --- |
| **Markov / Semi-Markov**execution-state transition + duration | ✓ | ✓ | ✓ | Partial — transition matrix in 1 file | Build |
| **Bayesian updating**Beta-Binomial posterior over any resolved rate | ✓ | ✓ | ✓ | **Fully built** — `probability/bayesian.py` | Keep · wire |
| **Hawkes / point processes**self-exciting arrivals → fill probability | ✓ | ✓ | ✓ | Referenced in 2 files, not implemented | Build |
| **Poisson**the null Hawkes must beat | ✓ | ✓ | ✓ | No | Build first |
| **Monte Carlo / bootstrap** | ~ | ✓ | ~ | **2,717 lines, 53 files**, unreachable | Audit, don't rebuild |
| **GARCH / EGARCH / stoch. vol** | ~ | ✓ | ✓ | No | Defer |
| **HMM** | ~ | ✓ | ✓ | Referenced in 2 files | Defer — beat the observed chain first |
| **Survival models**time-to-fill for a resting order | ✓ | ✓ | ✓ | No | Defer — strong candidate |
| **Kalman / state space / particle filters** | ✗ | ~ | ✓ | Some filter code in `probability/filters.py` | Delete |
| **Brownian, GBM, random walk, Lévy, jump diffusion** | ✗ | ✗ | ✗ | No | Delete |
| **Heston, SABR** | ✗ | ✗ | ✗ | No. Needs an option book to calibrate against | Delete |
| **Copulas** | ✗ | ✗ | ✗ | No. Needs a portfolio | Delete |
| **MCMC** | ✗ | ~ | ~ | No. Conjugate Beta-Binomial already covers the live case in closed form | Delete |

**Four build, four defer, five delete.** Every "build" row scores a forecast about *execution*; every "delete" row needs a position, a portfolio, or an option book. `[OPINION]` Note that `probability/filters.py` already contains filter machinery — check it before writing any state-space code, because the pattern of this repository is that it is already there.

## What to build next

Smaller than you are expecting. The architecture is done; three functions and one data source are not.

#### M96 · Distributional calibration — about 200 lines, one week

Extend `edge/calibration.py` from binary to distributional. Same module, same determinism, same Decimal discipline — and `probability/calibration.py` re-exports it for free because it already re-exports everything else.

- `compute_pit_values` + `compute_pit_histogram` — uniformity of `F(y)` under the forecast CDF
- `compute_crps` — the distributional generalisation of Brier, and the metric that actually ranks competing forecasters
- `compute_log_loss` — sharpness against Brier's accuracy
- A `DistributionalForecast` type alongside the existing binary `EdgeObservation`

**Termination:** if PIT on a known-good synthetic forecast is not uniform, the implementation is wrong — fix before any use. **Decision consumer:** ranking competing cost models. **Cost:** one engineer-week.

#### M97 · The resolved-outcome stream — the thing that actually unblocks everything

Forecast the distribution of execution cost conditional on execution state; score every forecast against the realised spread on the next quote tick. **Thousands of resolved outcomes per hour, from a free public feed, with no position and no capital at risk.**

**Termination:** if CRPS of the conditional model does not beat an unconditional baseline out-of-sample, execution state adds nothing to cost forecasting and this line closes. **Cost:** one engineer-week.

#### M98 · Consolidate the boilerplate — one day, zero behaviour change

Move `Base`, `get_engine`, `session_scope`, `LifecycleError` and `assert_legal_transition` into `common/`. Thirty copies become one. As a by-product, the 74% of tests currently gated behind Postgres become injectable and therefore runnable.

**Termination:** none needed — this is maintenance, and it is the only item here that pays off whatever else happens.

### Delete

- **Nothing in `edge/` or `probability/`.** They are the best code in the repository and they are the foundation of everything above.
- **The exploitation machinery** — `portfolio`, `portfolio_intelligence`, `paper`, `shadow`, `challenger`, `strategy_evolution`, `alpha_discovery`. Archive on a branch rather than delete outright, then remove from the build. They are unreachable, they were built for an edge that does not exist, and they are the reason a clean clone cannot run its own tests.
- **Any state-space or filter work not already in `probability/filters.py`** — check first, the pattern is that it exists.

## Unified output, participants, and Monte Carlo

### The unified envelope

Your proposed shape is right with one change. `calibration_score` must not be a field the producer sets — **a forecaster cannot score itself.** It is attached later, by the scoring stage, keyed on the forecast's identity.

{ forecast_id, distribution, uncertainty, decision_relevance, resolves_at, resolution_key, ← added: how and when this becomes checkable calibration_score ← attached by the scorer, never by the producer }

**`resolves_at` and `resolution_key` are the two fields that make the whole scheme enforceable.** A forecast that cannot name when and against what it resolves fails your condition 2 at construction time, and the type system rejects it. That single rule would have prevented most of the unreachable code in this repository.

### Participant intelligence without identity labels

You are right to forbid retail/institutional labels — they are not in the data. The venue's `side` field is the *maker's* side, and the LSE crypto feed carries no side at all in 100% of 2.5M ticks. What is observable, and sufficient:

| Observable | Process | Decision it feeds | Resolves on |
| --- | --- | --- | --- |
| **Aggressor flow imbalance** | Marked point process / Hawkes | Whether to rest or cross | Next trade |
| **Liquidity withdrawal & replenishment** | Birth-death on touch depth only | Expected fill time | Next book update |
| **Queue persistence** | Survival model with censoring | Whether a resting order will fill before the state changes | Fill or cancel |
| **Execution-regime persistence** | Semi-Markov with duration | Whether to wait for a better state | Next state transition |

`[INFERENCE]` Behaviour is inferable without identity because **you never needed identity — you needed the conditional distribution of what happens next.** A label is a lossy proxy for that distribution, and here it is an unobservable lossy proxy.

### Monte Carlo: audit before Scenario Engine v2

Monte Carlo appears in **53 files** across `monte_carlo_scenario_engine` (1,378 lines) and `probability` (1,339), all unreachable. **Do not design a v2 before someone has run v1.** On the specific questions you asked, the answers that preserve determinism:

- **Store seeds and config hashes, never paths.** Paths are recoverable and enormous; a seed plus a content-addressed config is a few hundred bytes and reproduces exactly.
- **Path count is set by the width of the interval you need**, not by a round number. Report the Monte Carlo standard error alongside every estimate, and stop when it is small against the decision threshold.
- **Prefer block bootstrap of recorded paths over a parametric generator.** A fitted GBM discards the dependence structure that matters and replaces it with an assumption; a block bootstrap inherits it for free and cannot be wrong about a distribution it never assumed.
- **Reproducibility fingerprint = hash(seed, config, code version, input data hash).** Any of the four changing must change the fingerprint, or replay is a claim rather than a guarantee.

## M96 onward, and where it honestly stops

| ID | Milestone | Effort | Decision consumer | Termination gate |
| --- | --- | --- | --- | --- |
| M96 | **Distributional calibration** — PIT, CRPS, log loss into `edge/calibration.py` | 1 wk | Ranking competing cost models | PIT non-uniform on a known-good synthetic → implementation is wrong |
| M97 | **Resolved-outcome stream** — conditional cost distribution scored on every quote tick | 1 wk | Whether and when to send any order | CRPS does not beat an unconditional baseline OOS → close the line |
| M98 | **Boilerplate consolidation** — 30 copies → `common/` | 1 day | Every test that currently cannot run | None — maintenance |
| M99 | **Semi-Markov execution engine**, validated on a second venue | 3 wk | Wait or send | Does not replicate off-venue → the result was venue-specific |
| M100 | **Queue survival model** — time-to-fill with censoring | 3 wk | Rest or cross | No better than an exponential baseline → use the baseline |
| M101 | **Hawkes vs Poisson** arrivals → fill probability | 3 wk | Fill probability inside the cost model | Does not beat Poisson OOS → use Poisson |
| M102+ | **Deliberately unscheduled.** Every candidate past M101 is conditional on M97 returning a model that beats its baseline. Publishing M102–M120 now would be a commitment device against stopping, and this programme's measured failure mode is building the consumer before the producer |  |  |  |

### Hostile review of my own recommendations

#### Where I am probably wrong

- **A well-calibrated cost model may change no decision.** If cost exceeds any available signal by 20×–1000×, you skip either way and the forecast is decoration. *This is the strongest objection and I cannot answer it without the fee schedule.*
- **I am recommending building on unreachable code.** `edge` and `probability` pass 166 tests but nothing calls them. "It works" and "it is wired" are different claims and I have only demonstrated the first.
- **The 166 passing tests may test the easy half.** I ran them; I did not review their assertions for tautology.
- **Static reachability is not runtime reachability.** Before archiving anything, re-run with coverage.

#### Where I am probably right

- **The duplication measurement is mechanical.** Thirty copies of `get_engine` is a fact, not a judgement.
- **The missing three metrics are exactly the distributional ones.** That pattern is too clean to be coincidence and it identifies the real gap precisely.
- **`resolves_at` and `resolution_key` as required fields** is a small change that structurally enforces your condition 2. It is the highest-leverage line in this document.
- **Execution cost is the only forecast that resolves continuously at zero cost.** That is arithmetic about data availability, not an opinion about markets.

### Probability my recommendations are wrong

| Claim | P(wrong) | What would show it |
| --- | --- | --- |
| The calibration layer largely exists and works | 5% | The 166 tests are tautological. Read the assertions |
| The three missing metrics are PIT, CRPS, log loss | 10% | An implementation elsewhere under a different name |
| The real duplication is infrastructure boilerplate | 10% | Deeper semantic duplication that symbol names do not expose |
| **A calibrated cost model improves a decision** | 50% | The fee schedule. One hour, and it governs this entire roadmap |
| M96–M101 is the highest-EV sequence available | 40% | A cheaper path exists: stop, publish the negative results, redeploy the harness elsewhere |
| **Any of this produces a profitable system** | 90% | Eighteen milestones, one non-directional survivor. Nothing here changes that arithmetic |

**What was measured.** The test suite was executed (16,542 collected, 4,303 run without a database, 3,432 pass, 0 fail, 853 skip, 18 collection errors; the calibration subset is 166 pass / 0 fail). Module APIs were read directly. Public-symbol overlap was computed across thirteen suspected duplicate pairs. Definition counts for shared infrastructure symbols were counted across all 51 modules. Reachability is from the earlier static import-graph audit.

**Where I was wrong before.** I predicted two competing calibration implementations and expected to recommend deleting one. `probability/calibration.py` turned out to be a deliberate re-export whose docstring explains precisely why reimplementation would be a mistake. **The governance principle worked and my suspicion did not.**

**The one action that outranks this whole document.** Read the fee schedule. It costs an hour, requires no code, and it decides whether execution-cost forecasting has a consumer at all — which is the premise M96 through M101 rest on. `[OPINION]` This is not an independent review; it was produced by the same system that wrote several documents it draws on.
