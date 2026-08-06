# Project Aurum — Vision

This document explains *why* Aurum exists, who it is for, and why its
architecture takes the shape it does. It is deliberately durable and
qualitative — the authoritative, versioned specification of Version 1
is [`docs/01-vision-and-scope.md`](docs/01-vision-and-scope.md); the
authoritative specification of what has actually been built is
[`docs/41-self-improving-research-operating-system.md`](docs/41-self-improving-research-operating-system.md)
§11. This document does not supersede either — it is the plain-English
"why" that sits above both, for anyone (human or agent) who needs the
motivation before the mechanism. See [`ROADMAP.md`](ROADMAP.md) for
what comes next and [`ARCHITECTURE.md`](ARCHITECTURE.md) for how the
system is structured.

## 1. The problem

Systematic trading and research operations fail in a small number of
recurring ways, almost never because the underlying statistical edge
was worthless:

- **Edges decay silently.** A rule that worked for eighteen months
  degrades gradually, not with an alarm. Without continuous,
  independent monitoring, degradation is discovered only after it has
  already cost money — usually by the same person who is emotionally
  invested in the rule still working.
- **Discretion erodes discipline.** The moment a human can override a
  system "just this once," the system's own track record stops
  meaning anything — every future result carries an asterisk. Most
  retail and even professional systematic operations quietly
  reintroduce discretion under stress, at exactly the moment
  discipline matters most.
- **Backtests lie by omission.** A backtest that shares no code path
  with live execution is not validating the strategy; it is
  validating a different program that happens to have the same name.
  Look-ahead bias, survivorship bias, and silent parameter leakage are
  the default outcome of any two-codebase design, not an edge case.
- **"The AI decided" is not an audit trail.** As soon as a model's
  output can move a number — a size, a stop, a go/no-go — the system
  stops being able to explain *why* a specific decision was made in a
  way that survives regulatory, personal, or simple post-mortem
  scrutiny. Confidence in the system erodes exactly when it is needed
  most: after a loss.
- **Research knowledge does not compound.** Most trading research is
  a personal notebook: hypotheses are tested once, the result is
  remembered imperfectly, and the next research cycle starts close to
  zero. Nothing forces a hypothesis, its evidence, its validation
  history, and its eventual outcome to stay linked forever.

Aurum is built to make every one of these failure modes structurally
harder to fall into, not merely discouraged by convention.

## 2. What Aurum is

Project Aurum is an auditable, deterministic trading-signal platform
for XAU/USD in which every number — every price, indicator, sizing
calculation, risk check, and statistic — is computed by versioned,
deterministic code, and every word of interpretation is produced by
clearly-labelled AI agents that cannot influence a single calculation.
Every published signal, and every deliberate *No Trade*, is
reproducible bit-for-bit from its recorded inputs. Strategies are
independent, versioned modules that earn the right to publish through
a fixed validation pipeline, and can lose that right through monitored
demotion. The platform measures *decision quality* separately from
*outcome quality*, and makes no promise of profit, anywhere, ever.

That is Version 1's literal scope
([`docs/01`](docs/01-vision-and-scope.md) §1–§3). Aurum's wider,
standing mission — recorded as an addendum once the platform's
ambitions grew beyond a single signal generator, and binding
alongside, not instead of, the Version 1 scope above — is:

> Aurum's final mission is to continuously discover, validate, deploy,
> monitor, retire, and replace statistical edges faster than they
> decay.

Version 1 (a single, disciplined, auditable trading-signal generator)
is the substrate that wider mission is built on top of, not a
different or competing plan. Everything this platform has built since
is either part of delivering Version 1, or part of the research
infrastructure the standing mission needs once Version 1 exists.

## 3. Version 1.0 — the precise definition

Section 2 states Version 1's scope qualitatively. This section states
its finish line precisely, because "precise" is itself part of what
this platform promises — a goal a team can silently redefine as
convenient is not a goal, it is a mood.

