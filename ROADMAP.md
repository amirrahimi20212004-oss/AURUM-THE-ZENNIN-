# Project Aurum — Roadmap

This document maps the path from the current state (Milestone 63,
committed) to **Version 1.0** — the live, auditable, single-strategy
XAU/USD signal platform defined in
[`docs/01-vision-and-scope.md`](docs/01-vision-and-scope.md) §3 and
made precise in [`VISION.md`](VISION.md) §3, including the earlier
Minimum Viable Predictive Validation (MVPV) checkpoint this roadmap
names on the way there. It does not restate the 63 already-completed
milestones — those are
recorded, in full, in
[`docs/41-self-improving-research-operating-system.md`](docs/41-self-improving-research-operating-system.md)
§11. See [`VISION.md`](VISION.md) for why this order was chosen, and
[`ARCHITECTURE.md`](ARCHITECTURE.md) for the subsystems each milestone
touches.

**No dates or effort estimates appear here, deliberately** — the same
discipline [`docs/05`](docs/05-development-roadmap.md) established:
sequencing and gates only. Milestone numbers (M64+) continue the
existing sequence but, per the renumbering discipline established at
M52, are only fixed once a milestone is actually built — everything
below is proposed relative order, not a commitment to build in this
exact sequence.

## Architect's review summary

This roadmap was substantially restructured after a critical pass
against one question: **does this milestone need to exist before
Version 1.0 can ship, or does it serve the platform's wider standing
mission?** ([`VISION.md`](VISION.md) §2 draws this distinction
explicitly; the original draft of this document did not consistently
honor it.) Six findings drove the restructuring:

1. **Three of the original six phases were not required for Version
   1.0 and should never have read as though they were.** Nothing in
   Version 1.0's own definition — one validated, live, replayable
   strategy — requires a continuous research worker, an event-sourced
   Knowledge Graph, a Meta-Research Engine, a Research AI Governor,
   `pipeline.UltronCoordinator` running on `decision_graph`,
   forecasting/Monte-Carlo/portfolio-optimization/risk-scoring
   `decision_graph` nodes, `ai_gateway`, or an AI Debate module. Every
   one of these is real, valuable *future* architecture — for the
   standing mission, not for shipping the first strategy
   (`pipeline.UltronCoordinator` already satisfies P-01/P-07 today
   without `decision_graph`; the platform's own AI-outage design
   already tolerates `ai_gateway` being entirely absent). These are
   now three explicit **parallel tracks**, clearly labeled
   non-blocking, rather than numbered phases a reader could mistake
   for gates.
2. **The original phase-dependency diagram claimed a dependency the
   milestone text itself didn't support.** The old Phase V milestone's
   own "Dependencies" field said the Decision Graph migration work
   "strengthens but does not block" it, while the diagram drew a solid
   blocking arrow. Fixed below.
3. **Four milestones each bundled two independently-blocked concerns,
   creating a false serial dependency.** Vendor decision vs. data
   engineering; Opening Drive definition vs. regime validation; fill
   model vs. news blackout; strategy template vs. one strategy's own
   spec. Split into eight milestones below, several of which can now
   start immediately and in parallel rather than waiting on an
   unrelated blocker.
4. **The single biggest missed opportunity was paper trading.** `paper`
   (Milestone 13) is already built, already produces real simulated
   fills against real historical data, and needs nothing from the live
   phase (live feed, dashboard, auth) to run. The original roadmap's
   first behavioral validation of a real strategy was the Shadow
   Trading Campaign — four phases and roughly eight milestones after
   the strategy is implemented. A **Paper Trading Validation** gate now
   sits directly after implementation, using infrastructure that has
   existed since Milestone 13.
5. **Two deferred milestones carried real architectural risk for zero
   Version 1.0 benefit and are now explicitly flagged as such where
   they resurface in the parallel tracks:** migrating
   `UltronCoordinator` onto `decision_graph` means rewriting the exact
   state machine that will eventually gate real capital, for
   architectural unification rather than new capability; migrating the
   Knowledge Graph to event-sourcing touches four already-stable
   modules (`discovery`, `edge`, `challenger`, `portfolio`) to improve
   the freshness of a read-only reporting layer that structurally never
   gates a decision.
6. **A genuine ordering flaw**: the original research-pilot milestone
   required a live/paper trading *outcome* to close its own feedback
   loop, but was scheduled before any strategy existed to produce one.
   It is now split — a backtest/paper-outcome-driven pilot is
   achievable immediately in the parallel research track; closing the
   loop with a genuine live outcome is only possible after Version 1.0
   ships, and is now named explicitly under "Beyond Version 1.0."

**Second review pass** added M76, Predictive Signal Validation,
between Paper Trading Validation and Shadow Trading — the platform's
information edge (does the raw signal have real predictive content)
and its execution edge (does trading it produce a good outcome) are
different questions, and the first was previously never checked in
isolation before committing to a full shadow campaign. It is the
concrete milestone that satisfies [`VISION.md`](VISION.md) §3's own
named Minimum Viable Predictive Validation (MVPV) gate — an explicit
checkpoint distinct from Version 1.0 itself, never a redefinition of
it (`docs/01`'s own G-02 requires live operation as part of Version
1.0; MVPV proves the edge is real before that live commitment, not
instead of it). Three deliverables suggested for this milestone — signal contribution
from weather, startup/ecosystem, and general news-sentiment data —
were dropped: nothing in this platform's 63 built milestones ingests
any of the three, and Aurum is a single-instrument (XAU/USD),
technical-strategy platform with no planned path to needing them
(the platform's own news-*blackout* mechanism, B-10/`docs/12`, avoids
trading around news events — it never treats news as a signal input).
Including a generic "external/alternative-data" signal-validation
checklist item would have been dishonest, describing a capability this
platform does not have and was never scoped to have.

**Net effect:** the critical path to Version 1.0 is now 18 milestones
(M64–M81), down from 23, with none of it gated on AI-plane or
decision-graph-migration work that was never actually required to ship
the first strategy.

## How to read this document

