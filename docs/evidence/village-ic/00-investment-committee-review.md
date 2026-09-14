# AI Agent Village — Investment Committee Review

**Date:** 2026-09-13
**Roles assumed:** Principal Systems Architect · Quant Research Lead · AI Infrastructure Engineer · Game Economy Designer · Product Strategist · VC Investment Committee
**Published artifact:** https://claude.ai/code/artifact/79b742a8-8079-493d-875b-5605a7923350
**Reproducible basis:** `power_and_snr.py` in this directory (stdlib only; `python3 power_and_snr.py`)

**Scope.** Written from the submitted brief alone, with the explicit instruction to
assume no prior knowledge of the project and to assume no facts not supplied. No
code, repository, prototype, user data, financial statement or team composition
was provided or inspected. Claim labels follow the project convention:
**[VERIFIED]** restates the brief, **[INFERENCE]** derives from it with the
reasoning shown, **[OPINION]** is judgement.

**Every quantitative figure in this document is produced by `power_and_snr.py`.**
Its assumptions are stated inline at each use site.

---

A game that compiles into agent runtime configuration, proposed on a memecoin launchpad where 99% of launches fail. The thesis is testable. The domain makes it untestable. That is the whole review.

*Reviewed from the submitted brief only · No implementation inspected · No user, revenue, team or runway data supplied*

## Decision — no, on current terms. Conditional yes on a rewritten scope.

The core thesis — that game mechanics produce better agent configurations than config files — is a legitimate, unresolved empirical question, and nobody has answered it. That is the good news and it is the only good news.

The product proposed to test it cannot test it. **The chosen domain's feedback loop is roughly four orders of magnitude too noisy for a human to learn anything from it**, which means the game will reliably teach superstition rather than skill. Three further couplings — model tier as a purchasable reward, a monotone upgrade loop in a domain where more is not better, and `SKIP` as the correct action in a game that needs action — are each independently sufficient to sink the design as specified.

**What is fundable:** the evaluation harness, at roughly six weeks and under £5,000, in a domain with a fast objective metric. Not the village, and not with real money in it.

## Executive summary

Would I invest? Not on these terms. Here is the arithmetic that decides it.

### The measurement that settles the domain question

**[VERIFIED]** The brief states the launchpad produces 20,000+ launches per day, that ~1% survive and ~99% fail, with high rug risk and high noise.

**[INFERENCE]** Those two numbers fully determine the payoff shape. A 1% hit rate implies a breakeven payoff near 99× stake, which implies a per-position standard deviation near **10× stake** against a mean near zero. That is a lottery, and lotteries are the worst possible teaching environment because the outcome carries almost no information about the decision.

#### Positions required to tell one configuration from another

positions per configuration, to detect a 5% per-position edge at 80% power. A player takes on the order of 10–200 positions in a session — **roughly 6,200 sessions to resolve a single pairwise comparison.**

Assumptions: p(win) = 0.01 as stated, payoff set to the break-even 99:1 multiple, unit stake, independent positions, two-sided α = 0.05, power = 0.80. The most favourable possible framing — comparing hit rates alone and ignoring payoff variance entirely — still requires ~19,800 launches per configuration to detect a 30% relative improvement.

**[OPINION]** This is not a tuning problem. No art direction, onboarding flow or reward schedule closes a four-order-of-magnitude gap between the feedback the player receives and the feedback the player would need. **In this domain, a player who changes a stat and observes an outcome is observing chance, and will form a belief anyway.** The game is, structurally, a machine for manufacturing confident false beliefs about AI configuration.

### Three further couplings, each independently fatal

- **Correct play is inaction.** The brief states capital preservation first, opportunity second, default action `SKIP`. A well-configured agent in a 99%-failure market skips almost everything. The correctly-played game is a screen on which nothing happens.
- **The upgrade loop asserts the opposite of the domain's central truth.** Every mechanic is framed as `+1`. But reasoning budget saturates while its cost does not, and the submitted research context states plainly that more intelligence does not mean more profit. A game in which every upgrade is good teaches "more is better" — the exact belief that costs money here.
- **Model tier is gated behind a levelled stat.** **[INFERENCE]** If PTN unlocks a different model, then two players on the same seed are not running the same experiment, the BUILDS leaderboard is confounded by progression rather than configuration, and any path that converts money into levels converts money directly into model access.

### What I would fund instead