**Version 1.0 is achieved when a validated strategy publishes its
first live signal**, with the full platform already in force around
it: the signal (and every deliberate *No Trade* around it) independently
replayable bit-for-bit from its own recorded fingerprint on that first
day, not as a later hardening pass
([`docs/01`](docs/01-vision-and-scope.md) G-03/G-05). This is not a
looser bar than backtest or paper performance — it is the same
strategy, the same risk code path, and the same audit trail, now
additionally proven against a real, live market
([`docs/01`](docs/01-vision-and-scope.md) G-02: "one strategy/risk
code path shared by backtest, shadow and live"). `docs/01` §3 remains
the authoritative, versioned specification of this scope;
[`ROADMAP.md`](ROADMAP.md)'s own final milestone, First Live Signal
Publication, is the concrete engineering gate that satisfies it.

**Before that gate, the roadmap names an explicit, earlier checkpoint —
Minimum Viable Predictive Validation (MVPV) — deliberately distinct
from Version 1.0 itself, not a redefinition of it.** MVPV is achieved
once the platform can autonomously ingest and analyse market-relevant
information, generate transparent, explainable candidate trade signals,
rank opportunities by confidence and risk, execute those signals as
deterministic paper trades, evaluate the results against predefined
benchmarks, and produce objective evidence — Information Coefficient,
hit rate, alpha versus a buy-and-hold benchmark, signal decay, feature
attribution, and confidence-score calibration among them — that its
signals carry real predictive value under controlled evaluation
([`ROADMAP.md`](ROADMAP.md), Predictive Signal Validation). MVPV proves
the platform's own information edge is real, independent of execution
quality or profitability; Version 1.0 additionally proves that edge
survives contact with a live market, under the platform's full
risk/audit machinery, with real capital ultimately at stake. A
platform can honestly reach MVPV and still discover, only once real
execution enters the picture, that the edge does not hold up —
which is exactly why the two are named as separate, sequential gates,
never conflated.

## 4. Target users

**Version 1 has exactly one user: a single operator** — someone
running their own systematic trading discipline who wants
machine-grade rigor (no look-ahead, no discretionary override, full
replay) combined with human-grade authority (every promotion, every
live-publication decision, every strategy retirement is a human act,
never an autonomous one). Aurum does not build multi-tenancy, billing,
or public signal distribution into Version 1 by design
([`docs/01`](docs/01-vision-and-scope.md) NG-04) — not because those
are hard, but because a shared platform changes the risk/authority
model in ways Version 1 deliberately defers.

The operator this platform is built for treats a trading strategy the
way a careful engineer treats a production system: something that
should never be modified live without a change record, should always
be explainable after the fact, and should be retired the moment its
own evidence says to — not when it "feels" wrong or right.

Beyond Version 1, the same operator becomes the first user of the
self-improving research operating system: someone directing a growing
body of autonomous-but-human-gated research (hypothesis generation,
validation, edge lifecycle management, portfolio-level allocation)
rather than personally re-deriving every edge from scratch. The user
model for that wider mission is intentionally left open
([`docs/01`](docs/01-vision-and-scope.md) B-13) — Aurum does not
assume today who else might eventually operate it, only that whoever
does will operate through the same audited, human-gated surface.

## 5. Why determinism-first, always

Aurum's single most consequential design decision is drawn as a hard
boundary, not a preference: **large language models explain, propose,
and communicate — they never compute, size, approve, or decide**
([`docs/02`](docs/02-engineering-principles.md) P-04). This is not a
temporary limitation to be relaxed as models improve. It is permanent,
for a structural reason: a number an LLM could have influenced is a
number nobody can fully audit, no matter how good the model becomes,
because the model's own reasoning is not reproducible in the way
Aurum's own replay guarantee (P-07) requires. A platform that promises
"every decision is replayable bit-for-bit" and also lets a
non-deterministic model touch a number is making two promises that
cannot both be true.

This is why every AI-writable schema in the platform accepts only free
text plus enumerated classification fields, why `ai_gateway` cannot be
imported by any decision-path module, and why the Risk Engine's veto
has no override path reachable from chat, the UI, or an agent — not
"is discouraged from having one," has none, structurally
([`docs/02`](docs/02-engineering-principles.md) P-05). An operator
using Aurum should be able to trust every number without trusting any
model.

## 6. Future capabilities

Beyond Version 1's single-strategy, single-instrument signal
generator, the standing mission (§2) points toward a platform that:

- **Discovers hypotheses autonomously**, from market observations and
  external research documents, ranked on transparent, reproducible
  evidence rather than a black-box score — already real
  (`hypothesis_generation`, `research_intelligence`).
- **Validates statistically, not by vibes** — walk-forward testing,
  robustness testing, sensitivity analysis, and a fixed evidence-grade
  taxonomy applied identically to every candidate edge, human-gated
  before anything is promoted — already real (`validation_intelligence`,
  `research.validation_science`).
- **Manages a portfolio of edges, not just one strategy** —
  correlation, concentration, capital allocation, and eventually
  aggregate VaR/Expected Shortfall across every live edge
  simultaneously, once the current single-position constraint is
  deliberately revisited (`portfolio`, `portfolio_intelligence`,
  `capital_allocation`, `risk_governance` — see
  [`docs/01`](docs/01-vision-and-scope.md) B-15 for the one genuinely
  unresolved tension this depends on).
- **Explains every decision structurally**, including *why* a
  recommendation was produced, *why* a recovery or escalation
  occurred, and *why* the system moved from one state to the next —
  not as a narrative bolted on afterward, but derived directly from
  what actually happened (`research.explainability`,
  `decision_graph`'s own replay/provenance/explainability layer).
- **Reasons causally, not just statistically** — modelling
  dependencies, interventions, and counterfactual "what if" questions
  about the research system's own structure, deterministically, with
  no probabilistic inference (`causal_reasoning`, `symbolic_reasoning`,
  `knowledge_graph_engine`).
- **Closes the loop from outcome back to research priority** — a
  promotion that later fails live becomes an explicit input to which
  hypothesis categories get worked on next, the mechanism by which
  "compound research knowledge over years" becomes more than a slogan
  (the still-not-yet-built Meta-Research Engine and Research AI
  Governor — see [`ROADMAP.md`](ROADMAP.md) Track 3, deliberately
  parallel to and never gating Version 1.0).
- **Runs every future intelligence module — forecasting, Monte Carlo,
  portfolio optimization, risk scoring, strategy evaluation, and the
  final trading decision itself — through one explicit, auditable
  execution graph**, replacing implicit "whatever happens next"
  control flow everywhere it currently exists, starting with
  `pipeline.UltronCoordinator` (`decision_graph` — see
  [`ARCHITECTURE.md`](ARCHITECTURE.md) §7 and
  [`ROADMAP.md`](ROADMAP.md) Track 2 — real future architecture,
  deliberately not on Version 1.0's own critical path).

None of this relaxes Version 1's own goals, provisional decisions, or
non-goals. Every new subsystem extends the architecture; none of them
gets to bypass the Risk Engine veto, gets to write a decision-path
number, or gets to skip human approval before anything reaches live
capital.

## 7. Why the architecture is shaped this way

Three structural choices recur across every one of the platform's 63
completed milestones, and they exist because of the failure modes in
§1, not out of engineering fashion:

**Strict, machine-enforced module boundaries** (import-linter
contracts, one schema and one least-privilege database role per
module) mean a new capability can be added without re-auditing the
whole system for what it might now be able to reach. This is what has
let 63 milestones land — most of them wholly new modules — without a
single import-boundary violation surviving to a merged commit, and
without ever needing to renegotiate an existing module's own
guarantees to make room for a new one.

**A modular monolith, not microservices, for now.** One deployable
keeps the deterministic core simple to reason about and replay, while
the same import-linter/DB-role discipline that enforces boundaries
today is exactly what would make service extraction safe later, if it
is ever needed
([`docs/03`](docs/03-system-architecture.md) §1). Aurum does not pay
distributed-systems complexity for a problem it does not yet have.

**Protocol-typed seams instead of speculative abstraction.** Nearly
every extension point in the platform — `StateHandler`,
`VerificationCheck`, `ResearchProvider`, `KnowledgeSource`,
`GraphStore`, `CausalStore`/`ReasoningSource`/`ExplanationRenderer`,
and now the whole `decision_graph` node-registry model — is a narrow,
structurally-typed interface with zero or minimal concrete
implementations shipped alongside it. New capability plugs in through
dependency injection; existing code never needs to change to
accommodate it. This is a direct, repeatedly-validated answer to "how
do you keep adding research capability for years without a rewrite":
you don't predict the future shape of every module, you make the
boundary between modules the one thing that has to be right.

The result, so far: a platform where "we added a new deterministic
capability" has never once required "and we quietly changed how an
existing one behaves." That is not an accident of scale — it is what
the architecture is *for*.

## 8. What success looks like

Aurum does not measure its own success in returns, and no document,
UI copy, or AI prompt in this platform is permitted to claim, project,
or imply one
([`docs/02`](docs/02-engineering-principles.md) P-14). Success looks
like:

- Every published signal, and every *No Trade*, replayable bit-for-bit
  from its recorded fingerprint, indefinitely.
- Decision quality and outcome quality tracked as two separate axes —
  a losing trade taken correctly is not a mistake, and a winning trade
  taken incorrectly is not a success.
- A Risk Engine veto that has never once been bypassed, overridden, or
  worked around, by a human, an AI agent, or a bug.
- A research pipeline where an edge's entire life — hypothesis,
  evidence, validation history, promotion, monitored decay, and
  retirement — remains linked and inspectable years later.
- An operator who trusts every number the system produces, precisely
  because no model was ever in a position to change one.
