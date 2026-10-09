# Aurum V2 Master Blueprint

**Date:** 2026-09-14
**Roles:** Chief Research Officer · Chief Architect
**Published artifact:** https://claude.ai/code/artifact/1a851bc8-358b-4021-8472-c11bfd62c415
**Reproducible basis:** `analogue_frontier.py` in this directory (stdlib only)

**The one number that redesigns the blueprint: 503 years → 0.1 years.**

The brief's worked example — Gold + Weak USD + Falling Yields + ETF Inflows — is a
four-way conjunction. At one-in-three conditions it fires ~1.2% of the time, and
at Aurum's ~5 instruments and a 5-day horizon, establishing a 5-point edge on it
needs **503 years**. Three dials fix it: single-condition states instead of
conjunctions (40×), a 1-day horizon instead of 5 (5×), 120 instruments instead of
5 (24×). Same architecture, ~5,000× less time to a verdict.

**The corollary, which is the most important line in the document:** a state
specific enough to be a *regime* fires too rarely to validate; a state that fires
often enough to validate is not a regime, it is a filter.

**Two further constraints the brief does not price:**
- **Episodes, not bars.** 50 years × 1 instrument × 120-day persistence × 15%
  firing = **16 independent episodes**, detecting only d ≈ 1.00. "Top 10 closest
  historical analogues" is an anecdote with a distance metric.
- **139,200 hypotheses** (16 states, conjunctions of 1–3, 40 instruments, 5
  horizons), ~6,960 expected false positives at α = 0.05 — against 16–100
  independent episodes per cell. This is M76–M82's death mechanism rebuilt larger.

**Nine of the sixteen states are not computable from data Aurum has.** VIX: zero
files. Panic, Euphoria, Risk-On, Risk-Off need cross-asset sentiment data the
repository does not carry; Positioning Squeeze needs COT, rejected on power at M86.

**The finding that inverts the brief's premise:** execution expectancy carries the
highest P(edge) of any component here — higher than every forecast component —
because it is the only layer where Aurum has measured something real. If the state
layer lands in crowded factor territory, implementation is not the support act,
it is the business.

**Start: M98, three days, no code — the universe census.** Under ~40 effectively
independent instruments, nothing in this blueprint reaches a verdict inside a decade.

---

Gold + Weak USD + Falling Yields + ETF Inflows is a four-way conjunction. If each condition is a one-in-three state, it fires about 1.2% of the time — and at Aurum's five instruments and a five-day horizon, establishing a five-point edge on it needs five centuries of data.

The architecture is right. The parameters are not, and they are not a matter of taste: state specificity, forecast horizon and universe breadth form a single joint budget, and the brief spends all three in the expensive direction at once. Turning all three dials makes the same programme validatable in months.

## The one number that redesigns the blueprint

Same architecture, same philosophy, same nine stages. **Three dials:** single-condition states instead of four-way conjunctions (40×), a one-day horizon instead of five (5×), and 120 instruments instead of five (24×). Together, roughly a five-thousand-fold reduction in the time to a verdict.

**The corollary is uncomfortable and it is the most important line in this document.** A state specific enough to be called a *regime* fires too rarely to validate. A state that fires often enough to validate is not a regime — it is a filter. The analogue engine as briefed is built on the wrong side of that trade, and no amount of engineering moves it.

## The three dials

Years to validate = forecasts needed ÷ (firing rate × windows per year × instruments). Every architectural choice below is a term in that expression.

**[figure: years-to-validate collapsing from 503 to 0.1 as the three dials turn — see artifact]* A five-point probability edge needs ~1,565 resolved forecasts at 80% power, two-sided α = 0.05. Firing rates: 1.2% for a four-way conjunction of one-in-three conditions; 50% for a single median split. Windows per year: 50 at a five-day horizon, 252 at one day.*

### Two further constraints the brief does not price

#### Episodes are the sample, not bars