**[OPINION]** The valuable object in this proposal is the thing needed to grade it: a harness that can measure whether one configuration is better than another, a shared intermediate representation both interfaces compile into, and a task suite with ground truth. That is buildable in about six weeks, costs under £5,000 to run a decisive human experiment against, and is worth something whether or not the game works.

My conditional yes is **£150k–£250k**, released against three preconditions: no real money and no custody anywhere in the product; the experiment moved to a domain with a fast, cheap, objective metric; and Stage 0 run and passed before a single participant is recruited. Full terms in §7 and §10.

## The two pieces of feedback

Both are correct. One is understated and one undercounts.

### Feedback #1 — "the evaluation system is the innovation"

**[INFERENCE]** **Correct, and understated in one specific way.** The feedback says that without proof the game produces better configurations, the village is a settings panel with XP. True. But the evaluation system is not only the *proof* — it is the *asset*, and it is in direct competition with the product it validates.

**[OPINION]** Anyone able to read the harness output does not need the game. The game's value therefore concentrates on users who cannot independently verify whether it works. **A market defined by its inability to evaluate your product is hard to retain and uncomfortable to monetise**, because retention then depends on the feeling of progress rather than on progress.

#### The strongest counter-argument, stated fairly

**[INFERENCE]** Every abstraction has this property. Compilers beat assembly despite assembly programmers being able to read the output; spreadsheets beat accounting ledgers. The question is not whether the abstraction hides detail — it is whether it hides the *right* detail. An abstraction is legitimate when the good answers remain reachable inside it, and is a restriction sold as a simplification when they do not.

That reframing is the single most useful thing in this review, because it converts a philosophical argument into a mechanical check: **does the game's reachable configuration set contain the configurations that win?** §6 makes it an experimental arm.

### Feedback #2 — "this is three companies"

**[VERIFIED]** The brief describes gameplay and progression, a configuration compiler, a runtime with safety rules, real execution against real markets, and on-chain integration with a specific launchpad.

**[INFERENCE]** **It is five companies, not three**, and the two the feedback missed are the two that carry the legal exposure.

| Business | Customer | Success metric | Regulator | Iteration speed |
| --- | --- | --- | --- | --- |
| **Trading game** | Consumer player | Day-30 return rate | App stores | Days |
| **Configuration platform** | Developer / operator | Config quality delta | None | Weeks |
| **Agent operating system** | Platform team | Uptime, safety, portability | None yet | Months |
| **Financial service** | Account holder | Return, capital preserved | FCA / SEC / MiCA | Quarters |
| **Execution infrastructure** | Itself | Fill quality, MEV exposure | The chain | Seconds |

**[INFERENCE]** The decisive conflict is not resourcing, it is **opposed objective functions**. A game is tuned to produce variance, because variance is what engagement feels like. A custody-and-execution service is tuned to suppress variance, because capital preservation is the mandate the brief itself sets first. These are the same dial turned in opposite directions by two of the five businesses, and no amount of team size resolves it.

**[OPINION]** The recommendation is not "sequence them". It is: keep the configuration platform, delete the financial service and the execution infrastructure outright, run the game as a simulation-only interface on top of the platform, and treat the agent OS as a consequence of the platform succeeding rather than as something to build.

## Twenty-five risks, ranked

Ordered by severity. Severity is judgement, not measurement. Eleven are Critical, which is an unusually high proportion and is itself a finding.