Two kinds of dependency block a milestone:

- **Engineering dependencies** — another milestone must exist first.
  These are entirely within the team's control.
- **External blockers (B-xx)** — a real-world decision or data source
  that no amount of engineering resolves on its own (a vendor
  contract, a broker's contract specifications, licensing). These are
  named explicitly per [`docs/01`](docs/01-vision-and-scope.md) §7.

Every milestone below is on the critical path to Version 1.0 unless
explicitly marked otherwise. The three **Parallel Tracks** (§ below)
contain real, valuable, fully-specified future work — but shipping
Version 1.0 never waits on any of it.

## Path to Version 1.0

```mermaid
flowchart TD
    NOW["Milestone 63\n(committed)"] --> A[Phase A\nData & Domain Foundation]
    A --> B[Phase B\nStrategy, Paper Validation\n& Predictive Validation\nMVRS + MVPV]
    B --> C[Phase C\nLive Operation\nMVLS = Version 1.0]
    NOW -.-> T1[Track 1\nAI Agent Plane\noptional]
    NOW -.-> T2[Track 2\nDecision Graph Migration\ndeferred]
    NOW -.-> T3[Track 3\nResearch Substrate\ndeferred]
    T1 -.-> B
    T2 -.-> C
```

Solid arrows are real, blocking engineering dependencies. Dotted
arrows are optional strengthening, never a gate — Phases A, B, and C
proceed to Version 1.0 whether or not any Track work has even started.

---

## Phase A — Data & Domain Foundation

**Why this phase exists:** every milestone here exists to resolve one
or more of the external blockers registered in
[`docs/01`](docs/01-vision-and-scope.md) §7. These cannot be resolved
by engineering alone — each requires a real decision (a vendor, a
broker, a threshold) as a prerequisite, and the milestone's own job is
to turn that decision into working, documented, tested code the moment
it lands. **M64 and M67 are genuinely independent of each other** (a
data vendor and a broker are two different real-world relationships)
and should be pursued in parallel, not in the sequence their numbers
imply.

### M64 — Market Data Vendor Decision

- **Goal:** Resolve B-01 (confirmed data vendor) as a business
  decision, decoupled from the engineering work that follows it.
- **Scope:** Vendor evaluation and selection only; **amending** the
  existing [`docs/06-market-data-vendor-decision.md`](docs/06-market-data-vendor-decision.md)
  (APPROVED-DRAFT since Milestone 3; already carries live-verified
  findings from Milestones 6 and 23/ADR-0024) with a consolidated,
  formal decision record.
- **Deliverables:** `docs/06` amended with a consolidated decision
  section: selected provider, rationale, expected data, integration
  approach, and open assumptions/questions.
- **Dependencies:** None — this is a decision gate, not engineering.
  It should be pursued starting now, in parallel with everything else
  in this phase.
- **Acceptance criteria:** A confirmed, live-verified vendor
  relationship exists, supporting both historical purchase (M65) and,
  eventually, streaming (M77).

### M65 — Historical Data Foundation

- **Goal:** Resolve B-02 (purchasable history depth) and B-03
  (spread/bid-ask availability); turn M64's decision into ingested,
  verified data.
- **Scope:** A real vendor adapter conforming to the existing
  `HistoricalMarketDataAdapter` protocol; full research-period
  ingestion; daily-candle boundary convention decided.
- **Deliverables:** A working vendor adapter; ingested, `verified`
  L0–L2 data for the full research period; a data-quality report.
- **Dependencies:** M64.
- **Acceptance criteria:** Full research period `verified`, not
  `suspect`; double-ingestion idempotency demonstrated on real data;
  fixture-adapter and vendor-adapter produce schema-identical L0.

### M66 — Opening Drive Session Definition

- **Goal:** Resolve B-08 (Opening Drive session definition) — a
  calendar/timezone question, not a data-vendor question, and
  genuinely independent of M64/M65.
- **Scope:** **Amending** [`docs/07-sessions-and-time.md`](docs/07-sessions-and-time.md)
  (APPROVED-DRAFT since Milestone 3; B-08 only partially resolved) with
  the Opening Drive resolution; the DST-safe session service
  implementation for that case.
- **Deliverables:** `docs/07` amended and re-approved; the session
  service updated.
- **Dependencies:** None — can start immediately, in parallel with
  M64/M65.
- **Acceptance criteria:** DST property tests pass over every
  transition in the research period once M65's data exists to test
  against (the definition itself does not need to wait for that data).

### M67 — Broker/Account Decision & Risk Rules Finalization

- **Goal:** Fully resolve B-04 (broker contract specifications) and
  B-05 (account/sizing model) — both already *further* resolved (real
  data model, real deterministic sizing arithmetic, Milestone 10) but
  still running on synthetic, disclosed-as-such research-default
  values, since no real broker/account exists yet.
- **Scope:** **Amending** [`docs/08-broker-and-account-model.md`](docs/08-broker-and-account-model.md)
  and [`docs/09-risk-rules.md`](docs/09-risk-rules.md) (both
  APPROVED-DRAFT since Milestone 10) with real, contracted broker
  facts in place of every value currently labelled `[RESEARCH DEFAULT
  — SYNTHETIC, NOT A CONFIRMED BROKER FACT]`; re-parameterizing the
  existing `risk.DeterministicRiskEvaluator` against them — no new
  sizing algorithm, the formula is already real, only its inputs
  change.
- **Deliverables:** Both documents amended and re-approved; the
  evaluator re-parameterized.
- **Dependencies:** A real account/broker decision — independent of
  M64. Pursue in parallel.
- **Acceptance criteria:** T-VETO adversarial suite passes against the
  real rule set; sizing arithmetic is property-tested (T-PROP) for the
  first time, previously impossible without real values to test.

### M68 — Regime Threshold Validation

- **Goal:** Validate the regime taxonomy thresholds against real data
  for the first time.
- **Scope:** **Amending** [`docs/10-regime-definitions.md`](docs/10-regime-definitions.md)
  (APPROVED-DRAFT since Milestone 9; its RP-06/07/08/12/16-22
  thresholds are real, activated code, but still labelled research
  defaults) with real validation evidence.
- **Deliverables:** `docs/10` amended, superseding its "research
  default" status; regime classifications published over the full
  research period with a descriptive (not quality-claiming)
  distribution report.
- **Dependencies:** M65 (needs real data to validate against).
- **Acceptance criteria:** Regime classifications published over the
  full research period; the distribution report makes no quality
  claim (P-14).

### M69 — Calendar/News Vendor Decision & Blackout Rules

- **Goal:** Resolve B-10 (news blackout rules) — a separate external
  decision (a calendar vendor) from M64's market-data vendor.
- **Scope:** Writing the genuinely new `docs/12-news-blackout-rules.md`
  (event classes, tiers, windows, calendar vendor); the blackout
  predicate itself.
- **Deliverables:** `docs/12` written and approved; the blackout
  predicate enforced in the Risk Engine's own rule set.
- **Dependencies:** A calendar vendor decision — independent of
  M64/M65. Pursue in parallel with Phase A's other milestones.
- **Acceptance criteria:** Blackout predicate enforced and tested
  against a real calendar feed.

### M70 — Backtest Fill Model Finalization

> **Dependency correction (2026-08-07).** This entry previously read
> *"using M65's own ingested spread data"* with *"Dependencies: M65
> (spread data)"*. **Both were false.** M65 ingested OHLCV only: the
> real vendor payload for an `XAU/USD` bar contains exactly
> `open/high/low/close/volume/symbol/ts`, `dataset_vendor_lse` sets
> `bid=None, ask=None`, and **no bid/ask column exists at any
> persistence layer** (`raw_bars`, `normalised_bars`, `candles` — all
> verified by schema introspection). `docs/11` §11 had it right all
> along: the magnitudes are blocked on **B-03**, not on M65. The
> milestone is split below because its two halves have different, and
> differently-distant, blockers.

**M70 is split into M70a and M70b.** They were one milestone on the
assumption that spread data existed; it does not, and the two halves
are blocked on unrelated prerequisites — one on a data-vendor decision
(Phase A territory), the other on live operation (Phase C).

#### M70a — Spread/Slippage Magnitudes

- **Goal:** Close the first half of B-09's residual — real numeric
  spread/slippage magnitudes for XAU/USD in
  [`docs/11`](docs/11-backtest-execution-model.md) §5.
- **Scope:** Amending `docs/11` §5 with measured magnitudes and
  updating `research.execution.CostModel`'s callers from
  caller-supplied values to a documented default. **No number may be
  invented**: `docs/11` §5 currently and deliberately gives the three
  cost components no built-in default precisely because "any concrete
  number here would be an unverified market claim."
- **Deliverables:** `docs/11` §5 amended and re-approved; a real
  bid/ask series ingested and persisted.
- **Dependencies:** **B-03 (spread / bid-ask availability), not M65.**
  Requires a vendor that publishes an XAU/USD bid/ask series, plus
  persistence for it. Scope note: the L1 *contract* already models this
  (`dataset_contract.ImportedBar` carries `bid`/`ask` as
  `PriceQuad | None`), so B-03 is a **vendor + persistence** problem,
  not a contract-design one — `normalised_bars`/`candles` need columns,
  `ImportedBar` does not need redesigning.
- **Acceptance criteria:** every magnitude in `docs/11` §5 traceable to
  a real ingested series, with the same confirmed-vs-unconfirmed
  discipline `docs/06`/`docs/12` use.
- **Additional blocker surfaced 2026-08-08 (M72b analysis):** even with
  a bid/ask vendor, **XAU/USD has never reached `verified`** — every
  integrity state is `bad`/`suspect` (5m: "1332 of 4080 expected
  candles missing"), the disclosed CME-family settlement-gap issue
  (`docs/10` §11). Measuring magnitudes on unverified data would
  inherit that limitation, so this milestone needs the gap resolved or
  explicitly accepted, not just a new vendor.

#### M70b — Parity Tolerance

- **Goal:** Close the second half of B-09's residual — the acceptable
  numeric divergence between a live/shadow run and its backtest replay.
- **Scope:** Defining the tolerance in `docs/11` and wiring T-PARITY to
  assert against it.
- **Dependencies:** **A recorded live or shadow window, which does not
  exist.** T-PARITY's own definition (`docs/02`) is "replay a *recorded
  live window* through the backtester"; live operation requires M77
  (Phase C) and a broker (B-04/B-05, open). Existing `shadow` rows are
  test-suite artefacts (`XAU/USD-SHADOW-SMOKE-*`), not recorded live
  windows. **This is a Phase C-gated milestone sitting in Phase A's
  numbering** — it cannot be completed before M77 regardless of B-03.
- **Acceptance criteria:** T-PARITY runs with a defined tolerance
  rather than an undefined one.

**Sequencing consequence:** Phase A can no longer be read as
"M64→M70 then Phase B." M70b is genuinely Phase C-gated. M70a is
Phase A-shaped but needs a *second* vendor decision (bid/ask), which is
independent of M64's OHLCV vendor in exactly the way M69's calendar
vendor is — three separate real-world data relationships, not one.

---

## Phase B — First Strategy, Paper Validation & Predictive Validation (→ MVRS + MVPV)

**Why this phase exists:** this is [`docs/05`](docs/05-development-roadmap.md)
Phase 5 — the Minimum Viable Research System — restructured around one
principle the original draft of this roadmap missed: **behavioral
validation (does the code work as intended, end to end, against real
market data), statistical validation (is the edge actually good after
costs/sizing/stops), and predictive validation (does the raw signal
itself carry real information content) are three different questions,
answered by different tools, and none needs to wait on the others.**
`paper` (Milestone 13) answers the first question and has needed
nothing this phase doesn't already have since
Milestone 13 shipped.

### M71 — Strategy Specification Template ✅ COMPLETE

- **Goal:** Produce the mandatory template every future strategy spec
  (including the three not-yet-approved drafts named in
  [`docs/05`](docs/05-development-roadmap.md)) will be written against.
- **Scope:** Writing the genuinely new `docs/13-strategy-spec-template.md`
  (regimes, conditions, invalidation, stop/target rules, parameters
  and ranges, required data, validation criteria).
- **Deliverables:** `docs/13`, approved. **Delivered.**
- **Dependencies:** None at all — this had no dependency on Phase A and
  could start immediately, in parallel with everything above.
- **Acceptance criteria:** The template is generic enough that it could
  retrofit any of the platform's existing draft strategy specs, not
  written narrowly around Trend Pullback alone. **Met** — `docs/13` §6
  maps all three drafts uniformly.

**Outcome.** The pre-write audit found that `docs/14`, `docs/24` and
`docs/25` already share a byte-identical nineteen-section structure —
a template already existed in practice, enforced by nothing. `docs/13`
therefore *codifies* that structure rather than competing with it, which
keeps M72's retrofit additive: §§1–18 keep their exact numbers, and only
Traceability renumbers (19 → 22).

Five elements no existing draft carried were added as new requirements:
mechanism reasoning promoted to a distinct element (§1.1), counterparty
reasoning (§1.2), cost assumptions (§19), risk constraints (§20), and
monitoring requirements (§21). The mechanism promotion closes a real
inconsistency — `research.hypotheses.register_hypothesis` already
*hard-rejects* an empty `mechanism_reasoning`, so code was stricter than
the document format it was supposed to mirror.

Scope discipline held: no strategy, rule, threshold, or indicator was
created. The cost section explicitly forbids inventing spread/slippage
magnitudes while B-03 is open, and states that "untestable until B-03
resolves" is a *conforming* answer — so the template cannot be used to
launder an unverifiable claim past review. Conformance is also
deliberately distinguished from approval: a fully conforming spec may
still be rejected, and B-07 still requires human sign-off per strategy.

### M72 — Trend Pullback Spec Retrofit & Sign-off

**M72 is split into M72a and M72b (2026-08-08).** They were one
milestone on the assumption that retrofitting a spec to a template and
signing it off were the same act. The retrofit turned out to be
mechanical and behaviour-neutral, while sign-off is blocked on inputs
no engineering work can produce — two of them requiring the strategy
owner personally. Keeping them fused would have meant either marking a
blocked milestone complete or withholding a finished, verified
deliverable. Same split rationale as M70a/M70b above.

- **M72a — DOC-13 Retrofit.** ✅ **COMPLETE.** Structure, vocabulary,
  and disclosure only.
- **M72b — Spec Sign-off.** **BLOCKED — PENDING OWNER POLICY.** §20 is
  now half-resolved by measurement (below); §21 needs a baseline;
  OD-1…OD-7 remain. §1.1/§1.2 are blocked on a *policy* question, not a
  drafting one: DOC-16 §0 forbids a strategy relying on a `[H]`-tier
  claim, and GM-11 — the only claim DOC-16 routes to `docs/14` — is
  `[H]`. Satisfying `docs/13` §4.2 may therefore be structurally
  impossible until GM-11's own DOC-15 validation obligation is
  discharged. A decision memo enumerated six candidate mechanisms and
  five candidate counterparties against four filters (intraday
  timescale, long/short symmetry, observability, participant-causal
  rather than statistical); **none passed all four**, and none was
  selected. The owner must rule on what evidence standard sign-off
  requires before drafting can resume.

**M72b evidence added 2026-08-08 (UNKNOWN-3, stop-distance).** Measured
over 2,734 ATR observations from real non-synthetic XAU/USD 5m candles:
**RSK-09 (5% ceiling) shows no evidence of incompatibility** — zero
observations approach it, and breaching would need a total stop of ≥13.7
ATRs against `L-02`'s ≥3 ATR leg requirement. **RSK-08 (0.05% floor) is
the binding constraint and is materially at risk** — at default
parameters the ATR buffers supply a median 0.0366%, *below* the floor,
so conformance rests entirely on the unmeasured structural term; at the
§11 range minimum the buffers never suffice in any observation. The
residual question needs candidate generation, hence §4's 600-candle
warm-up — so this half of M72b is gated on **B-01 data depth, not owner
input**, unlike §1.1/§1.2.

**Blocker surfaced, not previously visible in this roadmap: XAU/USD has
never reached `verified`.** Every integrity state is `bad`/`suspect`
(5m: "1332 of 4080 expected candles missing"), the disclosed CME-family
settlement-gap issue. **M70a targets the same instrument and corpus and
will hit the same wall.**

**M73's dependency is M72b, not M72a** — `docs/05` §8 gates
implementation on an *approved* spec, and a retrofit-only completion
must not be readable as satisfying that gate.

- **Goal:** Resolve the prerequisite for B-07 by bringing the one
  existing draft strategy spec to real, signed-off approval.
- **Scope:** **Retrofitting and amending** the existing
  [`docs/14-strategy-trend-pullback.md`](docs/14-strategy-trend-pullback.md)
  (drafted, but still **PROPOSED — UNAPPROVED**, with B-07 open and its
  own §16 approval checklist unsigned) against M71's template.
- **Deliverables:** `docs/14` amended to conform to the template and
  carried to real sign-off for the first time: two independent readers
  implementing the spec must arrive at identical logic.
- **Dependencies:** M71 (template); M66, M67, **M70a** (the mechanics
  the spec references must be finalized — M68's regime *validation*
  specifically is not required yet, since a spec can reference regime
  *concepts* qualitatively before their thresholds carry real
  validation evidence). **Corrected 2026-08-07**: this previously read
  "M70", which after M70's split would have placed a Phase B milestone
  behind M70b — a Phase C-gated parity-tolerance item. A strategy spec
  references *fill semantics and cost magnitudes*, both of which are
  M70a; the backtest/live parity tolerance is a validation-harness
  concern a spec never cites. Note also that `docs/11`'s fill
  *mechanism* (§3 gap handling, §4 stop-priority, §9 position states)
  is already resolved and unblocked — only §5's magnitudes are not.
  (That last clause read "§6" until 2026-08-08; DOC-11 §5 is the Cost
  Model, §6 is Partial Fills.)
- **Acceptance criteria:** Spec review sign-off completed *before* any
  implementation code is written, per `docs/05`'s own exit criterion.

**Status: retrofit COMPLETE, sign-off BLOCKED.** `docs/14` is now
structurally conforming to `docs/13` — §§1–18 keep their original
numbers, §§19–21 (cost, risk, monitoring) are new, Traceability moved
§19 → §22, and §13 gained multiplicity and regime-coverage reporting.
No rule, threshold, parameter, indicator, or behaviour changed; the
26 `trend_pullback` tests plus the regime-integration and two-strategy
validation suites all pass unchanged.

It is **not** substantively complete, and the second half of this
milestone's goal — real sign-off — cannot be reached yet. Four
requirements are recorded as **UNKNOWN** rather than inferred, each now
a §16 approval item:

1. **§1.1 mechanism reasoning.** Absent. §1 states a pattern plus a
   risk-definition claim, not a causal mechanism about participants.
   The audit also found the one real pre-registered hypothesis carries
   `mechanism_reasoning = "See docs/14 §1 / docs/24 §1."` — so
   `register_hypothesis`'s non-empty guard passed on a **circular
   reference**. The M71 claim that code enforced mechanism reasoning
   holds formally but not substantively.
2. **§1.2 counterparty reasoning.** Absent everywhere; recorded as an
   open gap rather than an N/A, since no one has made the reasoned
   claim that no counterparty is identifiable either.
3. **§20 stop-distance conformance** against RSK-08/09 — never
   measured, because the strategy has produced zero real trades.
4. **§21 degradation signal** — undefinable without a validated
   baseline to degrade from (B-11 open).

Two further findings, both recorded without changing behaviour:
`atr_floor` is implemented as `0` with range `0–0`, so **§7's C-05
volatility floor is inert** and every result to date was produced
without one; and a 5-minute candidate-freshness window is implemented
but was unspecified by the spec, now logged as OD-7.

Supplying items 1 and 2 is a strategy-design act reserved to the owner
— inventing either to clear a checklist is the fabrication P-11/P-14
forbid, so this milestone deliberately stops short of it.

### M73 — Trend Pullback Implementation

- **Goal:** Implement the first strategy, 1:1 from its approved spec.
- **Scope:** The strategy module itself, against the existing
  `strategies.framework` (Milestone 4) — no new framework capability
  needed.
- **Deliverables:** The strategy module, passing its own unit tests
  against the spec's own conditions/invalidation rules.
- **Dependencies:** **M72b** (corrected 2026-08-08 from "M72" — the
  retrofit half, M72a, does not satisfy `docs/05` §8's approved-spec
  gate; only sign-off does).
- **Acceptance criteria:** The strategy runs only in its declared
  regimes; a look-ahead audit is green over every decision it produces
  in a fixture backtest.

### M74 — Statistical Validation Battery

- **Goal:** Validate the implemented strategy's own edge quality
  through the full gate battery.
- **Scope:** **Amending** the existing
  [`docs/27-validation-and-promotion-gates.md`](docs/27-validation-and-promotion-gates.md)
  (APPROVED-DRAFT since Milestone 11 — VG-01…10 thresholds are real,
  activated gates, but still labelled research defaults, never
  validated against real trade data) with real validation evidence
  from this strategy's own results; performance analytics (expectancy,
  drawdown, hit rate, regime-conditional distributions); the full
  validation battery (in-sample/OOS, walk-forward, parameter
  perturbation, seeded Monte Carlo, stress scenarios) — calling
  `research.validation_science`/`monte_carlo_scenario_engine`/
  `research.robustness` **directly**, the same way every prior
  milestone in this platform's history has, with no dependency on
  `decision_graph` at all (see Track 2 below for why that dependency
  was removed). **Not to be confused with M76's own, differently-scoped
  metrics** — this milestone's "hit rate"/"regime-conditional
  distributions" measure *trade-outcome* quality (after costs, sizing,
  and stops); M76 measures the raw *signal's* own predictive content,
  independent of any of that.
