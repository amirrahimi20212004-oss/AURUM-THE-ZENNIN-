# Red Team Audit of the Village Investment Committee Review

**Date:** 2026-09-14
**Target:** `00-investment-committee-review.md` (this directory)
**Roles assumed:** Chief Scientific Officer · Quant Research Lead · Product Strategist · VC Partner · Human Factors Researcher · Red Team Auditor
**Published artifact:** https://claude.ai/code/artifact/3a1de61f-eefc-4b89-8380-d2126c1b1c35
**Reproducible basis:** `audit_numbers.py` in this directory (stdlib only; `python3 audit_numbers.py`)

**Method.** Every quantitative claim in the target was recomputed from scratch
rather than carried forward. Where audit and review disagree, the audit figure was
cross-checked against a published reference table and the review's was not.

**Result: 3 retracted, 5 overstated, 9 upheld, 2 missed by both documents.**
The review's headline kill argument does not survive. Its recommendation probably does.

---

An adversarial audit of my own investment committee review. Three errors, one of them decision-changing: the central kill argument attacks a feedback channel the brief never proposed, and the arithmetic underneath it is half the size it should be.

Every figure below is re-derived from scratch in `audit_numbers.py`, committed alongside this document. Where the audit contradicts the review, the audit's number is the one that was checked against a textbook reference.

| Tally | Count | |
| --- | --- | --- |
| Claims audited | 19 | across eleven sections of the review |
| Retracted | 3 | including the headline kill argument |
| Overstated | 5 | directionally right, wrongly sized |
| Upheld | 9 | survive adversarial re-derivation |
| Missed entirely | 2 | one of them the actual kill shot |

## Executive summary

What the review got wrong, what survives, and the one question nobody in this entire exchange has asked.

The review reached a defensible destination by an indefensible route. Its recommendation — strip the trading, strip the real money, run a cheap experiment first — is probably still correct. **Its stated reason for that recommendation does not survive contact with the brief it was reviewing.**

#### The decision-changing error

The review's headline finding was that the domain's feedback loop is ~10⁴ too noisy to teach, requiring `310,816` positions per configuration. That figure silently assumed feedback reaches the player through **live trades**.

The brief explicitly specifies a seeded, deterministic, reproducible simulator. The same statistical requirement, met in simulation:

of one server's time per configuration. **The kill argument attacks a design nobody proposed.** A game that scores a configuration over 600,000 simulated positions and returns an interval has no noise problem at all.

**[FACT]** Two further errors are arithmetic. Sample sizes throughout the review are a factor of two too small, which makes the claim "the redesigned experiment fits inside £5,000" false. And the 310,816 figure rests on an effect size the review invented and never flagged as the dominant assumption — vary it across the range a filtering agent is actually built to produce, and the requirement swings by **360×**.

**[OPINION]** What survives is narrower and better: the crossover-design objection, the `F-R` arm, the determinism and sim/live parity corrections, and the regulatory analysis. Those would be endorsed by every reviewer the brief names.

**And the real kill shot is in neither document.** Both the concept and its review spent their effort on whether configurations can be compared, and never once asked what the gap between a median and an optimal configuration is *worth*. That is measurable in one day. If the answer is £2 a month, the category is a rounding error and every other question is decoration.

## Critical findings

Ordered by how much each changes the decision. Confidence is my own calibration, not a measurement.

#### F-01 — The noise argument attacks live feedback; the brief specifies a simulator

**[Retracted]**  — confidence 92%

The review computed the positions needed to distinguish two configurations and compared that to *a player's session length*. That comparison is only meaningful if the player learns from live outcomes. The brief's SIM mode is seeded, deterministic and reproducible — exactly the machinery for running 600,000 positions server-side and returning a scored interval in minutes.

- **Evidence** — 621,631 positions at 2,000 sim-positions/sec = 5.2 minutes. The brief states SIM and LIVE differ only in mode.

- **Counter-evidence** — A simulator is only as good as its fill, slippage and rug models — which the review separately and correctly noted are unvalidated. Fast wrong feedback is worse than slow right feedback.

- **Consequence** — The review's primary reason for "no" is void. The recommendation may still hold; the argument for it must be rebuilt.