| # | Category | Risk | Why it bites | Mitigation | Severity |
| --- | --- | --- | --- | --- | --- |
| 1 | Behavioral | **The domain cannot teach.** Outcome variance swamps configuration effect by ~10⁴ | Players form confident beliefs from noise; the product's core claim inverts | Move the learning loop to a fast-metric domain. Not fixable in place | **Critical** |
| 2 | Product | **Correct play is `SKIP`** | A well-played session is an empty screen; engagement requires playing badly | Make selectivity the scored skill and show counterfactuals on skips | **Critical** |
| 3 | Product | **Monotone upgrades teach "more is better"** | False in this domain; the loop trains the belief that loses money | Hard budget constraint, opposing stats, discoverable diminishing returns | **Critical** |
| 4 | Economic | **PTN gates model tier**, so money buys a better model | Direct pay-to-win; leaderboards become meaningless; spend becomes the strategy | Model choice is a costed config dimension, never a progression unlock | **Critical** |
| 5 | Legal | **Custody + execution + returns leaderboard + paid upgrades** | Plausibly regulated activity in UK, EU and US simultaneously, plus app-store real-money policy | Remove real money entirely. Simulation-only pre-evidence | **Critical** |
| 6 | Behavioral | **Gamified risk stat.** RSK is levelled like any other upgrade | A risk limit a player levels past is an incident waiting for a date | Account-level caps the game cannot address. Architectural, not policy | **Critical** |
| 7 | Research | **Crossover design measures away the effect it tests** | If the game teaches, learning carries into the second arm — carryover *is* the effect | Between-subjects for the primary contrast. See §6 | **Critical** |
| 8 | Technical | **"Only difference: MODE" is not true** | Latency, partial fills, reorgs, RPC failure, model refusals and rate limits exist only in live | Claim same state machine, not identical behaviour. Fault-inject in sim | **Critical** |
| 9 | Technical | **`temperature=0` is not determinism** | Replay that re-calls the model is not replay; leaderboards are unreproducible | Record and replay model responses; hash the transcript | **Critical** |
| 10 | Product | **Five companies, one team** | Opposed objective functions between game and custody | Cut to one. §2 | **Critical** |
| 11 | Research | **Nobody has asked whether a human should configure this at all** | If random or Bayesian search beats every human in both arms, the category is autotuner, not game | Stage 0b. Two days, ~£200 | **Critical** |
| 12 | Research | **N=36 detects only d ≈ 0.93 between-subjects** | An interface effect that large is implausible; the study is built to return "inconclusive" | Repeated-measures within arm. See §6 for the design that fits the budget | **High** |
| 13 | Research | **A game win may be constraint, not gamification** | Fewer bad options beats freedom — and that product is just better defaults | Add a form arm restricted to the game's reachable set | **High** |
| 14 | Technical | **No shared intermediate representation stated** | Without one the two arms differ in interface *and* in what is expressible; the thesis is untestable | One IR, content-addressed, both interfaces compile to it | **High** |
| 15 | Technical | **PTN collapses three parameters onto one axis** | Budget, context and model tier have different cost curves; the optimum may be unreachable | Measure reachability before claiming the abstraction is lossless | **High** |
| 16 | Technical | **No key custody model** | Real on-chain execution means private keys; nothing in the brief addresses this | Do not hold keys. Follows from removing real money | **High** |
| 17 | Technical | **Provider drift** silently invalidates every calibration | Stored configs, leaderboards and stat semantics all decay on each model release | Pin versions; re-run calibration on release; budget it as permanent cost | **High** |
| 18 | Economic | **Token spend is a real cost disguised as a stat** | PTN costs money per call; nobody has said whose | Metered compute, shown in the UI in currency as well as XP | **High** |
| 19 | Economic | **VILLAGES leaderboard publishes investment returns** | A public ranking of real trading performance is a financial promotion | Rank simulation performance only | **High** |
| 20 | Product | **The harness cannibalises the game** | Competent users take the measurement layer and leave | Sell the harness; let the game be the on-ramp to it | **High** |
| 21 | Behavioral | **Survivorship in community knowledge** | The 1% who won broadcast their builds; the meta becomes folklore | Rank on held-out seeds, publish confidence intervals, never bare scores | **High** |
| 22 | Technical | **Deterministic seeds are solvable offline** | Published seed plus deterministic sim means the BUILDS board ranks compute, not insight | Private held-out seeds, server-side scoring, submission limits | **High** |
| 23 | Product | **Novelty read as retention** | Any new interface wins for two weeks | Day-14 and day-30 unprompted return as the reported number | **Medium** |
| 24 | Economic | **A config marketplace collapses** | Configurations are zero-marginal-cost information goods; the market clears on first resale | Sell verified results and reputation, never the artifact | **Medium** |
| 25 | Legal | **Age gating** on a product shaped like speculation | Game framing attracts minors; real-money mechanics do not tolerate them | Follows from removing real money | **Medium** |

## Architecture review

What scales, what breaks, what is missing.

### What scales — and this part is genuinely good

**[VERIFIED]** The brief specifies that the model never controls exposure, that position size is capped *after* the model responds, and that timeout, parse failure and malformed output all resolve to `SKIP`.

**[OPINION]** This is the correct architecture and most teams do not get it right. The language model is an advisor whose output is clamped by code it cannot influence, and every failure path is fail-closed. Combined with one state machine serving both modes, it is a stronger safety foundation than the rest of the design deserves. **Keep all of it.** It transfers unchanged to any domain.

### What breaks

#### 1 — Simulation and live are not the same system