A macro state persisting 120 days yields **one** observation, however many bars it contains. Fifty years of one instrument at a 15% firing rate gives **16 independent episodes** — enough to detect an effect of d ≈ 1.00, which is an effect so large it would already be famous.

**"Top 10 closest historical environments" is not a sample. It is an anecdote with a distance metric attached.** The engine can still be built; it must be built knowing that its output is a prior, never evidence.

#### The hypothesis surface is six figures wide

| Conjunction of 16 states | Combinations | × 40 inst × 5 horizons |
| --- | --- | --- |
| any 1 | 16 | 3,200 |
| any 2 | 120 | 24,000 |
| any 3 | 560 | 112,000 |

**139,200 hypotheses, ~6,960 expected false positives at α = 0.05 uncorrected** — against 16 to 100 independent episodes per cell. This is precisely the mechanism that killed M76–M82, rebuilt at larger scale with a better vocabulary.

**Governance consequence: the state set must be frozen before any data is examined, and the search must be prohibited rather than corrected.** BH-FDR over 139,200 tests with n≈50 leaves nothing standing; the defence has to be a small pre-registered state list, not a correction applied afterwards.

## Exists · dead · reuse · delete · build

Measured, not asserted. Reachability is transitive from any entry point that has ever produced a result.

| V2 stage | What exists | LOC | Verdict |
| --- | --- | --- | --- |
| **1 State Detection** | `regime` appears in **174 files**, concentrated in `research` (35). Scattered, undefined centrally, mostly unreachable | — | Consolidate, don't rebuild |
| **2 Regime ID** | `transition_matrix` in 3 files; HMM referenced in 2. `intelligence` 2,765 LOC and reachable | 2,765 | Reuse |
| **3 Historical Analogue** | similarity / nearest-neighbour in 6 files, clustering in 7. No DTW. **Nothing that operates on episodes** | ~thin | Build small |
| **4 Outcome Distribution** | `probability/` — Beta-Binomial posteriors, CIs, evidence grading. **Correct and tested; 0% reachable** | 1,339 | Wire, don't write |
| **5 Expected Value** | `edge/` — expectancy, Brier, ECE, MCE, reliability buckets, drift. 166 tests pass | 2,962 | Wire, don't write |
| **6 Risk Allocation** | `risk` — reachable, deterministic, machine-enforced | 2,006 | Retain unchanged |
| **7 Trade Decision** | `decision_engine` + `decision_graph`, both inert | 4,754 | Audit before touching |
| **8 Execution Timing** | `marketdata` + `pipeline`, **87% reachable — the most production-ready code here** | 12,189 | Retain unchanged |
| **9 Learning** | Calibration mathematics complete. `update_posterior` has **0 source callers** | — | Wire — one day |

### Delete now

`paper`, `shadow`, `challenger` (6,445 lines of execution ceremony) · `portfolio` + `portfolio_intelligence` (10,508) · `strategy_evolution`, `alpha_discovery` · `knowledge_graph` + `knowledge_graph_engine`, `causal_reasoning`, `symbolic_reasoning` (7,422 lines serving a regime layer that should begin as a transition matrix) · `analytics`, `operator` (13,760, unassignable to any V2 stage).

**Archive on a branch, remove from the build.** Roughly 48,000 lines. None of it has executed; all of it is why a clean clone cannot run its own test suite.

#### Four of your sixteen states are not computable from data Aurum has

`[FACT]` **VIX or any volatility index: zero files.** Panic, Euphoria, Risk-On and Risk-Off as specified all require cross-asset sentiment data the repository does not carry. **Positioning Squeeze** needs COT, which M86 rejected on power — weekly releases against a daily state space.

Computable today from price alone: Trend Expansion, Trend Exhaustion, Mean Reversion, Volatility Expansion, Volatility Compression, Momentum Continuation, Liquidity Vacuum. **Seven of sixteen.** Start there and say so, rather than specifying nine states that cannot be detected.