- **Would change my mind** — A measured sim-to-live divergence: run 200 identical configs in both, compare outcome distributions. If they diverge materially, the sim cannot teach either.

#### F-02 — Every sample size in the review is half the correct value

**[Retracted]**  — confidence 99%

The formula `2(zα/2+zβ)²/d²` returns n **per group**. The review treated it as the total and halved it. At d = 0.5, α = 0.05, power = 0.80 the correct figure is ~~32 per arm~~ **63 per arm** — which matches Cohen's published table of 64 per group.

- **Evidence** — Textbook cross-check. The review's own script printed both the right and the wrong number in different sections and used the wrong one in the design table.

- **Counter-evidence** — None. This is a mechanical error.

- **Consequence** — The budget claim in F-03. The detectable-effect figures for N=36 (d ≈ 0.93 between, dz ≈ 0.47 paired) were computed by a different function and remain correct.

- **Would change my mind** — Nothing. Re-derived twice against a reference table.

#### F-03 — "The redesigned experiment fits inside £5,000" is false

**[Retracted]**  — confidence 96%

Corrected, the four-arm repeated-measures design needs ~~104 participants at £4,730~~ **156 at £7,098** at ICC 0.4, and 204 at £9,282 at the more realistic ICC 0.6.

| Corrected design | Per arm | N | Cost |
| --- | --- | --- | --- |
| 4 human arms, ICC 0.4 | 39 | 156 | £7,098 |
| 4 human arms, ICC 0.6 | 51 | 204 | £9,282 |
| **3 human arms** — random configs need no participants | 39 | 117 | £5,324 |
| 3 arms, 10 workloads each | 35 | 105 | £7,928 |

**The recoverable version:** generate the random-configuration arm by script rather than by recruiting people. Three human arms at ICC 0.4 costs £5,324 — roughly on budget. £5,000 exactly buys d ≈ 0.51 at three arms, or d ≈ 0.59 at four. **[OPINION]** The review's qualitative claim survives by luck, not by its arithmetic, and only after dropping an arm it did not propose dropping.

- **Hidden assumption** — ICC 0.4 was asserted, not measured. For cognitive-task performance 0.5–0.7 is the usual range, which makes the honest planning number £7,000–£9,300.

- **Would change my mind** — A pilot measuring ICC directly. Stage 0 can produce it for free, and the review should have said so.

#### F-04 — The 310,816 figure is driven by an invented effect size, not by the domain

**[Overstated]**  — confidence 94%

The review modelled two configurations with an identical 1% hit rate differing by an asserted 0.05 stake per position. But the entire purpose of a filtering agent is to *change the hit rate*. Model that instead and the requirement collapses.

*[log-scale chart: positions required per configuration, by how much configuration moves survival rate — see artifact]* Positions needed to separate two configurations at 80% power, two-sided α = 0.05, under a 99:1 two-point payoff. The review reported only the bottom row and presented it as a property of the domain. It is a property of an effect size the review chose.

- **Evidence** — A config moving survival 0.5% → 2.0% is separable in ~857 positions, about 17 sessions at 50 positions each. The review reported 6,200 sessions.

- **Counter-evidence** — Whether configuration *can* move survival by 4× is unknown and unmeasured. If the true effect is 1.0% → 1.1%, the review's pessimism is nearly right. The review's error is asserting one end of the range without saying it had chosen.

- **Also unflagged** — Positions were assumed independent. Launches cluster by regime, deployer and bot competition; positive correlation raises every number here and cuts against the project.

- **Would change my mind** — Stage 0, run on the launchpad rather than on a coding benchmark. It measures the actual configuration effect and makes this entire argument obsolete either way.

#### F-05 — Three "independently fatal" couplings are ordinary, fixable design problems

**[Overstated]**  — confidence 82%

**"Correct play is SKIP, so the game is an empty screen."** Optimal poker folds 75–85% of hands and poker is among the most durable competitive games ever built. Sniper, stealth, fishing and survival-crafting genres are all built on waiting. Selectivity is a well-established loop; the problem is not inaction, it is that inaction returns no information — which the review itself solved with counterfactual feedback on skips, then ignored when writing the verdict.