- **Deliverables:** `docs/27` amended with real validation evidence,
  superseding its "research default" status; a generated validation
  report with "insufficient evidence" as a first-class possible
  verdict, not a failure mode to be papered over.
- **Dependencies:** M73. **Can run in parallel with M75** — they
  answer different questions over the same implemented strategy.
- **Acceptance criteria:** No profitability claim appears anywhere in
  the generated report (P-14); *No Trade* dominates as the spec
  expects.

### M75 — Paper Trading Validation Campaign

- **Goal:** Prove the implemented strategy behaves correctly end to
  end against real historical data — fills happen as expected, no
  crashes, no silent data gaps — using infrastructure that has existed
  since Milestone 13, **months before** the original roadmap's first
  behavioral check (the Shadow Trading Campaign, formerly four phases
  later).
- **Scope:** Running the strategy through the existing `paper` module
  (`PaperBroker`, simulated brokerage and portfolio ledger,
  `SimulatedClock`-driven) over M65's own ingested historical data. No
  new capability is built here — this milestone is entirely about
  *using* Milestone 13's existing infrastructure for the first time
  against a real, non-fixture strategy.
- **Deliverables:** A paper-trading campaign report: order lifecycle
  correctness (fills, rejections, cancellations, expirations all
  observed as the spec expects), no unhandled exceptions over the full
  research period, ledger/position accounting reconciled to zero
  discrepancy.
