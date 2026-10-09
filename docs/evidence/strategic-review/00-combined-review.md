# Combined Strategic Review — Project Aurum and AI Agent Village

**Date:** 2026-09-13
**Format:** Investment committee memo · founder memo · research review · product strategy review
**Published artifact:** https://claude.ai/code/artifact/d335c697-5990-415e-819f-647236a4c712

**Provenance.** This review was requested with the instruction to assume no prior
knowledge of the project, to assume no facts not supplied in the brief, and to
challenge every assumption. It answers Parts A–G and selects one of six strategic
options. Claim labels follow the project convention: **VERIFIED FACT**,
**INFERENCE**, **SPECULATION**, **OPINION**.

**Independence caveat.** This is not an independent review — see the closing
section. It was produced by the same system that generated much of the analysis
it assesses.

---

Seventeen milestones of research have produced one surviving finding of unstated economic value, and a capability that is worth considerably more than the finding.

## Merge — but not by running both. Kill Aurum's research question and keep its machinery.

[OPINION] Aurum's output is not alpha. It is a **falsification engine** that killed sixteen of its own milestones cheaply and correctly, most recently replacing a 30-day, 51GB programme with a 44-minute, $0 measurement that reached the opposite conclusion.

[INFERENCE] Village's stated fatal gap is that it **has no evaluation loop**. Aurum is an evaluation loop with no product. These are the same company viewed from two ends.

[OPINION] Terminate directional alpha research. Terminate trading inside Village. Keep deterministic replay, governance, audit and the falsification discipline, and point them at agent configuration in a domain with a fast objective metric.

## Audit of the brief itself

Four things in the provided material do not hold as stated. One of them may invalidate the recommended next action.

[VERIFIED] Section 3 states *"Measured spread: 0.60"*. Section 7 states *"Spread: ~0.0013bps"*. These differ by roughly three orders of magnitude and the brief never reconciles them or names a unit for the first.

[INFERENCE] 0.60 is almost certainly price units on the metal, and 0.0013bps is crypto — different instruments, different scales. **But a memo whose central economic claim is carried by an unlabelled number is one unit error away from being wrong in either direction.** Fix before it reaches an investor.

[VERIFIED] Section 8 gives perfect-foresight capture at **300 seconds** against a 10bps round trip, then gives minimum viable horizons of 22–38 minutes.

[INFERENCE] Those two facts say perfect prediction loses money **at horizons up to 300 seconds**, and becomes viable somewhere past ~30 minutes. The unqualified claim is stronger than the evidence and is the kind of sentence a technical diligence process will find.

[VERIFIED] Section 9 proposes running the M93-Zero methodology on XAU/USD and EUR/USD. [VERIFIED] Section 8 shows that methodology requires **trades** (to sign aggressor flow) and **quotes** (to compute markout).

[INFERENCE] The brief never states that the FX tick data contains trades. If it is a quote-only feed — which is common for retail FX and consistent with an 891M-tick, 17-year series — **the recommended highest-EV action cannot be executed as designed.** This is a one-hour schema check and it should happen before anything else in this memo.

[VERIFIED] F-10 is described as *instrument-local, non-directional, small, statistically real*, and it passed a 9/9 out-of-sample sign test with ~1% deviation.

[OPINION] Sign stability at 9/9 is a strong statement about **reality** and no statement at all about **magnitude**. The programme's own central lesson is that these come apart. **An asset with unstated value should be carried at zero** until someone writes the number down.

## Part A · Founder assessment

What survives, what dies, what pivots.

[VERIFIED] Nothing in the provided material mentions a **user, customer, interview, waitlist, revenue, or any person other than the operator.**

[OPINION] Seventeen milestones of rigorous work with zero contact with demand is the single largest risk in this document, and it is larger than every technical risk combined. The research quality is genuinely unusual. It has been aimed at whether something is *true*, and never at whether anyone *wants* it.

#### Survives

- **The falsification discipline.** Pre-registration, kill gates, negative controls, hostile self-audit. Rare, and demonstrably working.
- **Deterministic replay** and SIM/LIVE parity on one state machine.
- **The data-quality instinct** — survivorship audit, artifact detection, unit discipline.
- **The cost-dominates-signal insight.** Correct, and most teams learn it after losing money.

#### Dies