**"Monotone upgrades teach more-is-better."** Nearly every progression game has strictly-better upgrades, and players still learn trade-offs, because a scarce resource forces them. The review recommended a hard budget and then failed to notice that its own recommendation dissolves its own objection.

**"Model tier behind a stat is fatal."** It confounds the BUILDS leaderboard, which is real. The fix — equalise model access inside ranked mode — was proposed by the review two sections later. A coupling the reviewer knows how to fix is not fatal.

- **Counter-evidence** — Poker's fold is an *informed* fold with immediate, attributable resolution. A skip in a launchpad resolves hours later, if ever. The analogy is imperfect and the review's instinct was not baseless.

- **Would change my mind** — A playtest. Ten people, one afternoon, a paper prototype with counterfactual skip feedback. Whether it is boring is not a question that needs £5,000 to answer.

#### F-06 — The "search beats humans → terminate" kill gate is invalid

**[Retracted]**  — confidence 88%

The review proposed terminating if automated search matches humans at equal budget. That confuses two different jobs. **Search optimises a given objective. Humans specify the objective.** Nobody has ever concluded that hyperparameter optimisers made machine-learning engineers unnecessary; they moved the human up a level, to choosing the metric, the data and the acceptable trade-offs.

**[INFERENCE]** If search wins, the correct response is not termination. It is: the product becomes an autotuner, and the game becomes the interface for *objective specification* — declaring what good means, what cost is tolerable, what failure is unacceptable. That is a harder interface problem, a more defensible one, and a larger market.

- **Evidence** — Every domain with a clean objective — hyperparameter tuning, compiler flags, chip floorplanning — has seen automation win at the search layer while the specification layer stayed human.

- **Counter-evidence** — If objective specification turns out to be three sliders, it is a settings panel and there is no product in it. That is a real risk and the review's instinct to test something here was sound.

- **Would change my mind** — Watch ten people specify what they want from an agent. If they all converge on the same trivial objective in under five minutes, there is no interface problem worth solving.

#### F-07 — Neither document asks what a better configuration is worth

**[Missed by both]**  — confidence 90%

The review built a five-stage evaluation programme to determine whether configurations can be distinguished, and never computed the economic spread between a median configuration and an optimal one. **[OPINION]** This is precisely the error the same reviewer flagged in a separate memo — an asset whose value is never stated should be carried at zero — and then repeated three days later.

If the spread is worth £2 a month to a user, no interface justifies its own build cost. If it is worth £200 a month, the interface question is worth answering properly and the £7,000 experiment is cheap. **The measurement is one day's work and it should precede everything, including Stage 0.**

- **Would change my mind** — Nothing — this is a gap, not a claim. It gets closed by measuring, not by arguing.

#### F-08 — "Cross-model calibration is the only durable moat" is a weak claim

**[Overstated]**  — confidence 76%

Calibration data decays as fast as models ship, is replicable by anyone with an API budget, and is the kind of thing a provider may publish for free. A fast-decaying, cheaply-replicable dataset is a treadmill, not a moat.

**[INFERENCE]** The stronger candidates the review walked past: a task suite with ground truth that is genuinely expensive to build, and the accumulated corpus of `(task, objective, config, outcome)` tuples contributed by users — which competitors cannot replicate without those users, and which improves with every run. That is a data network effect and the review did not identify it.

- **Would change my mind** — Evidence that calibration results are stable across model versions. If a config's relative ranking survives three model generations, the treadmill argument weakens considerably.

#### F-09 — The crossover objection, the F-R arm, and the technical corrections

**[Upheld]**  — confidence 93%

Four claims survive adversarial re-derivation without qualification:

- **Carryover is the dependent variable.** A within-subject crossover cannot measure a learning intervention. No washout removes learning without removing the effect. This is correct and it is the most valuable single correction either document contains.
- **The `F-R` arm** — a config file restricted to the game's reachable set — separates gamification from constraint. Without it, a positive result is uninterpretable.
- **`temperature=0` is not determinism**, and replay that re-invokes a hosted model is not replay. Leaderboards built on it are not reproducible.
- **"Only difference: MODE" is false.** Latency, partial fills, reorgs, RPC failure and model refusals exist only in live.