## The five frameworks, specified to the arithmetic

### State Detection

Every state carries a definition, detection logic, required data, confidence and validation method — as briefed — plus **two fields the brief omits and the arithmetic demands**:

- **`target_firing_rate`**, declared before implementation. A state that fires below ~10% is not validatable at Aurum's universe size and must be rejected at design time, not discovered to be useless after a year.
- **`baseline_state`** — the simpler condition this must outperform. Usually an unconditional prior or a single median split. Without it, "does it beat a simpler baseline" is an aspiration.

**Conjunctions are forbidden in v1.** Not discouraged — forbidden, enforced by the state schema. Each state is one condition on one series. Conjunctions may be reintroduced only after a single-condition state has survived out-of-sample, and each conjunction spends the multiple-testing budget explicitly.

### Historical Analogue

Build it, and **demote it from evidence to prior**. Its output is an input to a distribution, never a justification for a trade. Concretely:

- **Episodes, not bars.** Consecutive in-state days collapse to one episode. Report the episode count on every analogue query, prominently, because it is the sample size and it will be small.
- **Similarity is pre-registered.** Fix the metric and the feature set before looking. A tuned distance metric is a search over 10⁵ hypotheses wearing a respectable name.
- **Block bootstrap for every interval**, blocks sized to state persistence. Overlapping episodes are not independent and naive intervals will be roughly √(overlap) too narrow.
- **Refuse to answer below a threshold.** Under ~30 episodes the engine returns `INSUFFICIENT`, not a top-ten list. `probability/validation.py` already implements exactly this never-fabricate rule for probabilities; extend the same discipline here.

### Forecast and Expected Value

The mathematics exists and is tested. What is missing is a record type that can hold an unresolved prediction — `EdgeObservation` makes `outcome` required, so a forecast cannot be written before it resolves. A leaf module `aurum_core.forecast` holding three separate records (`Forecast` with required `resolves_at`, `resolution_key`, `instrument`, `baseline_id` and **no outcome field**; `Resolution`; `Score`) routes around it without a migration.

EV per opportunity is `2δM − C`. **Long EV, Short EV and No-Trade EV must be computed from the same distribution**, or the comparison is between three models rather than three actions.

### Execution

The demotion is correct and understated: this layer is already the most production-ready code in the repository. Its contract changes to an **expectancy delta** — given an approved forecast, what does this timing add to its EV, with an interval — measured against a naive immediate-fill baseline logged on *every* trade. **If it cannot beat immediate fill, it is ceremony.**

### Learning

Forecast → Resolution → Score → posterior update → registry. Four steps, all of which have mathematics in the repository and none of which is called. **Debug the loop on one-day forecasts** (252 resolutions per instrument-year) before pointing it at five-day ones (50). A broken loop then surfaces in weeks rather than years.

## Every component, ranked

P(survives) is the chance the component is still in the system in two years. P(edge) is the chance it contributes to a measurable, repeatable, cost-surviving edge. They differ sharply, and the difference is the point.