- **Directional alpha research.** Sixteen milestones, zero survivors, and the survivor has no stated value.
- **The order-book thesis** at Aurum's accessible horizons and fee tiers.
- **Cross-sectional equity work** — panel is survivorship-biased.
- **Trading inside Village.** Noise-dominated outcomes plus leaderboards is a machine for manufacturing false confidence.

#### Pivots

- **The eval harness** stops being research plumbing and becomes the product.
- **Governance and audit** stop serving a fund and start serving agent deployment.
- **The domain** moves from markets to coding agents — fast, objective, cheap feedback.
- **The output** moves from "is there an edge" to "did this change help".

## Part B · Aurum

Is it converging toward truth? Are the governance principles working? Is there evidence of self-correction?

### Is Aurum converging toward truth?

[INFERENCE] **Yes, and that is a different thing from converging toward a business.** The trajectory — many candidates, progressively harsher controls, near-total attrition, one small survivor — is exactly what an honest research programme looks like when the underlying effect is absent or tiny. [OPINION] An unfalsifiable programme would have found more, not less, as it went on. Finding less over time is the signature of a working process.

### Are the governance principles working?

[VERIFIED] The stated principles — replayability, auditability, no hard-coded numbers, determinism — are exactly the ones that make the self-corrections in the brief possible. You cannot discover that a prior result depended on a contaminated window unless the window is reconstructible.

[VERIFIED] The brief records the programme: retracting its own cost constant, finding that its own equity panel was survivorship-biased, discovering that snapshots understate activity ~48×, and **replacing a proposed 30-day, 51GB programme with a 44-minute, $0 measurement that reached the opposite conclusion and terminated the milestone.**

[OPINION] Most research organisations, commercial and academic, cannot do this. The capability is transferable to any domain where someone needs to know whether a change helped — which is every domain deploying AI agents right now. **This is the asset. The trading results are the receipt that proves it works.**

### Highest-EV next research

**One hour, then one week, then stop.**

- **Hour 1** — **Check whether FX tick data contains trades** (B-3). If it does not, Section 9's plan is void and this saves the week.
- **Week 1** — **If it does:** run M93-Zero on XAU/USD and EUR/USD with the real broker fee schedule. Decisive either way, near-zero cost, and it closes or reopens the entire execution-microstructure thesis.
- **Then** — **Stop trading research regardless of the result.** If it closes — the thesis is dead. If it reopens — competing there needs colocation and capital that are not in evidence. [OPINION] A positive result is a research finding, not a business.
- **Write once** — **Publish the methodology.** The negative results plus the audit trail are a credible public artifact and the cheapest distribution the next company will get.

## Part C · AI Agent Village

Venture-scale? Is trading a distraction? Is configuration the product?

### Is trading a distraction?

[INFERENCE] **It is worse than a distraction — it is a mechanism that makes the product unable to teach.** The thesis is that a game interface helps people configure agents better. Learning requires attributable feedback. Trading outcomes are noise-dominated over any session-length window, so a player changes a setting, sees a result caused mostly by chance, and forms a false belief. **The domain actively trains superstition.**

[OPINION] The regulatory and platform-policy exposure of gamified real-money speculation is a second, independent reason, and either alone is sufficient.

### Is configuration the actual product?

[INFERENCE] **Configuration is the interface. Evaluation is the product.** A config surface with no measurement is a settings panel with XP — the brief concedes this in Section 12. The scarce thing is not a nicer way to set `thinkingBudget`; it is knowing whether setting it helped.

### Is it venture-scale?

[OPINION] **Unproven, and the honest answer is "probably a good business, possibly not a venture one."** Agent evaluation is a real and growing need, and it is also a crowded category with well-funded incumbents. The differentiated wedge is the interface — reaching people for whom enterprise eval tooling is too heavy. That is a real wedge and a smaller market than the framing implies.

### What three sets of investors would probably say

[SPECULATION] Inferred from publicly stated positions, not from any knowledge of these individuals' views. Treat as a thinking device.

#### YC partners

- "Seventeen milestones, zero users. Launch in two weeks."
- "The village is procrastination with art direction."
- "Charge someone money before you build a progression system."
- **Likely verdict:** strong founder signal, wrong sequencing.

#### Stripe founders

- "The artifact is the product. Make the IR excellent and let interfaces compete on top of it."
- "Developer experience is the moat, not the metaphor."
- "If the config format is good enough, someone else builds your game."
- **Likely verdict:** build the primitive, not the skin.

#### Anthropic founders