- **Evidence** — "Inconclusive is the modal outcome" also holds, and now has support the review did not supply: at d = 0.3 the corrected design has 34–35% power.

#### F-10 — The review treated cannibalisation as a defect; it may be the go-to-market

**[Missed by both]**  — confidence 64%

The review argued that competent users would take the evaluation harness and abandon the game, and filed that as a risk. **[INFERENCE]** The hardest problem in developer tooling is distribution, not capability. A game is a distribution mechanism with unusually low acquisition cost. A funnel in which players arrive for the game and convert to the harness is not a leak — it is the business, and it is roughly how several developer-tools companies were actually built.

- **Counter-evidence** — Consumer-to-developer funnels convert poorly, and a game audience skews away from buyers. This is a hypothesis, not a finding — hence the low confidence.

- **Would change my mind** — Ship the harness with a game-shaped onboarding and measure conversion to a paid tier. Six weeks.

## Review the review

Where the five named disciplines would agree, and where they would not.

| Section of the review | Verdict | Who objects, and why |
| --- | --- | --- |
| **Domain noise argument** | **[Retracted]** | **Systems engineer** objects first: the brief specifies a simulator and the reviewer analysed live feedback. **Quant** objects second: the effect size was asserted, not derived. |
| **Experiment redesign** | **[Overstated]** | **Behavioural scientist** endorses the crossover critique enthusiastically and then fails the arithmetic. Also objects that ICC was assumed, that no pilot was specified, and that no SESOI was ever numerically defined. |
| **"Five companies"** | **[Overstated]** | **VC** objects: every company decomposes into N companies under slicing. The useful question is whether the coupling is load-bearing, and on that the reviewer's own table answers yes for two of five and no for three. |
| **Game design critique** | **[Overstated]** | **Product founder** objects hardest: poker, stealth games and roguelikes all falsify "correct play is inaction, therefore no game". The reviewer generalised from a genre assumption. |
| **Architecture review** | **[Upheld]** | No objections. **Systems engineer** would add: no observability, no cost ceiling per run, no config schema versioning — three more gaps the reviewer missed. |
| **Economics and pay-to-win** | **[Upheld]** | **VC** agrees on structure, objects that no market size, no willingness-to-pay and no comparable were offered anywhere. A memo with no TAM is not an investment memo. |
| **Multiplayer and anti-cheat** | **[Upheld]** | No objections. Correctly borrowed from competitive-ML leaderboard design, including its known failure modes. |
| **Kill criteria** | **[Overstated]** | Two of six are invalid: the autotuner gate (F-06) and the `G ≈ F-R` gate, which the reviewer's own results table classifies as a pivot and the conclusion reclassifies as a termination. The day-30 threshold of 15% was invented without a benchmark. |

**[OPINION]** The pattern across the whole document: **the reviewer's technical and regulatory analysis is reliable; the reviewer's quantitative analysis needs checking; and the reviewer's confidence is uncorrelated with which of the two they were doing.** The most confident sentence in the review — the four-orders-of-magnitude claim — is the one that failed.

## First principles rebuild

Ignore every conclusion above. What is actually valuable in here?

### The most valuable problem hidden in the concept

Not "configuration is hard to edit." Configuration files are fine; people edit them all day. The valuable problem is one layer up:

#### The real problem

**Nobody deploying an AI agent can currently state what they want from it in a form that can be measured, and then tell whether a change helped.**

Every part of that is broken: the objective is implicit, the evaluation is anecdotal, the comparison is uncontrolled, and the answer changes silently every time a model ships. The configuration interface is the visible symptom. The absent feedback loop is the disease.

**[INFERENCE]** Framed that way, the game is not the product and neither is the config compiler. The product is **a way to declare what good means and get an honest, repeatable answer about whether you are getting it.** Game mechanics are one candidate interface for the declaring part — a hypothesis about the UI, not the company.

### The smallest product that tests it

A harness that takes two configurations and a task set, runs both on paired seeds, and returns a difference with a confidence interval. No village, no economy, no progression, no chain. **That is roughly a week of work and it is the only artifact that every downstream question depends on.**