**[INFERENCE]** The brief claims the only difference is `MODE`. Live mode additionally contains network latency, partial and failed fills, mempool ordering and MEV, chain reorganisations, RPC outages, nonce collisions, gas spikes, provider rate limits and model refusals. A simulation that reproduces none of these produces a configuration tuned to a world that does not exist. **The defensible claim is "one state machine, one code path" — and the fault classes above must be injectable in simulation, or the sim-to-live gap gets discovered in production.**

#### 2 — Determinism is asserted where it does not hold

**[INFERENCE]** Temperature zero reduces sampling variance; it does not make a hosted model deterministic across versions, infrastructure or batching. If replay re-invokes the model, replay is not deterministic and the leaderboard is not reproducible. The fix is standard and cheap: record every model response against a content hash of the request and replay from the record. Only then is `MODE` genuinely the difference.

#### 3 — The stat compiler is lossy in an unstated direction

| Stat | Compiles to | Why it is a problem |
| --- | --- | --- |
| **PTN** | `thinkingBudget: 512 → 1500 · contextWindow: ? · modelTier: Opus 5 → Fable 5.1` | Three parameters, three different cost curves, one axis. If the best configuration is a large thinking budget with a small context, the game cannot say it. |
| **SPD** | `pollIntervalMs: 3200 → 1200` | Clean and one-dimensional. Also monotone in cost: faster polling is strictly more expensive, which the upgrade framing hides. |
| **RSK** | `positionSizeEth: 0.01 → 0.03` | The one mapping that must never be a levelled stat. A risk limit the player can upgrade past is a control the system does not have. |
| **GAS** | `slippageBps: 150 → 60` | Framed as an upgrade but it is a constraint: tighter slippage means more failed fills. "Better" here is workload-dependent, and the game asserts it is not. |

**[OPINION]** Two of the four mappings are presented as strict improvements when they are trade-offs, and one collapses three dimensions into one. **This is where the product is most likely to be quietly wrong**, because it will look like it works while excluding the answers that matter.

### What is missing

- **A shared intermediate representation.** Without one, the thesis has no experiment and the platform has no product.
- **Recorded-response replay.** Determinism is claimed and not implemented.
- **Cost accounting in the player's units.** Every stat has a price per call; none is shown.
- **Account-level circuit breakers** separate from per-trade caps: daily loss limit, consecutive-loss halt, manual kill.
- **Key custody** — entirely absent, and the single largest security and legal exposure in the design.
- **A counterfactual engine.** If `SKIP` is the dominant action, the player learns only from what would have happened. Simulation can compute that; live cannot.
- **Per-model capability calibration.** Stat semantics are assumed portable across models and are not.
- **An audit log** binding config hash, model version, seed, transcript and outcome. Without it no leaderboard result is defensible.

## Game design review

Does the village improve decisions, or only engagement?

**[INFERENCE]** **On the design as specified: only engagement — and it actively degrades decisions.** The reasoning is structural rather than aesthetic, so better art does not change it.

### Why, in three steps

- **Games require dense, prompt, attributable feedback. The domain supplies sparse, delayed, unattributable feedback.** The designer therefore has to fabricate a feedback layer — XP, levels, unlocks — that fires on a schedule the game controls rather than on the truth. From that moment the player is being trained on the fabrication.
- **The fabricated layer is monotone.** Everything is `+1`. Reality is not: thinking budget saturates, tighter slippage costs fills, faster polling costs money. The player learns a monotonicity that does not exist.
- **The correct action has no representation.** `SKIP` produces no event, no number and no progress. A game that cannot reward its own optimal action will be played sub-optimally by design.

### What would have to be true for the village to improve decisions

- **A hard budget the player allocates.** Not "earn XP, spend on upgrades" but "you have this much compute per run; where does it go?" Trade-offs must be forced, not discovered optionally.
- **Non-monotone stats with discoverable optima.** Levelling PTN past its saturation point must visibly hurt. That is the lesson worth teaching and it is the one the current design forbids.
- **Counterfactual feedback on skips.** "You skipped 41 launches; 40 would have lost, one would have returned 12×, and your configuration would not have caught it." This is the only mechanism that makes selectivity legible as skill.
- **Confidence intervals on every result.** A bare number in a noisy domain is a lie with a decimal point.
- **Repeated paired-seed runs before any stat change is graded.** Otherwise the grade is noise.

**[OPINION]** That list describes a constrained-optimisation puzzle with an explicit uncertainty display — closer to a factory or logistics game than to an idle progression game. It is a legitimate and possibly good game. It is not the game in the brief, and it would not survive the current domain either, because counterfactuals require a simulator with ground truth.