- "Evaluation is the bottleneck for agent deployment. That part is right."
- "Never gamify a guardrail. A safety limit a user can level past is an incident."
- "Measure whether your settings mean the same thing across providers, or your numbers are fiction."
- **Likely verdict:** right problem, dangerous framing.

## Part D · The highest-EV build

MVP through V3, and the twelve-month plan.

[INFERENCE] The human-subjects experiment in Section 13 needs an eval harness, two config interfaces, a shared IR, and a task suite. **That is the MVP.** The experiment is not a detour before building — building it *is* the experiment. One artifact, two purposes, and the Stage 0 kill gate fires before any participant is paid.

- **MVP · wk 1–6** — **Eval harness + shared IR + two interfaces, coding agents.** Content-addressed configs, paired-seed comparison, sub-10-second iteration, held-out task split. Ship Stage 0 first: **if config variance is below eval noise, stop — no interface can help.**
- **V1 · mo 2–4** — **Single-player config + eval product.** Multi-objective view (quality × cost × latency) with confidence intervals. Gate: does anyone use it twice without being asked?
- **V2 · mo 5–8** — **Shared benchmarks and verified results.** Reputation from reproducible runs on held-out suites. **Not a config marketplace** — configs are zero-marginal-cost information goods and a market in them collapses on first resale.
- **V3 · mo 9–12** — **Multi-provider calibration.** Capability contracts measured empirically per provider, re-run on every model release. Unglamorous, expensive, and the only durable moat in this design.

#### Twelve-month plan, with gates that can fire

| Window | Objective | Gate that must pass to continue |
| --- | --- | --- |
| Wk 1 | FX schema check; kill or keep Section 9 | — |
| Wk 2–6 | Build MVP; run Stage 0 | **Config variance ≥ 2× eval noise**, or stop |
| Wk 7–10 | Run the N=36 crossover | Attrition <15%; no order effect |
| Wk 11–12 | Analyse; fire one decision gate | **Inconclusive is the modal outcome — plan for it** |
| Mo 4–6 | V1 to 50 real users, unpaid | ≥30% return in week 2 |
| Mo 7–9 | Charge money | **≥10 paying users.** No exceptions, no pilots-in-lieu |
| Mo 10–12 | V2 + provider calibration | Retention holds; raise or reach default-alive |

## Part E · Twenty fatal risks

Ranked by severity. Severity is judgement, not measurement.

| # | Risk | Mitigation | Severity |
| --- | --- | --- | --- |
| 1 | **No evidence of demand.** Zero users across the whole record | Ship V1 in 6 weeks; 10 paying users by month 9 as a hard gate | Critical |
| 2 | **Research is a socially acceptable form of not launching** | Every milestone from here carries a user-facing deliverable or it is not approved | Critical |
| 3 | **Runway unknown.** Not stated anywhere; EV is incomputable without it | Write down cash, burn, months. Before any plan in this memo | Critical |
| 4 | **Stage 0 fails** — config choice does not move outcomes | It is the kill gate. £269 and five days to find out | Critical |
| 5 | **Experiment returns inconclusive** — the modal outcome at N=36 | Pre-register that inconclusive ≠ null; decide in advance whether you would fund N≈150 | Critical |
| 6 | **Game wins as a crutch, not a teacher** | The transfer test separates them. Ship it in the same session | Critical |
| 7 | **Gamified guardrails cause a real incident** | Guardrails are never a stat, never levelled, never tradeable. Architectural, not policy | Critical |
| 8 | **Crowded category.** Funded incumbents in agent eval | Compete on interface and honesty about noise, not on features | High |
| 9 | **Provider drift** silently invalidates every calibration | Pin versions; re-run calibration on release; treat as ongoing cost | High |
| 10 | **Unit error in the headline cost number** (B-1) | Label every quantity. One afternoon | High |
| 11 | **Section 9's plan is undeliverable** (B-3) | One-hour schema check first | High |
| 12 | **Solo-founder concentration.** No team in evidence | One technical co-founder or first hire before V2 | High |
| 13 | **Eval noise exceeds the effect**, so users learn superstition | Paired seeds; sufficient trials by default; show CIs, never bare numbers | High |
| 14 | **Novelty effect** is read as retention | Measure return at day 14 and 30 minimum; never claim retention from a 14-day tail | High |
| 15 | **Config marketplace collapses** — zero-marginal-cost goods | Sell verified results and reputation; never the artifact | High |
| 16 | **Interface restricts the option space**, so a win is restriction beating freedom | Mechanical IR parity check between arms | High |
| 17 | **Engineering cost of the experiment exceeds its budget** | Founder builds it, or it is not a £5k experiment. Say which | Medium |
| 18 | **Sunk-cost gravity** pulls back toward trading | Archive the trading branch. Make return an explicit decision with a written reason | Medium |
| 19 | **"Universal agent platform" scope creep** | The platform generalises only as far as the domain has a fast objective metric. Write that on the wall | Medium |
| 20 | **This memo is not an independent review** | Get an outside reviewer with no stake before deploying capital. See the footer | Medium |