| Window | What can actually be tested | Cost |
| --- | --- | --- |
| **1 day** | **Economic spread.** Take one real workload. Run a deliberately bad config, a median config and a hand-tuned config. Measure the gap in quality, cost and latency, and convert it to money. This is the number both documents omitted, and it gates everything. | £40 |
| **1 week** | **Variance floor plus ICC.** Sample 40 configs across the IR, paired seeds, n trials. Get the between/within variance ratio and the intra-class correlation the experiment design needs. Also: ten-person paper playtest of counterfactual skip feedback — is selectivity legible as skill? | £400 |
| **30 days** | **Human necessity and attribution.** Automated search against a human baseline at equal trial budget. Then the three-arm study: game, config file, config file restricted to the game's reachable set. Powered for d ≈ 0.5 at the corrected sample sizes. | £5,400 |
| **90 days** | **Transfer, durability, and the only commercial question.** Transfer to a neutral interface on a new workload; day-30 return; and fifty real users with a price attached. **[OPINION]** The revenue test is more informative than all four experiments combined and neither document scheduled it inside 90 days. | £9,000 |

## Company map

Of the five the review identified, how many are real?

| Candidate | What it actually is | Regulatory risk | Execution risk | Verdict |
| --- | --- | --- | --- | --- |
| **Evaluation & objective layer** | **A real business.** Recurring need, measurable value, compounding proprietary data | None | Medium — crowded, and the hard part is the task suite | **[Build]** |
| **Configuration interface** | **A feature of the above.** Valuable, not severable — a config UI with no measurement is a settings panel | None | Low | **[Build, inside]** |
| **The game** | **A distribution channel, and a hypothesis.** Possibly the cheapest acquisition mechanism available to a dev tool | Low, once money is out | High — unvalidated, and game design is its own craft | **[Test cheaply]** |
| **Agent operating system** | **A consequence, not a plan.** You get here by the first business succeeding, never by aiming at it | None yet | Very high if pursued directly | **[Defer]** |
| **Trading / execution / custody** | **A distraction that carries the entire legal surface.** Adds no experimental value the simulator does not already provide | **Severe** — custody, promotion, licensing, app-store policy, age gating | Very high | **[Cut]** |

**[INFERENCE]** One real business, one feature of it, one testable hypothesis, one deferred consequence, one cut. **The review's "five companies" framing was rhetorically effective and analytically loose** — the count is not the point, the coupling is, and only one coupling is genuinely load-bearing: real money forces variance suppression while the game requires variance. Remove the money and four of the five conflicts evaporate at once.

## Human behaviour

"A player who changes a stat and watches an outcome is watching chance, and will form a belief anyway." Is it true, how big is it, and does it matter?

**[INFERENCE]** **The direction is well established; the magnitude here is unmeasured; and it does not kill the idea, because every adjacent industry already engineers around it.**

Superstitious conditioning under partial reinforcement, illusory correlation and the illusion of control are among the more robust findings in behavioural psychology — people reliably extract structure from noise when reinforcement is intermittent and agency is salient. Both conditions hold here. **[OPINION]** So the reviewer's instinct was sound and the reviewer's confidence was not: nobody has measured how strong the effect is when the interface is honest about uncertainty, and that is the only version that matters.

### How five adjacent categories handle exactly this

| Category | Same problem? | How it is solved | Transferable here |
| --- | --- | --- | --- |
| **Games** | Yes — RNG in combat and loot | Deterministic visible stats, damage numbers, practice modes, seeded trials. Players reason about expected value because the game shows it | **Directly.** Show the interval, not the draw |
| **Education platforms** | Yes — did the study method work? | Immediate correctness feedback on many small items; spaced repetition aggregates over hundreds of trials rather than one | **Directly.** Many small workloads beat one big outcome |
| **Autotuners** | Solved by construction | The human never sees a single draw; the optimiser aggregates and reports a posterior | **Yes** — and this is the strongest argument for automating the search layer |
| **Visual programming** | Partly — abstraction hides mechanism | Deterministic execution, inspectable intermediate state, step-through | **Yes.** The compiled config must be visible on demand, or the abstraction is a black box |
| **No-code** | Yes, and largely unsolved | Mostly it is not solved — users build fragile systems and cannot tell why they break. The category's central weakness | **As a warning.** This is the failure mode the Village walks into by default |