### The two leaderboards do different jobs, and only one is defensible

#### BUILDS — keep

- Same seed, same market, same conditions, configuration is the only variable.
- This is a real measurement instrument and the best idea in the brief.
- Requires held-out seeds and equal budgets to mean anything. See §8.

#### VILLAGES — cut

- Ranks real-world performance in a domain with ~1% survival.
- At realistic sample sizes it ranks luck, then attributes it to skill.
- Publishing it is a financial promotion, and believing it is the superstition risk made social.

## Evaluation framework

The strongest available proof that the game produces better configurations — and a redesign of the proposed experiment, which as specified cannot return the answer it is looking for.

### First, decompose the claim

"Humans configure AI systems more effectively through game mechanics than through configuration files" is seven separable claims wearing one sentence. Each has a different cost and a different consequence.

| ID | Claim | If false |
| --- | --- | --- |
| C1 | **Variance.** Configuration choice materially moves outcomes | Everything downstream is moot. Terminate |
| C2 | **Necessity.** A human beats cheap automated search at the same budget | The product is an autotuner, not a game. Pivot |
| C3 | **Reachability.** Good configs exist inside the game's expressible set | The abstraction is a restriction. Fix the mapping |
| C4 | **Efficacy.** Game users reach better configs than form users in equal time | The interface is decoration |
| C5 | **Attribution.** The advantage is the game, not the smaller option space | Ship better defaults. Far cheaper than a game |
| C6 | **Transfer.** The advantage survives into a neutral interface on a new workload | The game is a crutch. A tool, not a platform |
| C7 | **Durability.** It survives past novelty, at day 30 | You measured novelty |

### What is wrong with the proposed design

#### The crossover destroys the effect it measures

**[INFERENCE]** A within-subject crossover assumes no carryover between arms. If the game *teaches* — which is the hypothesis — a participant who plays it first carries that learning into the config-file arm and inflates the control. **Carryover is not a nuisance parameter here; it is the dependent variable.** A washout period cannot remove learning without also removing the effect. This is the most serious methodological error in the submission.

#### The sample size is chosen by budget, not by power

#### What N=36 actually buys

| Design | Smallest detectable effect |
| --- | --- |
| Between-subjects, 18 per arm | d ≈ 0.93 |
| Within-subject paired, N = 36 | dz ≈ 0.47 |

Two-sided α = 0.05, power = 0.80. The crossover is the only way N=36 reaches a plausible effect size — which is presumably why it was chosen, and it is invalid for exactly the reason above.

**[OPINION]** An interface change producing d ≈ 0.93 would be one of the larger human-factors effects on record. Designing a study that can only detect it is designing a study that returns "inconclusive" and calls it neutral.

#### Two arms are not enough, and the domain is wrong

Game versus form, with no floor and no ceiling, is uninterpretable: both arms could sit near random, or both near optimal, and the contrast would look identical. And no configuration effect of realistic size is measurable inside a 99%-failure market at any budget — see §1.

### The redesign

**[OPINION]** Run it on **coding-agent tasks with unit-test ground truth**, or any workload with a cheap automatic scorer. Fast, objective, repeatable, and the configuration effect is measurable within a session. Domain generality is a later question and a cheaper one.

#### STAGE 0 — 3 days · ~£300

**Variance floor.** Fix the workload. Sample K configurations across the shared IR. Run each on paired seeds, n trials. Compare between-configuration variance against within-configuration noise.

> **Gate — between-config variance ≥ 2× within-config noise, and best-minus-median ≥ the pre-registered smallest effect worth caring about. Otherwise terminate: no interface can help.**

#### STAGE 0b — 2 days · ~£200

**Human necessity.** Nobody has proposed this and it may be the highest-value two days in the plan. Run random search and a simple Bayesian or coordinate search under the *same trial budget a human gets*.

> **Gate — if automated search reaches the 95th percentile of the human-achievable range within a human's trial budget, humans are not the right configurers. The product is an autotuner. Pivot or terminate.**

#### STAGE 1 — ~4 weeks · ~£4,700

**Efficacy, between-subjects, four arms.** `G` game · `F` config file · `F-R` config file restricted to the game's reachable set · `R` random configs as floor. A small expert-configured reference gives the ceiling. Each participant completes six workloads, analysed with a mixed-effects model and participants as random intercepts.

