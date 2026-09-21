# P402 — Execution Reality & First Payout Feasibility

**Date:** 2026-09-21
**Reproduce:** `apps/core/scripts/research/p402/audit.py`
**Raw output:** [`audit.json`](audit.json)
**Built this milestone:** `aurum_core.execution` (contract 60), 31 tests
**Report:** [One Thing Missing](https://claude.ai/artifact/1yhFtFFGytua6rW7rvALrf)
**Predecessors:** [P350](../p350/00-capital-extraction-intelligence.md), [P351](../p351/00-capital-reality-intelligence.md), [P400](../p400/00-capital-geometry-intelligence.md), [P401](../p401/00-counterparty-reality-verification.md)

> ## Can Aurum place a real order today?
>
> **No — and after this milestone exactly one thing is missing instead of
> four.**
>
> | Capability | Before P402 | After |
> |---|---|---|
> | Order state model covering venue uncertainty | paper broker: 2 states | **9 states, tested** |
> | Idempotency key for orders | none anywhere | **content-addressed, tested** |
> | Position reconciliation against a venue | candle data only | **reports divergence, tested** |
> | **Outbound client to a trading venue** | **none** | **still none** |
>
> Measured, not asserted: the audit AST-parses every import in 828 files
> and finds four network-capable modules, all of them read-only market-data
> recorders.
>
> ## The bottleneck is not code
>
> A venue adapter cannot be written against an API nobody has credentials
> for. The remaining work is not `VenueAdapter` — that seam now exists and
> is tested against rejects, timeouts, partial fills and a drifted position
> book. **The remaining work is a brokerage relationship**, and that is a
> thing Amir does, not something Aurum builds.
>
> ## The cheapest way to prove the stack is not a prop firm
>
> A prop evaluation costs its fee before a single order is sent, so the
> first live order would be a paid one. A personal brokerage account with
> an API validates the entire execution path — auth, submit, ack, fill,
> reconcile — for the price of one micro contract. **Path C below
> dominates, and it was not on any previous roadmap.**

---

## Phase 0 — Conclusion Registry

Every conclusion from P350 onward, classified by what actually supports it.

| Conclusion | Milestone | Status |
|---|---|---|
| A zero-edge trader passes a two-barrier challenge at `dd/(target+dd)` | P350 | **MEASURED** — simulator reproduces the closed form |
| Lumpy bets lower the zero-edge pass probability | P350 | **MEASURED** |
| Minimum Viable Edge ≈ −0.027 R | P350 | **INVALIDATED as general** — it is FTMO's number; Topstep's is +0.047 R |
| Counterparty risk may dominate | P350 | **INVALIDATED** — 50% annual failure costs $519 |
| The consistency rule dominates all other risks | P351 | **INVALIDATED** — artifact of an assumed 20–30% band; verified caps are 40–55%, worth $15 |
| The daily drawdown limit is inert at small size | P351 | **MEASURED**, and **VERIFIED** at Topstep (optional, and not a violation) |
| The payout horizon is short, so annual hazard barely compounds | P351 | **MEASURED** |
| Edge and account geometry are one optimisation | P400 | **MEASURED** — sizing advice inverts with drawdown style |
| Sizing down helps under a flat limit and hurts under a trailing one | P400 | **MEASURED** |
| Real futures barrier ratio is 0.333, not 0.556 | P400 | **VERIFIED** (Topstep help centre) |
| Topstep's trail is intraday and unbounded | P400 | **INVALIDATED** — it is end-of-day and locks at breakeven |
| FTMO has no minimum trading days | P400 | **INVALIDATED** — there are four |
| The best-surviving edges need holds prop accounts forbid | P400 | **VERIFIED** for Topstep (flat by 3:10pm CT) |
| Aurum's null results match the published replication base rate | P400 | **INFERRED** — the base rate is verified; the comparison is an inference |
| Topstep's disclosed pass rate is consistent with a zero-edge population | P401 | **MEASURED** against a **VERIFIED** disclosure |
| FTMO is the only firm with independently attested payouts | P401 | **VERIFIED** via secondary reporting of the audit's existence |
| Not one firm can be priced from verified inputs alone | P401 | **VERIFIED** — the gate refuses all three |
| **Execution is the primary bottleneck** | P401 | **MEASURED this milestone** — see Phase 1 |

**Nine conclusions survive as MEASURED or VERIFIED. Five were invalidated,
all five by reading a primary source rather than by better modelling.**

## Phase 1 — Execution Capability Inventory

Scanned from the source tree. Network capability is detected by AST-parsing
imports, so the word `socket` in a docstring is not counted.

| Measure | Value |
|---|---|
| Packages | 60 |
| Python files | 828 |
| Lines of source | 130,429 |
| Network-capable modules | 4 |
| …that are **not** read-only market data | **0** |
| Order-placement functions | 1 (`paper/broker.py: cancel_order`, a simulator) |
| Modules with an order idempotency key | 6 — all in `execution/`, all new this milestone |
| `reconcile()` definitions | 2 — `execution/engine.py` (new), `marketdata/reconciliation.py` (candles) |

**What exists and works:** data acquisition, feature generation, research,
backtesting, simulation, portfolio construction, governance,
reproducibility, risk evaluation, position sizing, and now an order state
machine with reconciliation.

**What does not exist:** a client that can talk to a broker.

## Phase 2 — Execution Gap Analysis

Dependencies from here to a first live trade, in the order they bind:

| # | Dependency | State | Blocker for |
|---|---|---|---|
| 1 | **Brokerage account with API access** | **Missing** | everything below |
| 2 | API credentials in the config seam | Seam exists (`config`), no credentials | 3 |
| 3 | `VenueAdapter` implementation for that broker | **Seam exists and is tested; no implementation** | 4 |
| 4 | Instrument and tick/lot metadata for the venue | `InstrumentMetadata` exists, unpopulated | 5 |
| 5 | Order submission through the engine | **Built and tested** (`execution.ExecutionEngine`) | 6 |
| 6 | Fill collection and state transitions | **Built and tested** | 7 |
| 7 | Position reconciliation | **Built and tested** | 8 |
| 8 | Live monitoring and alerting | Missing | operating safely |
| 9 | Recovery after a process restart | Missing — the engine's book is in memory | operating safely |

**Items 5 to 7 were the bulk of the remaining work and are now done.** The
chain binds at item 1, which is not an engineering task.

**Two gaps this milestone deliberately did not close.** The engine holds
its order book in memory, so a restart loses it — which is precisely when
an `UNKNOWN` order is most dangerous. And nothing monitors a live position.
Both are listed rather than hidden because a system that can place an order
and cannot survive its own restart should not be placing orders.

## Phase 3 — Edge-Venue Compatibility

Extends P401's matrix with a personal account, which changes the answer.

| Edge family | Topstep | FTMO | Apex | Personal account |
|---|---|---|---|---|
| Trend following / time-series momentum | No | **Yes** | No | **Yes** |
| Carry | No | **Yes** | No | **Yes** |
| Cross-sectional momentum | No | No | No | **Yes** (with equity access) |
| Volatility risk premium | No | No | No | **Yes** (with options access) |
| Options flow | No | No | No | **Yes** (with options access) |
| Systematic futures | No | No | No | **Yes** |
| Intraday momentum | Yes | Yes | Yes | Yes |
| Opening range breakout | Yes | Yes | Yes | Yes |
| Mean reversion | Yes | Yes | Yes | Yes |
| Seasonality | No (overnight) | **Yes** | No | **Yes** |

**The personal account is the only venue that can host every surviving
edge**, including the two — VRP and options flow — that touch the one
dataset Aurum actually holds. It has no consistency rule, no trailing
drawdown, no profit target and no counterparty risk. What it lacks is
leverage and free capital, which is the whole reason prop firms were
considered.

## Phase 4 — First Payout Feasibility

| Path | Route | Cost to first live order | Evidence level | Verdict |
|---|---|---|---|---|
| **A** Prop firm | FTMO 2-Step | **$540 before any order** | Geometry VERIFIED, fee UNVERIFIED | Viable, but pays before it proves |
| **B** Personal capital | Own account, own money | broker minimum | No counterparty risk; no leverage | Viable, slow, capital-bound |
| **C** Hybrid | Personal account to validate the stack, then prop | **~one micro contract** | Highest — proves execution before paying a fee | **Dominant** |
| **D** Execution-first | Build the adapter, paper-trade, then decide venue | 0 | Already the state after this milestone | Necessary but insufficient alone |
| **E** Research-first | Keep searching for edge | 0 | Six milestones, 333 DEAD, 0 ACTIVE | Rejected on evidence |

**Path C dominates and was on no previous roadmap.** The reasoning is
narrow and worth stating exactly: a prop evaluation charges its fee before
a single order is sent, so under Path A the first live order Aurum ever
places is a paid one, against a venue whose API it has never exercised, in
an account that fails on a drawdown breach. A personal brokerage account
exercises the identical code path — auth, submit, ack, partial fill,
reconcile, cancel — at the cost of one micro contract, and a bug found
there costs a few dollars rather than $540 and an evaluation.

**This is not an argument for trading personal capital for profit.** It is
an argument that the cheapest possible test of an execution stack is a real
venue with trivial size, and that doing it in the other order pays for the
privilege of debugging under pressure.

## Phase 5 — Primary Constraint

**One constraint, and it is not code: Aurum has no venue relationship.**

Everything downstream is blocked by it and nothing upstream depends on it:

- The venue adapter cannot be written — an API's auth, error codes, order
  types and rate limits are not inferable, and `risk/venue.py` has stated
  since M67 that inventing them is forbidden.
- The execution stack cannot be validated against anything real.
- No firm's rules can be moved from VENDOR_PUBLISHED to MEASURED, because
  MEASURED requires having had an account.
- The behavioural adherence measurement every model has assumed remains
  unmeasurable.

Secondary constraints, in order: process-restart recovery, live monitoring,
and instrument metadata for whichever venue is chosen. All three are days
of work and none binds until the account exists.

## Phase 6 — Research Value Ranking

Scored by whether the work raises the probability of a first trade, a
first payout, or a repeat payout.

| Work | Effect on first payout | Verdict |
|---|---|---|
| Venue adapter for a real broker | Direct — the only blocker | **ACCELERATE** |
| Process-restart recovery for the order book | Direct — gates safe operation | **ACCELERATE** |
| Replicating trend following as a known-positive control | Indirect but diagnostic — Aurum has never tested itself against an effect known to exist | **ACCELERATE** |
| Live monitoring and alerting | Gates operating, not starting | CONTINUE |
| Verifying FTMO's two open parameters | One hour, makes the ELCE a valuation | CONTINUE |
| Capital geometry modelling | Already answered; further precision changes no decision | **PAUSE** |
| Diffusion, persistence, feature mining | Reusable capability, zero validated edges in six milestones | **PAUSE** |
| Novel intraday microstructure search | 333 DEAD, 0 ACTIVE, and the intraday-compatible families have the weakest survival evidence | **STOP** |

## Phase 7 — Minimum Execution Stack

**Built this milestone as `aurum_core.execution`** — a leaf package
(contract 60) importing nothing from `aurum_core`, so an order's whole life
replays without a database or a data feed.

Seven capabilities, and it refuses an eighth:

1. accept an intent and derive its idempotency key,
2. refuse to re-send an order it already holds,
3. submit through a `VenueAdapter`,
4. record every state change as an append-only event,
5. take fills from the venue rather than assuming them,
6. request cancellation, knowing it races a fill,
7. reconcile its own book against the venue's and **report** the difference.

It does not decide what to trade, size a position, or judge a fill. Those
are `risk`, `pipeline` and `execution_analysis`, and folding any of them in
would make the execution path untestable without them.

### The nine states, and why seven of them are new

`paper.broker` models `PENDING_ENTRY | OPEN`, which is correct for a
simulator whose fills are deterministic. A venue produces nine:

`CREATED → SUBMITTED → ACKNOWLEDGED → PARTIALLY_FILLED → FILLED`, plus
`REJECTED`, `CANCEL_REQUESTED`, `CANCELLED`, and **`UNKNOWN`**.

**`UNKNOWN` is what this package is really about.** Every simulator in this
repository shares an assumption so basic it is never written down: that
submitting an order and knowing its outcome are the same event. On a real
venue they are separated by a network. An order that timed out **may be
filled**, and resubmitting it without an idempotency key doubles the
position.

So the engine, on a timeout, moves the order to `UNKNOWN` and **stops** —
no retry, no assumption, no optimistic fill. The state machine permits no
exit from `UNKNOWN` except a transition whose cause is literally
`"reconciliation"`, and `resolve_unknown` requires evidence text it
records. An order does not leave `UNKNOWN` because someone believes it is
fine.

### Reconciliation reports; it never corrects

A local book that silently rewrites itself to match the venue destroys the
only evidence that something went wrong, and the cause of a divergence
matters more than the divergence. `reconcile` returns what disagrees and
changes nothing.

### A defect found in this package's own first draft

`resolve_unknown` computed the order's end state from the **total** of all
fills and applied it while adding only the **first**. With a single fill it
worked; with an order the venue had filled in three pieces it raised
`IllegalTransitionError` and the order could not be resolved at all.

That is the worst possible place for it. An `UNKNOWN` order is already the
dangerous state, and the bug made the only exit from it fail exactly when a
partial fill made the position hardest to establish. It was found by
exercising a path the tests did not cover — a timeout *and* a multi-part
fill — rather than by review, which is the argument for the fault-injecting
double doing both at once. Each fill is now applied with the state it
actually produces, and a regression test covers it.

### Proof

31 tests, and the happy path gets one of them. The rest exercise the paths
that cost money: a timeout that is not a rejection, a retry that must not
duplicate, a venue that deduplicates independently, a cancel that loses to
a fill, an overfill, a fill belonging to another order, a drifted position
book, and an `UNKNOWN` order that resolves to `REJECTED` because the venue
never had it.

## Phase 8 — Deployment Evidence Standard

What must exist before real capital is risked. Nothing here is satisfied by
a backtest alone.

| # | Requirement | Status |
|---|---|---|
| 1 | The execution path exercised against a real venue, any size | **Not met** — no venue |
| 2 | Order idempotency demonstrated against that venue's actual behaviour | Not met |
| 3 | Reconciliation demonstrated to detect a real divergence | Simulated only |
| 4 | Process-restart recovery demonstrated with an open position | **Not met** |
| 5 | A replication of one documented effect, out of sample | **Not met** — never attempted |
| 6 | Cost model validated against real fills, not assumed | Not met |
| 7 | Venue rules encoded as a `VenueConstraintCheck` and tested | Seam exists since M67, no implementation |
| 8 | A written stop condition: what ends the experiment | Not met |

**Requirement 8 is the one most likely to be skipped and the one that
matters most.** A programme with no pre-committed stop condition is how a
$540 experiment becomes a $5,000 one.

## Phase 9 — Reverse Payout Tree

Working backwards from a payout received, every condition that must have
been true:

```
Payout received
└── Payout requested and honoured
    ├── Firm still solvent and honouring          [counterparty, ASSUMED]
    ├── Payout gates met (winning days, consistency) [VERIFIED rules]
    └── Funded account in profit
        └── Trades executed at intended prices
            ├── Fills reconciled to the local book  [BUILT]
            ├── No duplicate from a retry           [BUILT]
            ├── No position lost to a restart       [MISSING]
            └── Orders reached the venue
                ├── Venue adapter implemented       [MISSING]
                ├── Credentials held                [MISSING]
                └── Brokerage account open          [MISSING — binds first]
        └── Evaluation passed
            ├── Rules not breached                  [VERIFIED rules, unenforced in code]
            └── A strategy that is at least zero-edge net of cost
                └── Cost per trade below the barrier [MEASURED: 0.027 R]
```

**Three of the four leaf conditions are the same missing thing.** The tree
has one root cause, and it is the account.

## Phase 10 — Failure Hunting

What would invalidate each surviving conclusion:

- **P350's barrier arithmetic** — a venue that fills at materially worse
  prices than modelled, making the cost-per-trade exceed 0.027 R. Only a
  real fill can show this, which is Phase 8 requirement 6.
- **P351's "counterparty risk is second-order"** — a payout queue longer
  than one cycle, or evidence that denials correlate with profitability.
- **P400's sizing inversion** — a firm whose trailing limit ratchets on
  something other than new highs. The mechanism is arithmetic, so this
  would be a rule difference, not a modelling error.
- **P401's disclosure check** — Topstep restating or withdrawing its
  published statistics, or the population's sizing lying outside the
  modelled grid.
- **P402's "one thing missing"** — discovering that a venue's API requires
  capabilities this stack does not have: streaming-only fills, a session
  model with no idempotency key, or mandatory bracket orders that cannot be
  expressed as a single intent. **Any of those would reopen the design**,
  and none can be ruled out without an API document.

The last one is the live risk. This stack was designed against how venues
generally behave, not against a specific one, and no amount of testing
against my own double can establish that a real API fits it.

## Phase 11 — Capital Intelligence Registry Update

| Category | Entry | Grade |
|---|---|---|
| Verified rules | Topstep: 6% target, 3% MLL, EOD trail, locks at start, 55%/40% consistency, 90/10, flat by 3:10pm CT | VERIFIED |
| Verified rules | FTMO 2-Step: 10%/5% targets, 10% static, 5% daily, 4 min days, 80/20, fee refunded, 14-day payout | VERIFIED |
| Verified payout data | Topstep: 16.8% of Combines passed, 33.3% of funded took a payout (Jan–Dec 2025) | VERIFIED |
| Verified payout data | FTMO: totals independently attested | VERIFIED (secondary) |
| Verified execution requirements | 9 order states, idempotency key, reconciliation, restart recovery | **MEASURED** — built and tested here, except restart |
| Verified venue constraints | Topstep forbids 6 of 10 edge families; neither prop venue can host 4 of 10 | VERIFIED |
| Verified broker constraints | **None** — no broker relationship exists | UNKNOWN |
| Verified deployment requirements | 8-item evidence standard, 1 of 8 partially met | MEASURED |

---

## The twenty questions

**1. What is currently known?** The published rules of two firms; one
firm's disclosed outcome statistics; that a zero-edge population reproduces
those statistics; the exact contents of this repository; and that its
execution gap is now one component wide.

**2. What is currently unknown?** Every broker API's actual behaviour. Apex
entirely. Whether any real trader can hold a mechanical rule. Whether
Aurum's cost per trade clears 0.027 R on a real fill.

**3. What conclusions survived verification?** Nine, listed in Phase 0 —
the barrier arithmetic, the sizing inversion, the short payout horizon, the
inert daily limit, the venue-edge incompatibility, and the disclosure
check.

**4. Which failed?** Five, all by primary source rather than better
modelling: the universal MVE, the counterparty-dominance warning, the
consistency-rule dominance, Topstep's trailing mechanics, and FTMO's
minimum trading days.

**5. What is Aurum capable of today?** Acquiring and validating data,
generating features, running reproducible research under governance,
backtesting, simulating a market, evaluating risk, sizing positions, and —
as of this milestone — managing an order's full lifecycle against a venue
adapter including the failure modes.

**6. What is it incapable of?** Reaching any venue. Surviving its own
restart with an open position. Monitoring a live position.

**7. Can Aurum place a real trade today?** **No.**

**8. If not, why not?** No outbound client to a trading venue exists, and
none can be written without an API to write against. Measured: 4
network-capable modules, all read-only market data.

**9. Shortest path to a first live trade?** Open a brokerage account with
API access → credentials → implement `VenueAdapter` for it → one micro
order. The seam, engine and tests already exist.

**10. Shortest path to a first payout?** Path C: validate the stack on a
personal account at trivial size, then one FTMO 2-Step evaluation, taking
the first eligible payout uncompounded.

**11. Primary bottleneck?** **The absence of a venue relationship.** Not
code, not research, not verification.

**12. What should stop immediately?** Novel intraday microstructure
research.

**13. What should accelerate?** The venue adapter, restart recovery, and a
replication of trend following as a known-positive control.

**14. Best verified opportunity?** FTMO — the only firm with attested
payouts, the only prop venue hosting a surviving edge, and robust to every
perturbation tested in P401.

**15. Which venue should be ignored?** Apex, until its documentation can
actually be read. Not a judgement on the firm — a statement about what can
be priced.

**16. What infrastructure is still missing?** A venue client, order-book
persistence across restarts, live monitoring, and venue instrument
metadata.

**17. What evidence is still missing?** Seven of the eight deployment
requirements, most importantly a real fill and a pre-committed stop
condition.

**18. What should Amir do next?** Open a brokerage account with API access
and retrieve its API documentation. Everything else in this milestone is
already built or is blocked behind that one step.

**19. What should Aurum build next?** A `VenueAdapter` implementation for
whichever broker that turns out to be, then order-book persistence.

**20. Single highest expected-value action available right now?** Opening
the account. It costs an afternoon, unblocks every item in the reverse
payout tree, and is the only action on this list that Aurum cannot do for
itself.

---

## Verdict

**Execution was the bottleneck; it now has one component left, and that
component cannot be built from inside this repository.**

The honest shape of P402 is that it moved a four-part gap to a one-part
gap and then hit something code cannot solve. The order state machine,
idempotency and reconciliation are built and tested against the failure
modes that actually cost money. The venue adapter is a seam with no
implementation, and it will stay that way until there is an API to
implement it against — the same rule `risk/venue.py` has stated since M67,
and the same reason P401 refused to price a firm it could not read.

**The risk worth naming.** This stack was designed against how venues
generally behave, not against a specific one. A real API may require
streaming-only fills, a session model without idempotency keys, or
mandatory bracket orders that a single intent cannot express. Any of those
reopens the design, and no amount of testing against my own double can
rule it out.

**Reproducibility.** Phase 1 reproduces by running
`scripts/research/p402/audit.py`, which measures the source tree rather
than describing it. The execution stack is proven by 31 tests that
exercise rejects, timeouts, duplicate submissions, partial fills,
overfills, cancel races and position divergence. No figure in this document
is an assertion about code that was not scanned or exercised.