**Conclusion:** the effect is real, the fix is known, and the fix is already in the brief. Run the configuration many times in simulation, report an interval, and never show a single outcome as evidence. **[OPINION]** A product that shows confidence intervals where competitors show a number would be differentiated on honesty — which, in a category where nobody can currently tell whether anything works, is a positioning and not just a nicety.

## The evaluation layer

Is it the real asset? Does that make the game unnecessary? Is there a moat?

**Correct, but under-specified.** "Evaluation" is three separable things and only one of them is scarce.

- **The runner** — executes configs on paired seeds and computes statistics. Genuinely easy. A competent engineer builds it in a week and it is not a moat.
- **The task suite with ground truth** — expensive, slow, domain-specific, and the thing everyone underestimates. Real but replicable with money.
- **The objective layer** — how a user says what "good" means, including trade-offs they have never articulated. **[INFERENCE]** Scarce, unsolved, and the actual product.

**Does this make the game unnecessary?** No, and the question is miscast. The game is a candidate interface to layer 3. Nobody has a good interface for objective specification — the state of the art is a YAML file with a weights dictionary, which is exactly the artifact this concept is reacting against. **[OPINION]** The concept's instinct is right and its aim is one level too low: it targeted parameters when it should target objectives.

### Moat, honestly assessed

#### Weak

- **The runner.** A week of work.
- **Cross-model calibration.** Decays monthly, replicable with an API budget, possibly published free by providers.
- **The game itself.** Copyable in a quarter once the mechanics are visible.

#### Strong, if earned

- **The outcome corpus.** Every `(task, objective, config, outcome)` tuple contributed by a user. Improves with scale, cannot be bought.
- **Portable objective definitions.** Once a customer's definition of good lives here, switching models is cheap and switching platforms is not.
- **Held-out benchmarks** with verified provenance, if the community contributes tasks.

## The autotuner threat

Could automation beat humans completely — and if so, does that end the product or change the customer?

| Method | Fit to this problem | Beats a human? |
| --- | --- | --- |
| **Bayesian optimisation** (GP / TPE) | **Excellent.** Built for expensive evaluations in ≤ 20 mixed dimensions — precisely this shape | Very likely, given ~100+ evaluations |
| **Multi-armed bandits** | **Good** for discrete choices (model tier, tool set) under a live budget | Likely on the discrete subset |
| **Evolutionary / genetic** | Fine but sample-hungry; wins where the space is large and non-smooth | Likely with budget, inefficiently |
| **Reinforcement learning** | **Poor fit.** Needs orders more samples than this problem justifies | Not at realistic budgets |
| **LLM-driven search** | **Promising.** Reads the task description and proposes configurations, exploiting priors a numeric optimiser has no access to | Plausibly, and it scales with model quality |

**[INFERENCE]** **Yes. Automation will very likely beat humans at parameter search**, and treating that as anything other than the default expectation is wishful. Every domain with a clean objective has gone this way.

#### But that changes the customer, not the viability

Search needs an objective, a task distribution, a cost ceiling and a definition of unacceptable failure. All four are supplied by a human, none is automatable, and all four are currently specified through hand-edited files by people who find it difficult.

**If the autotuner wins, the product is: a game-like interface for declaring what you want, an optimiser that finds it, and an evaluation layer that proves it.** That is a better company than the one in the brief — narrower, more defensible, and aimed at a buyer with a budget rather than a player with a wallet.

**[OPINION]** The review's Stage 0b is worth running, and its kill gate should be replaced with a routing gate: if search wins, go left; if humans win, go right. Either direction has a product. That is the opposite of a termination.

## Experiment audit

Each of the five proposed experiments, checked for validity, power, breaking assumptions, and whether a cheaper version exists.