**The `F-R` arm is the most important addition in this review.** It separates "the game teaches" from "you removed the bad options". If `G` ≈ `F-R` > `F`, the effect is constraint, and the correct product is better defaults — which costs a fraction of a game to build.

> **Gate — pre-registered primary contrasts are G vs F and G vs F-R, Bonferroni-corrected. Everything else is secondary and BH-corrected.**

#### STAGE 2 — +1 week · ~£900

**Transfer.** At least 48 hours later, the same participants configure a *new* workload in a *neutral* interface neither arm has seen. This is the teach-versus-crutch test the brief correctly identified, and it is the primary commercial claim: in-game advantage alone supports a tool; transfer supports a platform.

> **Gate — transfer advantage must survive with the same pre-registered effect size. Absence of transfer is a positive finding, not a failure: it says ship the tool and drop the platform story.**

#### STAGE 3 — day 14, day 30

**Durability.** Unprompted return plus a re-test on held-out workloads. Any interface wins for two weeks; report day 30 or report nothing.

#### The budget works — but only under the redesigned structure

| Design | Participants | Cost | Verdict |
| --- | --- | --- | --- |
| As proposed — crossover, N=36 | 36 | £1,640 | Invalid: carryover is the effect |
| Two arms, independent, d=0.5 | 128 | £5,820 | Valid but uninterpretable — no floor, no attribution |
| Four arms, independent, d=0.5 | 308 | £14,000 | Valid, over budget by ~3× |
| **Four arms, 6 workloads each, ICC 0.4** | 104 | £4,730 | **Valid and inside £5,000** |

£37.50 per participant (90 minutes at £25/hour) plus £8 compute. Bonferroni α = 0.025 for two primary contrasts, power = 0.80, d = 0.5. The intra-class correlation of 0.4 is an assumption, not a measurement — Stage 0 must estimate it, and at ICC 0.6 the requirement rises to ~104 participants across four arms at similar cost. **If Stage 0 returns a higher ICC or a smaller effect, the honest number is £12,000–£20,000, and the plan should say so in advance rather than discover it.**

### Pre-registration commitments

- **One primary endpoint**, named before data collection: held-out task-suite score at a fixed compute budget.
- **A mechanical IR-parity check** proving what each arm can express, run and published before recruitment.
- **Automated, blind scoring.** Participants cannot be blinded to arm, so measure and report demand characteristics explicitly.
- **Attrition under 15%**, with the handling rule fixed in advance.
- **"Inconclusive" is the modal outcome.** Decide now whether you would fund the larger replication, and write down the number.
- **Publish the negative result** if it is negative. It is the cheapest credibility available to a pre-revenue company.

### How to read each outcome

| Result | What it means | What you do |
| --- | --- | --- |
| Stage 0 fails | Configuration does not move outcomes | Terminate. £300 and three days |
| Stage 0b fails | Search beats humans | Build the autotuner. Different company, possibly a better one |
| G ≈ F-R > F | The win is constraint, not gamification | Ship opinionated defaults. Do not build a game |
| G > F-R, no transfer | The game is a real but non-teaching interface | A tool business. Price it as one |
| G > F-R, transfer holds | The thesis is supported | This is the outcome worth £1M+. Replicate in a second domain immediately |
| Inconclusive | The most likely single outcome | Execute the pre-written decision. Do not re-analyse until one works |

## Economics

Monetisation, pay-to-win, and the business model that survives the legal review.

| Model | Pay-to-win risk | Regulatory exposure | Verdict |
| --- | --- | --- | --- |
| **Sell stat upgrades** | Total — PTN gates model tier, so money buys intelligence | Loot-box scrutiny; app-store policy | **Reject** |
| **Performance fee on trading** | None | Regulated investment activity in most jurisdictions | **Reject** |
| **Sell configurations** | High | Low | **Reject** — zero-marginal-cost good, clears on first resale |
| **Cosmetics only** | None | None | **Keep** — leaderboard-safe, low ARPU |
| **Metered compute** | None if ranked play is budget-equalised | None | **Core** — honest, because PTN genuinely costs tokens |
| **Subscription: harness, benchmarks, verified results** | None | None | **Core** — this is the actual product |

**[INFERENCE]** **Every monetisation path that touches trading is either pay-to-win or regulated.** Removing real money does not weaken the business model — it is the step that makes a clean one available. What remains is a metered compute account with a game-shaped interface on top and a paid evaluation layer underneath, which is a recognisable and unexotic software business.

#### The rule that keeps ranked play honest