| # | Component | Research | Build | P(survive) | P(edge) |
| --- | --- | --- | --- | --- | --- |
| 1 | **Universe expansion to 120+ instruments** — free daily data. The dial with the largest multiplier and no research risk | 2 d | 1 wk | 95% | — |
| 2 | **Forecast leaf module + registry** — three records, required `resolves_at` | 0 | 3 d | 90% | — |
| 3 | **Calibration wiring** — the mathematics exists; `update_posterior` has zero callers | 0 | 2 d | 90% | — |
| 4 | **Baseline battery** — unconditional, random walk, persistence. What everything must beat | 2 d | 3 d | 85% | — |
| 5 | **Single-condition state detection**, 7 price-computable states, conjunctions forbidden | 1 wk | 2 wk | 70% | 20% |
| 6 | **Cross-sectional outcome distributions** — empirical, conditional, block-bootstrapped | 2 wk | 2 wk | 65% | 25% |
| 7 | **EV engine** — long / short / no-trade from one distribution | 3 d | 1 wk | 75% | 15% |
| 8 | **Execution expectancy delta** vs naive fill | 1 wk | 3 wk | 60% | **35%** |
| 9 | **Semi-Markov state persistence** — extends the one surviving finding | 2 wk | 2 wk | 45% | 15% |
| 10 | **Historical analogue engine** — episodes, pre-registered metric, refuses under 30 | 2 wk | 3 wk | 40% | 8% |
| 11 | Hidden Markov regimes — only if observed states lose to them | 4 wk | 4 wk | 20% | 5% |
| 12 | Multi-state conjunctions | — | — | 15% | 3% |
| 13 | Hawkes / point processes — an execution input, not a state input | 3 wk | 3 wk | 20% | 5% |
| 14 | Portfolio allocation — until forecasts are calibrated there is nothing to allocate | — | — | 30% | 2% |
| 15 | Scenario trees, holding-period and drawdown forecasts — four more things to calibrate | — | — | 10% | 2% |

**Note rows 1–4.** They have the highest survival probability and no P(edge) at all, because **they are not edge candidates — they are the apparatus that makes an edge claim checkable.** Every previous Aurum milestone built candidates before apparatus. That ordering is the programme's single repeated failure and it is the one thing this blueprint changes.

**And note row 8.** Execution expectancy has the highest P(edge) of anything here — higher than every forecast component — because it is the only layer where Aurum has already measured something real and where the competition is weakest. `[OPINION]` The brief demotes execution to a support role; the probabilities say it is the most likely source of a durable edge in the entire design.

## Fastest path to a real edge

Ordered so the cheapest disqualifying test always runs first. Every gate can terminate the programme.

| ID | Milestone | Time | Kill gate |
| --- | --- | --- | --- |
| M98 | **Universe census.** How many instruments can Aurum obtain clean, survivorship-free daily history for, and how many are independent after correlation? | 3 d | **Under ~40 effectively independent → nothing in this blueprint validates inside a decade. Stop here** |
| M99 | **Forecast registry** — leaf module, three records, import-linter contract | 3 d | Any domain import → the design has already failed |
| M100 | **Loop proof on daily horizons.** A deliberately trivial forecaster, resolved and scored end to end. Wire `update_posterior` | 1 wk | PIT non-uniform on a known-good synthetic → harness broken; fix before any real forecaster exists |
| M101 | **Baseline battery** across the full universe. Unconditional, random walk, persistence | 1 wk | — |
| M102 | **ONE pre-registered single-condition state**, chosen and frozen before any data is examined. Block-permutation null. Held-out split reserved before looking | 4 wk | **Does not beat its baseline out-of-sample → that state is dead. Three consecutive failures → the state thesis is dead** |
| M103 | **States two through seven**, each pre-registered, each with its own gate. BH-FDR across the seven — a correction that is tractable because the list is short by construction | 6 wk | Fewer than two survive → stop. One surviving state out of seven is a coin landing heads |
| M104 | **Execution expectancy delta** against naive fill, logged on every trade | 3 wk | No measurable improvement → keep the data plumbing, drop the intelligence |
| M105+ | **Unscheduled by design.** Analogues, semi-Markov, portfolio, conjunctions — all conditional on M103 producing two surviving states | — | Any milestone proposed before M102 reports → reject on ordering grounds |

**Total to a verdict on the core thesis: about fourteen weeks and no data spend.** The whole programme through M103 runs on free daily data across a wide universe, which is the cheapest useful dataset in finance and the one Aurum has never used.

### Validation methodology, non-negotiable