| Experiment | Valid? | Powered? | What breaks it | Cheaper version |
| --- | --- | --- | --- | --- |
| **Variance floor** | **[Yes]** | N/A — a variance estimate, not a test | Choosing K configs non-randomly; too few seeds; a task suite whose own noise dominates. Also: the 2× threshold is arbitrary and undefended | Already cheap. **Add:** have it output the ICC, which the main study needs and which the review assumed instead of measuring |
| **Human necessity** | **[Redefine]** | Adequate as a comparison of maxima | The kill gate itself (F-06). Also "equal trial budget" is ill-defined — a human's 50 trials over an hour are not an optimiser's 50 | Same cost, different consequence: make it a **routing** gate, not a termination gate |
| **Attribution (F-R)** | **[Yes — best idea in the review]** | **[No]** — corrected N is 117–204, not 104 | IR parity failing silently; demand characteristics, since participants cannot be blinded; experimenter allegiance in scoring | **Three arms, not four** — generate the random arm by script. £5,324 |
| **Transfer** | **[Yes]** | Inherits Stage 1's N; underpowered if Stage 1 is | Attrition between sessions is highest exactly where the effect is; 48 hours may be too short to separate teaching from short-term recall | Run it at day 7 instead of 48 hours. Same cost, far stronger claim |
| **Second domain** | **[Yes]** | Not specified — the review gave a cost and no design | Domain selection after seeing Stage 1 results is a garden of forking paths. Pre-register the second domain before Stage 1 reports | Fold a second domain into Stage 1 as a within-subject factor. Nearly free, and it answers generality a quarter earlier |

**Missing entirely from both documents:** a pilot. Every number in the design depends on ICC and on the smallest effect worth caring about, and neither was ever measured. **[OPINION]** Running a 12-person pilot before committing £5,000 is standard practice and its absence is the clearest sign that the experiment was designed to a budget rather than to a question.

## Three budgets

What to build, what to cut, what to test first, and what must never be built.

| Budget | Build | Test first | Cut |
| --- | --- | --- | --- |
| **£10,000** | The harness, the shared IR, a task suite, two interfaces. Nothing else. One person, twelve weeks | **Day 1:** economic spread. **Week 1:** variance floor plus ICC. **Week 2:** paper playtest. **Month 2:** three-arm study at £5,324 | Everything visual. No village, no economy, no art, no multiplayer, no chain |
| **£100,000** | The above, plus a real product around the harness: hosted runs, saved objectives, a comparison view. One engineer besides the founder | The same sequence, then **price it**. Fifty users, a payment form, and the only question that matters: does anyone pay twice | Trading, custody, real money, leaderboards ranking real returns. All of it, permanently |
| **£500,000** | The above, plus the objective-specification interface — the layer the review never identified — and cross-provider calibration as a maintained service. Four people | Whether objective specification is a real interface problem or three sliders. **[OPINION]** Ten user sessions answer this and it should be answered before a penny of the £500k is committed | Consumer acquisition, brand, community, anything with a seasonal content calendar |

#### Never build, at any budget

Custody of user funds. Real-money execution inside a game loop. A public leaderboard of real trading returns. A levelable risk limit. A progression system that gates model access in ranked play. A configuration marketplace.

Each converts a solvable product question into an unsolvable legal or integrity one, and none of them is required to test a single claim in the concept.

## Kill shot

The single strongest reason this project fails. Not the reason the review gave.

#### The one that actually kills it

The prize may be too small to pay for the interface that wins it.

**Every argument in both documents assumes the gap between a mediocre configuration and an optimal one is economically large. Nobody has measured it, and there is a specific reason to expect it is small: providers are actively engineering it away.**

Default settings improve with every model release. Reasoning budget is increasingly managed by the model itself. Context handling is moving inside the provider. The parameter surface this product exists to help people navigate is being narrowed by the same vendors whose models it configures — and a company whose value is proportional to the difficulty of a task that is getting easier every quarter is short a trend it cannot influence.

**[INFERENCE]** This is stronger than the review's noise argument because it does not depend on a domain choice, a feedback channel, an interface, or an experiment. It survives every fix proposed in either document. And it is the one thing measurable in a single day, which makes ignoring it for two rounds of analysis the most expensive omission in this exchange.