Ranked BUILDS entries must be **spend-invariant by construction**: identical compute budget, identical reachable configuration space, identical model access for every entrant. Money may buy cosmetics and unranked convenience. It may never buy a parameter, a tier, a retry, or a trial. The moment spend touches the config space, the leaderboard stops measuring configuration quality and starts measuring wallet size — and with it the company loses the one instrument that made the thesis testable.

## Multiplayer and anti-cheat

Determinism is the feature and the vulnerability.

**[INFERENCE]** **A deterministic simulation with a published seed is a solved game.** Any entrant with compute can brute-force the configuration space offline against the exact scenario they will be scored on. The BUILDS board then ranks compute spend, not insight — which inverts its entire purpose.

#### The design that survives

- **Private held-out seeds.** Entrants submit configurations; the server scores them on N unseen seeds. Public practice seeds are fine and separate.
- **Submission limits.** A private leaderboard leaks through repeated probing. Cap submissions per entrant per window and score on a rotating seed subset.
- **Sybil defence.** Multiple accounts are how probing limits get bypassed. Rate-limit by identity, not by account.
- **Server-side execution only.** A client-computed score is a claim, not a result.
- **Recorded model responses.** Without them, two runs of the same config on the same seed can differ and the board is not reproducible — see §4.
- **Content-addressed configs.** Every entry is a hash over the compiled IR plus model version plus harness version. A score that cannot name what produced it is not evidence.
- **Publish intervals, not points.** In a noisy scorer, ranking on point estimates manufactures a hierarchy out of measurement error.

**[OPINION]** This is the private-leaderboard design that competitive machine-learning platforms converged on, including its known failure mode — people overfit the private set through submission volume. Borrow the design and borrow the countermeasures; do not rediscover them at the cost of the community's trust in the board.

## AI systems review

Model hierarchy, reasoning budgets, and what every future model release costs you.

#### Model tiers are not a ladder

**[INFERENCE]** The design encodes a total order — PTN unlocks a "higher" model. Models are not totally ordered. They sit on a surface trading quality against cost against latency, and which one wins is workload-dependent. **Encoding a Pareto surface as a progression ladder is not a simplification, it is a factual error that the game then teaches to every player.** Model choice belongs in the configuration space as a costed dimension, alongside budget and context, where a player can discover that the cheaper model wins on their workload — which will sometimes be true, and is exactly the insight the product claims to deliver.

#### Reasoning budget saturates; cost does not

**[INFERENCE]** Additional thinking budget buys diminishing accuracy against strictly linear cost and latency. A stat presented as a pure upgrade therefore misrepresents its own parameter. Show the cost curve in the interface. A player who discovers a plateau themselves has learned the single most transferable fact about configuring these systems.

#### Guardrails are never stats

**[OPINION]** The architecture gets this right at the trade level — size is capped after the model responds — and then undermines it at the game level by making RSK a levelled upgrade. Hold the line: a limit a player can level past is not a limit. Guardrails must live below the configuration layer, be unaddressable from the game, and be enforced at the account level as well as per action.

#### Cross-provider semantics are assumed and unmeasured

**[INFERENCE]** A thinking budget of 1,500 does not mean the same thing across providers, or across versions of one provider. Any product claiming to be an operating system for agents must measure that empirically per model and re-measure on every release.

**[OPINION]** This is unglamorous, permanently expensive, and the only durable moat in the entire proposal. Everything else here can be rebuilt in a quarter by a competent team. A maintained, empirically measured calibration of what configuration parameters actually do across the current model fleet cannot, because it is a time-series someone had to be collecting already.

## Roadmap

Every window ends in a gate that can fire. A gate that cannot fire is a milestone, not a gate.

| Window | Build | Gate |
| --- | --- | --- |
| **0–3 months** | Shared IR, evaluation harness, task suite with ground truth, two interfaces. Domain: coding agents, not tokens. Run Stage 0 and Stage 0b in week 2, before anything else is built on top. | Stage 0: config variance ≥ 2× noise. Stage 0b: humans beat cheap search. **Either fails, stop — total cost £500 and one week.** |
| **3–6 months** | Stage 1 four-arm efficacy study and Stage 2 transfer test. In parallel, put the harness in front of 50 unpaid users as a standalone product. | G > F-R on the primary contrast, and transfer survives. **If G ≈ F-R, stop building a game and ship defaults.** Harness: ≥30% of users return in week two. |
| **6–12 months** | Productise whichever arm won. Metered compute plus paid evaluation. Simulation-only game layer if transfer held. Day-30 durability measurement. | **Ten paying users by month nine.** No pilots in lieu, no letters of intent, no design partners who have not paid. |
| **12–24 months** | Cross-provider capability calibration, re-run on every model release. Held-out public benchmarks and verified-result reputation. Second-domain replication of the core finding. | Retention holds past day 90; the effect replicates outside the first domain. Then raise, or reach default-alive. |