- **Pre-register before looking.** State definition, firing rate, baseline, effect size, horizon and the held-out split, written and hashed before any data is touched.
- **Block permutation, not i.i.d. permutation.** Blocks sized to state persistence, or the null is far too easy to beat.
- **Episodes are the unit of analysis** everywhere. Report the episode count beside every statistic.
- **One held-out period, opened once.** A second look makes it in-sample.
- **Negative controls on every run** — a shuffled state label must produce nothing. The programme already does this well; keep it.
- **Survivorship audit of the universe before anything else.** M92 found a survivorship-biased equity panel. A 120-instrument universe assembled carelessly reproduces that error at 24× the scale.

## Attacking the blueprint

#### Against the architecture

- **What survives the three dials is cross-sectional factor research.** Single-condition states, daily horizons, 120 instruments — that is momentum, value, carry and volatility, the most studied corner of finance, with decades of public literature and thousands of professionals. The arithmetic that makes it validatable also makes it crowded.
- **Nine stages multiply the ways to be wrong.** Apply your own rule to the architecture: a two-stage system of state plus risk would be far easier to validate and should be the baseline the nine-stage version must beat.
- **Nothing here supplies an information source others lack.** The reorientation relocates that question rather than answering it.
- **Sixteen states, five scenarios, eight EV terms and nine stages are specified before one has been validated.** That is the shape of the previous 79,067 inert lines.

#### Against this analysis

- **The 1.2% firing rate is my assumption**, not a measurement — one-in-three conditions, independent. Correlated conditions fire more often and the 503 years shortens, though not by an order of magnitude.
- **The sample-size arithmetic assumes independent forecasts.** Cross-sectional correlation means 120 instruments are worth far fewer than 120, so the optimistic column is optimistic.
- **The 10 bps round trip is unverified against any fee schedule**, and it scales the required edge linearly.
- **I have assumed states must be validated individually.** A pooled model across instruments and states needs less data per state; that is a real and unpriced counter-argument.

#### The conclusion the blueprint's own arithmetic forces

The reorientation says microstructure is only the execution layer of the alpha. **The probability table says the opposite may be true.** Execution expectancy carries the highest P(edge) in the entire design — higher than any forecast component — because it is the only place Aurum has measured something real, and the only layer where the competition thins.

If the state layer survives into crowded factor territory where the phenomena are public knowledge, **then implementation is not the support act. It is the entire business.** Both readings point at the same first move, which is why it is the first move: expand the universe, wire the registry, and let the measurements decide which layer was carrying the edge.

#### Start here. Three days. No code.

**M98 — the universe census.** Count how many instruments Aurum can obtain clean, survivorship-free daily history for, and how many are effectively independent after correlation. The repository currently references about five.

Under forty, and nothing in this blueprint reaches a verdict inside a decade — worth knowing in three days rather than three years. Over forty, and the entire fourteen-week programme above becomes executable on free data. `[OPINION]` It is the same lesson in new clothing for the fifth time: **the cheapest disqualifying measurement goes first, and it is never the interesting one.**

**Measured this session:** the hypothesis surface of a 16-state engine under conjunction; independent-episode counts under realistic state persistence; the firing-rate frontier relating state specificity, horizon and universe size to years-to-validate; module reachability and layer mapping; and a keyword census confirming ~5 instruments referenced in source and zero volatility-index coverage.

**Assumptions that carry the argument:** a 10 bps round trip, unverified against any real fee schedule and scaling every economic figure linearly; independent forecasts, which cross-sectional correlation violates; one-in-three conditions assumed independent for the 1.2% firing rate; and 80% power at two-sided α = 0.05 throughout. Each is stated where used, and the direction of each error is noted.

**What I would not concede.** The three dials are multiplicative and the arithmetic does not care about architecture. A four-way conjunction on five instruments at a five-day horizon cannot be validated in a working lifetime, however elegant the engine that detects it. `[OPINION]` This is not an independent review; it was produced by the same system that wrote several documents it builds on, and its own most confident claim — the 503 years — rests on a firing rate I assumed rather than measured.