- **Dependencies:** M65 (historical data), M73 (strategy). **Does not
  depend on M74** — proceed in parallel. Does not depend on any Phase
  C milestone (no live feed, dashboard, or auth required).
- **Acceptance criteria:** A full research-period paper run completes
  with zero unhandled exceptions and zero ledger-reconciliation
  discrepancies. This clears the strategy for M76's own predictive
  analysis; it is also a **recommended gate before investing in Phase
  C** (M77–M81) — finding an operational defect here is far cheaper
  than finding it after the live dashboard/alerting infrastructure has
  been built around a strategy that doesn't actually run cleanly.

### M76 — Predictive Signal Validation

- **Goal:** Validate that the strategy's own generated signals carry
  measurable, statistically real predictive value — information
  content, independent of execution quality, cost, or profitability —
  before committing to the duration and infrastructure cost of a live
  shadow campaign. This is the concrete engineering milestone that
  achieves [`VISION.md`](VISION.md) §3's own Minimum Viable Predictive
  Validation (MVPV) gate.
- **Scope:** A dedicated signal-level analysis, run over both M74's
  backtest-scale signal history and M75's real, operationally-generated
  paper-trading signal history, reusing already-built statistical
  machinery directly rather than inventing new primitives:
  - **Information Coefficient (IC)** — rank correlation between signal
    direction/strength and subsequent realized return over a fixed
    forward horizon, via `analytics.correlation`'s existing Spearman
    implementation (Milestone 40).
  - **Signal-direction hit rate** — was the raw directional call
    correct, independent of stops/targets/costs (distinct from M74's
    own trade-outcome hit rate; see M74's own disambiguation note).
  - **Precision / Recall**, where the signal can be meaningfully framed
    as a binary event (a defined "setup fires" condition).
  - **Alpha versus benchmark** — measured against buy-and-hold XAU/USD
    over the identical evaluation window, the only benchmark that is
    honest for a single-instrument, single-strategy platform.
  - **Signal decay analysis** — how IC changes as the forward-return
    horizon lengthens, via `analytics.lead_lag`'s existing machinery
    (Milestone 42).
  - **Feature attribution** — over the strategy's own real, already-built
    feature set (`intelligence.features`, `feature_mining`'s feature
    library), never a fabricated or externally-sourced feature category.
  - **Regime-by-regime performance** — via `intelligence.RegimeEngine`/
    `analytics.regime` (Milestone 43), reused directly.
  - **False-positive / false-negative analysis**, against the same
    binary framing as Precision/Recall above.
  - **Confidence-score calibration** — if the strategy framework does
    not yet emit a real numeric confidence score on its own output,
    defining and adding one is itself part of this milestone's scope,
    never assumed to already exist.
- **Deliverables:** A predictive-validation report covering every
  metric above, with objective, predefined pass/fail thresholds
  established *before* the evaluation runs (an IC significantly
  different from zero at a defined confidence level; a signal-direction
  hit rate exceeding a defined baseline; positive alpha versus
  buy-and-hold over the evaluated window; no single feature dominating
  attribution implausibly; confidence calibration reasonably
  monotonic). If the evidence is insufficient against those thresholds,
  the report documents the specific deficiencies and the improvements
  required before re-attempting this milestone — never a silent pass.
- **Dependencies:** M74 and M75 (this milestone consumes both bodies of
  signal history). Does **not** depend on M77/M78/M79 (Live Data
  Adapter, Dashboard Scaffolding, Auth/Alerts) — this is offline
  analysis over already-generated signals and can run in parallel with
  that infrastructure build-out. It is a **hard gate on M80** (Shadow
  Trading Campaign) and a **recommended gate on M77** (building live
  streaming infrastructure around a strategy whose information edge
  has not yet been confirmed is exactly the wasted-effort risk this
  reordering exists to avoid, even though nothing about M77 itself is
  unsafe to attempt in parallel).
- **Acceptance criteria:** Every predefined threshold above is met, or
  the milestone is explicitly not passed and Shadow Trading (M80) does
  not proceed until it is re-attempted with a documented improvement.
  This milestone validates the **information edge only** — it makes no
  claim about execution quality or profitability (P-14 applies here
  exactly as everywhere else in this platform).

---

## Phase C — Live Operation (→ MVLS = Version 1.0)

**Why this phase exists:** this is `docs/05` Phase 6, the last phase
before Version 1.0 is met in full, per
[`docs/01`](docs/01-vision-and-scope.md) §3's own definition. Nothing
in this phase begins before Phase B's validated, paper-proven strategy
exists.

### M77 — Live Data Adapter & Signal State Machine

- **Goal:** Stream real-time data through the same vendor contract as
  historical, and drive the live signal lifecycle from it.
- **Scope:** Live data adapter (streaming, same vendor interface as
  M65); live integrity/staleness/spread gating; the live signal state
  machine (`pending → active → stopped/target/expired/cancelled`).
- **Deliverables:** The live adapter; the signal state machine,
  market-data-driven.
- **Dependencies:** M64 (vendor relationship must support streaming,
  not just historical); M74 and M75 both complete. **Recommended, not
  required:** M76 — building live streaming infrastructure around a
  strategy whose information edge has not yet been confirmed is
  exactly the wasted-effort risk this reordering exists to avoid, even
  though nothing about this milestone itself is unsafe to attempt in
  parallel with M76.
- **Acceptance criteria:** Every `docs/03` §10 failure condition
  (integrity not `verified`, feed staleness, spread beyond threshold,
  risk-state store unavailable, audit log unwritable, version registry
  unreachable) demonstrably halts signal production in staging.

### M78 — Dashboard Scaffolding

- **Goal:** Build the operator dashboard's own UI/read-model layer
  against data that already exists, without waiting on the live feed.
- **Scope:** Dashboard v1 (signal feed, risk panel, system health,
  regime panel), built and tested against M75's own paper-trading data
  — a real, working data source that requires no live feed, no auth
  decision, and no dashboard-specific backend work beyond what already
  exists.
- **Deliverables:** The dashboard UI, functionally complete against
  paper data.
- **Dependencies:** M75. **Does not depend on M76 or M77** — proceed in
  parallel, closing what was previously a fully serial dependency
  chain.
- **Acceptance criteria:** Every dashboard panel renders correctly
  against a real M75 paper-trading campaign's own data.

### M79 — Auth, Alert Delivery & Live Wiring

- **Goal:** Resolve B-12 (alert channel) and B-13 (auth/user model);
  connect the dashboard to the live path.
- **Scope:** **Amending** the existing
  [`docs/19-observability-and-runbooks.md`](docs/19-observability-and-runbooks.md)
  (APPROVED-DRAFT since Milestone 12 — its own Sev-1/2/3 scale and
  alert-event catalogue are real, but B-12 is only *informed*, not
  resolved: alert *events* exist with no delivery *channel* yet) with
  the real channel decision; writing the genuinely new
  `docs/20-auth-and-user-model.md` and `docs/21-alert-delivery.md`;
  wiring M78's dashboard to M77's live data.
- **Deliverables:** `docs/19` amended with a real delivery channel;
  `docs/20`/`docs/21` written and approved; the dashboard live-wired;
  the alert channel integration.
- **Dependencies:** M77, M78.
- **Acceptance criteria:** Every Sev-1/2/3 condition in the runbooks
  doc has a demonstrated alert path; auth gates the dashboard for the
  single operator per B-13's own resolution.

### M80 — Shadow Trading Campaign

- **Goal:** Run the strategy through shadow mode — full pipeline,
  real-time data, no publication, segregated records — for the minimum
  clean duration the promotion-gates document (M74) specifies. This is
  now the platform's **third** behavioral/predictive validation, not
  its first — M75 already caught what it could catch without a live
  feed, and M76 already confirmed the information edge itself is real.
- **Scope:** Shadow-mode operation using the already-built `shadow`
  module (Milestone 12), driven by the live data path from M77.
- **Deliverables:** A minimum four-week (or gates-doc-specified,
  whichever is longer) clean shadow run; a shadow campaign report.
- **Dependencies:** M76 (**hard gate** — Predictive Signal Validation
  must pass before a shadow campaign is worth running at all), M77,
  M79 (an operator needs the dashboard/alerts to actually observe the
  campaign).
- **Acceptance criteria:** Zero risk violations, zero replay
  mismatches, every halt condition correctly triggered when tested;
  weekly scheduled live-sample T-REPLAY operational and green
  throughout.

### M81 — First Live Signal Publication (Version 1.0)

- **Goal:** Enable live publication for exactly one validated
  strategy — the literal definition of Version 1.0
  ([`VISION.md`](VISION.md) §3; [`docs/01`](docs/01-vision-and-scope.md) §3).
- **Scope:** Live publication switched on for the single validated
  strategy, using the platform's existing, already-deterministic
  `pipeline.UltronCoordinator` decision path (**not** a `decision_graph`
  migration — see Track 2 for why that is explicitly deferred beyond
  this milestone).
- **Deliverables:** Live publication switched on; the full decision
  trace (the existing coordinator's own replay/audit mechanism)
  available for every published signal and every deliberate *No Trade*
  from day one.
- **Dependencies:** M80 (a clean shadow campaign is the direct
  prerequisite `docs/05` sets, without exception).
- **Acceptance criteria:** A published signal, and a *No Trade*, are
  each independently replayable bit-for-bit from their own recorded
  fingerprint (G-03/P-07) on the first day of live operation, not as a
  later hardening pass. **This is Version 1.0.**

---

## Parallel Tracks

Every milestone below is real, specified future work — none of it
blocks Version 1.0, and none of it should be scheduled ahead of Phase
A/B/C on the assumption that it does. Each track can start at any
point (including now) at the team's discretion.

### Track 1 — AI Agent Plane

**Why this exists, and why it is not on the critical path:**
[`docs/01`](docs/01-vision-and-scope.md) NG-06 / P-04 require every AI
contribution to be structurally incapable of touching a number — which
means, by construction, the platform must already be able to run
correctly with *zero* AI involvement. It does: the Risk Engine's veto,
the strategy framework, and the live signal state machine all function
identically whether or not `ai_gateway` exists. AI Debate is a genuine
safety-margin enhancement for a human operator about to risk real
capital for the first time, which is why it is listed here rather than
in "Beyond Version 1.0" — but it is an enhancement, not a gate.

- **ai_gateway Foundation** — the sole LLM egress point per
  [`docs/05`](docs/05-development-roadmap.md) Phase 7's own deliverable
  list: prompt versioning, cost/latency capture, redaction; Devil's
  Advocate (structured objections from a fixed category set); News
  Summariser; User Communicator — all per a newly-written
  `docs/22-ai-io-schemas.md`. Acceptance: T-SCHEMA proves every
  AI-writable schema contains no decision-path numeric field; an LLM
  outage leaves the pipeline running with an advisory marked
  `unavailable`, never a halt.
- **AI Debate Module** — a standalone advisory step (deliberately
  **not** framed as a `decision_graph` node, decoupling it from Track
  2) wrapping `ai_gateway`'s Devil's Advocate capability; output is
  exclusively structured objections consumed by deterministic
  hold-rules, never a vote that can change a number. Acceptance: a
  boundary test proves no output of this module can reach a
  `risk`/`strategies`/`signals` numeric field directly.

### Track 2 — Decision Graph Backend Migration

**Why this exists, and why it is not on the critical path:**
Milestone 63's own specification named the future modules the Decision
Graph Engine was built to carry — forecasting, Monte Carlo, the Risk
Engine, a portfolio optimizer, AI Debate, a Strategy Lab, the final
trading decision. Every one of those already has a working, real,
non-`decision_graph` implementation today (`analytics`/
`monte_carlo_scenario_engine`, `portfolio`/`capital_allocation`,
`risk.DeterministicRiskEvaluator`, `research.validation_science`,
`pipeline.UltronCoordinator`). `decision_graph` migration is valuable
**architectural unification** for the platform's long-term
explainability/replay story, not new capability, and the highest-value
single migration — `UltronCoordinator` itself — carries real risk: it
means rewriting the exact state machine that gates real capital, once
that capital exists. Doing it *before* Version 1.0 ships adds schedule
risk to the actual goal for zero user-visible benefit; doing it *after*
means the migration can be validated with a full parity suite against
a live baseline that actually matters yet.

- **UltronCoordinator Migration onto Decision Graph** — a
  `decision_graph`-backed execution path for the existing coordinator
  states, run alongside the current implementation behind a flag until
  parity is demonstrated. Acceptance: every existing coordinator test
  passes unchanged; T-REPLAY/T-PARITY show zero divergence over a full
  research-period parity run before the old implementation is ever
  removed.
- **Forecasting Module** — deterministic, versioned forecasting built
  as a `decision_graph` node (closed-form/seeded-statistical only, no
  black-box ML, per `docs/01` NG-03).
- **Monte Carlo Decision Module** — a `StateProvider` bridging the
  already-built `monte_carlo_scenario_engine` (Milestone 30) into
  `decision_graph`'s own `monte_carlo_simulation` state; reuse, not
  reimplementation.
- **Portfolio Optimizer Module** — a `decision_graph`-backed
  `portfolio_impact` state over the already-built `portfolio`/
  `capital_allocation`/`risk_governance` stack; no new optimization
  algorithm.
- **Deterministic Risk Scoring Module** — a `decision_graph`-backed
  `risk_analysis` state, explicitly advisory and structurally
  incapable of reaching `pipeline.risk`'s own live veto path (a
  boundary test proves it) — this is not, and must never become, a
  second Risk Engine.
- **Strategy Lab Node** — once this track exists, re-expresses M74's
  own validation battery as a `decision_graph` node, wrapping the same
  underlying calls rather than replacing them.
- **Final Trading Decision Node** — once this track exists,
  re-expresses M81's own publish/no-publish gate as a `decision_graph`
  node tying every upstream graph state together.
- **Temporal Decision Gate** — resolve PD-11: adopt Temporal only if
  durable multi-day workflows (promotion campaigns, shadow
  orchestration) demonstrably exceed what the persisted state machine
  can do. An evaluation, not an assumption — recorded as an ADR either
  way.

### Track 3 — Research Substrate Completion

**Why this exists, and why it is not on the critical path:**
[`docs/41`](docs/41-self-improving-research-operating-system.md) §11
lists these as designed and specified but not yet built — real work
toward the platform's standing mission
([`VISION.md`](VISION.md) §2: continuously discover, validate, deploy,
monitor, retire, and replace edges). None of it changes whether
Version 1.0's single strategy can go live.

- **ResearchRunner (Continuous Research Operating Infrastructure) —
  Implemented**, `docs/83`. Orchestrates Milestones 65-68's own real,
  unmodified pipeline (import, integrity, certification, feature/regime
  generation, validation reports, research metrics) behind one
  fail-closed command, with an append-only campaign manifest/evidence/
  report history, historical comparison, and an evidence-only dashboard.
  A data-readiness-gated CLI stands in for a live worker, since no
  daemon/deployment infrastructure exists yet — the honest version of
  "continuous," today.
- **Continuous Research Worker Loop** — turn `research_scheduler`'s
  existing deterministic single tick (`run_once()`, Milestone 26) into
  a supervised, continuously-running worker. Genuinely more valuable
  once Version 1.0 is live and unattended operation actually matters
  than it is today. (Distinct from ResearchRunner above: this is about
  `research_scheduler`'s own hypothesis-research job queue, not the
  data/feature/regime pipeline.)
- **Knowledge Graph Event-Sourcing Migration** — convert the sync from
  pull-based (Milestone 25) to genuinely event-sourced. High blast
  radius (new EventBus producers in `discovery`, `edge`, `challenger`,
  `portfolio`) for a read-only reporting layer that structurally never
  gates a decision — worth doing eventually, not urgently.
- **Meta-Research Engine** — process-level research yield/ROI/drift
  metrics, above any one strategy's own health.
- **Research AI Governor** — consumes the Meta-Research Engine's
  rankings to prioritize the next hypothesis batch; governance over
  research *prioritization* only, never strategy promotion or trade
  execution.
- **Governed Research Pilot (backtest/paper-outcome version)** — one
  hypothesis proposed by the Governor, run end-to-end through the
  existing human-gated pipeline, its outcome measured against
  `challenger`/`research.backtest`'s own already-real evidence grades.
  Achievable entirely within this track, with no dependency on Phase
  B/C — the *real* live-outcome version of this loop is named
  separately under "Beyond Version 1.0," since it structurally cannot
  exist before Version 1.0's own strategy has run long enough to
  produce one.

---

## Beyond Version 1.0

Everything past this point is explicitly out of Version 1's own scope
([`docs/01`](docs/01-vision-and-scope.md) §5) and is intentionally
left unscheduled here, matching `docs/05`'s own Phase 8/9 framing:

- **Closing the research loop with a genuine live outcome** — the
  second half of Track 3's Governed Research Pilot, deferred here
  specifically because it requires a real live/paper result from
  Version 1.0's own strategy, which cannot exist before Version 1.0
  does.
- **Learning systems at scale** — mistake intelligence (deterministic
  checks + AI classification), strategy health/drift monitoring,
  champion/challenger shadow campaigns for new candidates, the
  remaining three strategy modules entering through the same pipeline
  as their specs are approved (against M71's own template).
- **Portfolio-level risk activation** — VaR/Expected Shortfall,
  aggregate concentration limits, and multi-position operation, all
  gated on deliberately revisiting the single-position constraint
  ([`docs/01`](docs/01-vision-and-scope.md) B-15) — not a decision to
  make lightly or as a side effect of another milestone.
- **Broker integration and order execution** — read-only account link
  first, order routing only after a dedicated go/no-go ADR
  ([`docs/01`](docs/01-vision-and-scope.md) B-14, NG-01). This retires
  a Version 1 non-goal only by explicit decision, never by drift.
- **Production hardening at scale** — warm standby, key rotation
  drills, dependency/image scanning gates, load/latency verification,
  prop-firm rule profiles.
- **Multi-instrument, multi-user expansion** — both are explicit
  Version 1 non-goals ([`docs/01`](docs/01-vision-and-scope.md) NG-02,
  NG-04); nothing in this roadmap assumes either happens, or that it
  wouldn't require its own vision-and-scope revision first.