**[OPINION]** Note what is absent: no village art, no economy, no multiplayer and no real money in the first six months. All of them are downstream of a question that costs £500 to answer, and every week spent on them before that answer arrives is a week wagered on an untested premise.

## Hostile conclusion

Written to kill the project. What evidence would do it, what evidence would reverse me, and the five experiments that decide which of four things this becomes.

#### Terminate on

- Stage 0 fails — configuration does not move outcomes.
- Stage 0b — automated search matches or beats humans at the same trial budget.
- `G ≈ F-R` — the effect is the smaller option space, and the product is a defaults file.
- No transfer, and day-30 return under 15%. A crutch nobody keeps using.
- Any real-money incident traceable to a gamified risk parameter. One is enough.
- Six months elapsed with the village built and Stage 0 still not run.

#### Double down on

- Transfer holds at d ≥ 0.5 in an adequately powered between-subjects design.
- Game users reach 95th-percentile configurations in under half the trials form users need.
- The effect replicates in a second, unrelated domain.
- Users pay for the harness on its own, without the game attached.
- Measured cross-model calibration turns out to be something nobody else maintains.

### The five experiments that decide what this is

| # | Experiment | Cost | Decides |
| --- | --- | --- | --- |
| 1 | **Variance floor.** Does configuration choice move outcomes at all? | £300 · 3d | Everything, or nothing. `failed prototype` |
| 2 | **Human necessity.** Does cheap search beat people at the same budget? | £200 · 2d | Whether humans belong in the loop. `platform vs autotuner` |
| 3 | **Attribution.** Game versus a form restricted to the same option space. | £4,700 · 4w | Gamification or constraint. `game vs defaults file` |
| 4 | **Transfer.** Does the advantage survive into a neutral interface? | £900 · 1w | Teaching or crutch. `company vs feature` |
| 5 | **Second domain.** Does the finding replicate away from the first task suite? | £5,000 · 6w | Whether it generalises. `platform` |

Experiments 1 and 2 cost **£500 and five days combined** and can terminate the entire project. **[OPINION]** Nothing else in this document should be built before they are run, and the fact that they have not been run while a village, an economy and a launchpad integration are being scoped is the clearest available signal about how the project is currently being prioritised.

### The honest summary

The thesis is real and unanswered, and answering it is cheap. The safety architecture is better than the rest of the design. The BUILDS leaderboard is a genuine measurement instrument and the best idea in the submission.

Against that: **the domain was chosen for how it feels rather than for whether it can produce evidence**, and it cannot. The game loop asserts a monotonicity the submitted research explicitly denies. Real money converts a testable product question into a regulated financial one, for no experimental benefit whatsoever. And the five-company scope means the first thing to fail will be the thing nobody had time to look at.

**[OPINION]** Strip the trading, strip the money, strip four of the five companies, and run a £500 experiment. If it passes, this is worth funding properly. If it fails, it will have failed for £500 in five days, which is the best outcome available to a project whose central claim nobody has yet tested.

**Basis and limits.** Reviewed from the submitted brief alone. No code, repository, prototype, user data, financial statement or team composition was provided or inspected, and no claim in this document should be read as a finding about an implementation. Capital, runway, burn and headcount are not stated anywhere in the material, so every figure in §7 and §10 is conditional and none is executable until those numbers exist.

**Which claims are which.** **[VERIFIED]** restates the brief. **[INFERENCE]** derives from it with the reasoning shown. **[OPINION]** is judgement and should be argued with. Every quantitative result carries its assumptions inline; the domain signal-to-noise calculation in §1 depends on a lottery-shaped payoff implied by the stated 1% survival rate, and a materially less extreme payoff distribution would improve the numbers without changing their order of magnitude.

**On this review's independence.** It was produced by an AI system, at the request of the project's own operator, using no source other than that operator's description of the project. It has had no contact with users, no access to the code, and no adversarial party checking its arithmetic. Before deploying capital, have the §1 and §6 calculations reproduced by someone with no stake in the answer, and weight their disagreement above this document.