**The honest version:** if the spread between median and optimal configuration is worth less than a few tens of pounds per user per month, then the game, the harness, the objective layer and the whole strategy are competing for a prize that cannot fund them. **[OPINION]** Measure it first. Everything else is conditional on the answer and nothing else should be built before it exists.

## The billion-dollar version

Assume the core insight is correct. What does this look like in ten years?

It is not a game, and it is not a configuration tool. **It is the layer where organisations declare what they want from autonomous systems, and where that declaration is continuously tested against reality.**

- **The platform** is the objective definition. A portable, versioned, machine-readable statement of what good means for a given job — quality, cost, latency, and the failures that are never acceptable. Today that lives in someone's head and partly in a prompt. In ten years it is an asset an organisation owns, audits and carries between vendors.
- **The moat** is the outcome corpus: every configuration ever run against every objective, with results. It compounds, it cannot be bought, and it makes each new customer's first answer better than the last customer's.
- **The network effect** runs through benchmarks. Customers contribute tasks to keep their own definitions honest; the shared suite gets harder and more representative; a result on it becomes the thing people cite. Whoever holds the benchmark holds the definition of good, and the definition of good is what vendors optimise toward.
- **The regulatory tailwind** the concept never mentions: as agents take consequential actions, someone will have to demonstrate that a deployed system met a stated standard. A platform that already holds the objective, the evidence and the audit trail is positioned for that, and most of the category is not.

**[OPINION]** The game's role in that story is small but real: it is how the first thousand people learn that configuration is measurable at all. That is a legitimate wedge. It is not the company, and mistaking it for the company is the most likely way this ends.

## Highest-EV next action and calibrated probabilities

### The next action, in order

- **One day, ~£40.** Measure the economic spread between a bad, median and tuned configuration on one real workload. This is the kill shot and it is unmeasured. **Nothing else should start before it finishes.**
- **One week, ~£400.** Variance floor, and make it output the ICC. Plus a ten-person paper playtest of counterfactual skip feedback.
- **One month, ~£5,300.** The three-arm study at corrected sample sizes, with the second domain folded in as a within-subject factor.
- **Not in this sequence at all:** the village, the economy, real money, the chain.

| Question | Probability | Definition and reasoning |
| --- | --- | --- |
| **Project succeeds** | 7% | Defined as: an entity descended from this concept reaches £10M ARR or a £100M+ outcome within seven years. Base rate for a pre-product concept is 1–2%; raised for an unusually rigorous operator and a timely category; held down by zero demand evidence, zero revenue, an unmeasured prize and a well-funded field |
| **The review is wrong** | 30% | Defined as: acting on the review's recommendation would destroy more value than it preserves. Its conclusion is probably right; its stated reasoning is demonstrably not, and a founder who correctly rejected the bad argument might also discard the good recommendation attached to it |
| **Both partially correct** | 63% | The modal world: the domain is a genuinely bad choice for other reasons, the noise argument was the wrong way to say so, the experiment redesign is right in structure and wrong in arithmetic, and the real constraint is economic rather than statistical |
| **At least one more material error remains in this audit** | 70% | Two consecutive documents by the same author, each finding substantial errors in the last. The base rate for a third is not low, and nothing in this process has yet involved an adversary who is not me |

These are not a partition — they are four separately defined quantities and do not sum to 100.

**What this audit is.** An adversarial re-derivation of a review written by the same system three days earlier, from the same brief, with no new information. Every quantitative claim was recomputed from scratch rather than carried forward; where the audit and the review disagree, the audit's figure was checked against a published reference table and the review's was not.

**What it is not.** Independent. The single most important line in it is the last row of the table above: **a system auditing itself found three retractions on the second pass, and the honest expectation is that a third pass would find more.** That is an argument for an outside reviewer, not for another round of this. Before any money moves, have the economic-spread measurement and the corrected sample sizes reproduced by someone with no stake in the answer.

**Claim labels.** **[FACT]** is checkable against the brief or a reference. **[INFERENCE]** is derived, with the derivation shown. **[OPINION]** is judgement and should be argued with. Confidence percentages are subjective calibration, not measurements, and the author's confidence has already been shown to be uncorrelated with correctness on quantitative claims.