## Part F · Capital deployment

Stated conditionally, because the brief does not say what capital exists.

[VERIFIED] No capital, runway, burn rate or team size appears anywhere in the provided material. [OPINION] **Every plan below is therefore conditional and none should be executed until cash and burn are written down.** A capital plan without a runway number is a wish list.

- **£50k** — **Solo, ~6 months, no hires.** ~£5k experiment, ~£3k compute and tooling, remainder is the founder's cost of living. **Objective: fire one decision gate** — does the interface beat config files, and will anyone use it twice. Do not build art, economy or multiplayer. [OPINION] This is the right amount for where the evidence actually stands.
- **£250k** — **Two people, ~12 months.** Founder plus one engineer. MVP through V1, first 50 users, first revenue. Gate at month 9: **ten paying users or stop.** [INFERENCE] This is the largest amount justifiable on current evidence.
- **£1M** — **Four to five people, ~18 months.** Only after V1 retention is proven. Funds V2 and provider calibration. [OPINION] Raising this before retention data converts a solvable question into an expensive one, and buys eighteen months of obligation to a thesis you have not tested.
- **£5M** — **Do not raise this now.** [OPINION] £5M is a Series A and is priced on traction that does not exist. Taking it pre-evidence sets a valuation you must grow into, dilutes hardest at the point of least information, and — the real cost — **makes it institutionally difficult to conclude the thesis was wrong**, which is precisely the capability this team has and most do not.

## Part G · Verdict

### Option 3 — merge, narrowly scoped

Keep Aurum's machinery. Kill Aurum's question. Build Village's product without Village's domain.

#### Why not the others

| Option | Why it is wrong |
| --- | --- |
| **1 · Continue Aurum research** | Sixteen of seventeen milestones produced nothing tradeable, and the survivor has no stated economic value. The remaining action is worth one week, not a direction. [INFERENCE] Even a positive result needs colocation and capital not in evidence. |
| **2 · Pivot fully to Village** | Village is unbuilt and untested. Pivoting entirely to an unvalidated concept replaces a measured negative with an unmeasured hope — the exact error this team has repeatedly avoided. |
| **4 · Kill Village** | Discards the only forward-looking thesis on the table, and the one that fits the capability actually demonstrated. |
| **5 · Kill Aurum** | Discards deterministic replay, governance, audit and the falsification discipline — which on the evidence here are worth more than anything the research found. |
| **6 · Build something else** | Defensible only if the merged thesis fails. There is a specific, testable thing in hand; test it before abandoning the field. |

[OPINION] This team has demonstrated something genuinely scarce: it can determine cheaply and honestly that its own ideas do not work, and then act on that. It applied that capability to a domain where the answer was always likely to be no — markets are the most competitive information environment that exists. **The same capability, pointed at a domain where nobody can currently tell whether their agent configuration changes helped, is a product rather than a receipt.**

The merge is not "run both". It is recognising that the evaluation engine was the deliverable all along, and that the trading research was an expensive, rigorous, and ultimately successful proof that it works.

#### The first three actions, in order

**1.** Write down cash, burn and months. Nothing here is executable without it. **2.** One-hour FX schema check; kill or keep the last trading action. **3.** Build the eval harness as the MVP and run Stage 0. If config variance is below eval noise, the thesis dies for £269 and you will have learned it in five days.

**Scope and independence.** Aurum's existence as a codebase is verified; Village is concept-only — no implementation was found. Capital, runway, team, users and revenue are not stated anywhere in the provided material, and several conclusions are explicitly conditional on them.

**This is not an independent review.** It was produced by the same system that generated much of the analysis it assesses, which is a structural conflict no amount of hostility in the writing removes. Before deploying capital, obtain a review from someone with no stake in the answer — and weight their disagreement above this document.
