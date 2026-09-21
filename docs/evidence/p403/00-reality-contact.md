# P403 — Reality Contact & Broker Intelligence

**Date:** 2026-09-21
**Sources retrieved:** 2026-09-21, from each broker's own developer documentation
**Changed this milestone:** `aurum_core.execution` — 4 design gaps closed, 42 tests
**Report:** [No Packets Required](https://claude.ai/artifact/M7sPw68hGskXF2uKbiKSyr)
**Predecessors:** [P350](../p350/00-capital-extraction-intelligence.md), [P351](../p351/00-capital-reality-intelligence.md), [P400](../p400/00-capital-geometry-intelligence.md), [P401](../p401/00-counterparty-reality-verification.md), [P402](../p402/00-execution-reality.md)

> ## P402 predicted its own falsification. It was right.
>
> P402 ended with this warning:
>
> > "A real API may require streaming-only fills, a session model with no
> > idempotency key, or mandatory bracket orders that a single intent
> > cannot express. **Any of those reopens the design**, and no amount of
> > testing against my own double can rule it out."
>
> Reading three brokers' actual documentation found **four concrete
> gaps**, and one of them was fatal to the design as shipped.
>
> | Gap found in real documentation | Consequence |
> |---|---|
> | **`time_in_force` absent entirely** | OANDA restricts market orders to `FOK` or `IOC`; Tradovate requires `timeInForce`. **P402's `OrderIntent` could not express a valid order at either venue.** |
> | **Two-phase submission** | IBKR answers a submission with a *question* that must be confirmed at `/iserver/reply/{replyid}` before the order exists. `submit()` had no such response. |
> | **`position_effect` absent** | OANDA's `positionFill` decides whether a buy opens a long or closes a short. A reconciler assuming the first while the venue does the second computes the wrong position from the right fills. |
>
> All three are now modelled, with a new `AWAITING_CONFIRMATION` state.
>
> ## The shortest path to reality is OANDA
>
> It is the only broker of eight where **every fact needed to write an
> adapter was retrieved from primary documentation**: token auth, a free
> practice environment, a documented REST API, and a client-supplied order
> id (`clientExtensions.id`) that Aurum's idempotency key maps onto
> directly. No local gateway, no minimum volume, no business onboarding.

---

## Phase 0 — Reality Gap Registry

| Assumption | Status after P403 |
|---|---|
| A client-supplied order id exists at real venues | **VERIFIED** — OANDA `clientExtensions.id`, IBKR `cOID`, Tradovate `customTag50` |
| An idempotency key is always available | **INVALIDATED** — OANDA forbids `clientExtensions` on MT4-linked accounts |
| Submission is one-phase | **INVALIDATED** — IBKR requires a reply/confirm round trip |
| An order needs only type, side, size and price | **INVALIDATED** — `timeInForce` is mandatory at OANDA and Tradovate |
| A fill simply adds to the position | **PARTIALLY VERIFIED** — true under `OPEN_ONLY`; OANDA's default is `REDUCE_FIRST` |
| Orders can be sent concurrently | **INVALIDATED** — IBKR: do not place another order until the previous is fully acknowledged |
| Paper trading is freely available | **PARTIALLY VERIFIED** — free at OANDA and Tradovate; IBKR requires a real account first; Pepperstone demos expire in 30 days |
| Broker documentation is machine-readable | **INVALIDATED** — IBKR returned HTTP 403 to every direct fetch; Tradovate's reference is a JS-rendered SPA |
| Execution is the bottleneck | **VERIFIED** — unchanged; see Phase 10 |

## Phase 1 — Broker Intelligence Matrix

Graded by what was **retrieved**, not by reputation. "Partial" means facts came from search summaries of the broker's own domain rather than a direct fetch of the documentation page.

| Broker | API | Paper/demo | Client order id | Docs retrieved | Blocking constraint |
|---|---|---|---|---|---|
| **OANDA** | v20 REST + streaming | **Free practice account** | `clientExtensions.id` | **Full** | Not available on MT4-linked accounts |
| **Tradovate** | REST + WebSocket, `demo.tradovateapi.com` | Demo via signup | `customTag50` (purpose unconfirmed) | Partial | `isAutomated` must be true for non-human orders |
| **Interactive Brokers** | Web API (OAuth `private_key_jwt`) | Paper account, **after a real account** | `cOID`, unique for 24h | Partial — **403 on direct fetch** | Retail path needs a **local Java gateway**; reply/confirm step; no concurrent submissions |
| **TradeStation** | REST + FIX | Sandbox / simulator | Not retrieved | Partial | Developer onboarding via business development |
| **Pepperstone** | FIX; cTrader Open API | Demo, **expires in 30 days** | Not retrieved | Partial | **FIX requires AUD$250m monthly volume** |
| IC Markets | Not retrieved | — | — | **None** | — |
| NinjaTrader | Not retrieved | — | — | **None** | — |
| AMP Futures | Not retrieved | — | — | **None** | — |

**Three of the eight named brokers were not researched at all** and are
recorded as such rather than filled in from memory. That is a gap in this
milestone, not a verdict on those brokers.

## Phase 2 — Venue Compatibility

| Broker | Futures | Forex | CFDs | Stocks | Options | Hosts a surviving edge? |
|---|---|---|---|---|---|---|
| OANDA | No | **Yes** | Yes | No | No | **Trend, carry** |
| Tradovate | **Yes** | No | No | No | No | Trend (futures), systematic futures |
| Interactive Brokers | **Yes** | **Yes** | Yes | **Yes** | **Yes** | **All of them** |
| TradeStation | Yes | No | No | Yes | Yes | Trend, cross-sectional, VRP |
| Pepperstone | No | Yes | Yes | No | No | Trend, carry |

**IBKR is the only venue that can host every surviving edge family** —
including the options strategies that touch Aurum's own options-flow data.
It is also the hardest to connect to. That trade-off is the central
finding of Phase 7.

## Phase 3 — Reality Contact Feasibility

| Route | Identity | Funding | Approval | Time to first API call |
|---|---|---|---|---|
| **OANDA practice** | Email registration | **None** | None for practice | **Same day** |
| Tradovate demo | Signup | None | None | Same day |
| TradeStation sandbox | Developer application | Unknown | **Business development contact** | Days to weeks |
| IBKR paper | **Full KYC** | Real account required | Account approval | Days |
| Pepperstone demo | Signup | None | None | Same day, **expires in 30 days** |

**OANDA is the only route verified to reach a live API call with no
identity check, no funding and no approval step.**

## Phase 4 — Execution Readiness: what the documentation broke

P402's stack was designed against how venues generally behave. Checked
against three real API specifications, it held in three places and failed
in three.

**Held:**
- The idempotency key maps onto every venue's client-id field.
- A multi-state order machine matches what venues actually report.
- Separate position endpoints exist everywhere, so reconciliation is
  required rather than optional.

**Failed:**

1. **`time_in_force` was missing entirely.** This is not a refinement.
   OANDA's v20 documentation restricts market orders to `FOK` or `IOC`;
   Tradovate's `placeOrder` requires `timeInForce`. The shipped
   `OrderIntent` **could not express a legal order at either venue**.
   Added, defaulting to `IOC` — because an order that does not fill
   immediately is cancelled rather than left resting at a venue this
   system may lose contact with, and a resting order is a position the
   reconciler cannot see.

2. **Submission is two-phase at IBKR.** Its Web API answers a submission
   with a question that must be confirmed at `/iserver/reply/{replyid}`.
   `submit()` returned only ack, reject or timeout. Added `VenueQuestion`
   and an `AWAITING_CONFIRMATION` state, which can reach acknowledged,
   rejected, cancelled or unknown — but **never filled**, because nothing
   has been accepted to fill.

3. **`position_effect` was missing.** OANDA's `positionFill` takes
   `OPEN_ONLY`, `REDUCE_FIRST`, `REDUCE_ONLY` or `DEFAULT`, and under
   `REDUCE_FIRST` a buy closes a short rather than opening a long. The
   reconciler summed signed fills, which is only correct under one of
   those four. Added to the record and to the identity key.

4. **A venue can ask more than one question.** IBKR's documentation says
   to keep answering "until no further warnings are received deferring the
   client to the reply endpoint". The first version of the confirmation
   state forbade the self-transition, so a second warning would have
   deadlocked the order. Found by re-reading the same sentence that
   produced gap 2.

**Also found and not yet modelled:** IBKR's instruction not to place
another order until the previous is fully acknowledged — a serialisation
constraint the engine does not enforce. Recorded in Phase 6.

### A defect this caused, and the guard now preventing the next one

Adding three fields to `OrderIntent` without adding them to the
idempotency hash meant **a GTC order and an IOC order shared a key** — so
the second would have been silently suppressed as a duplicate of the
first. Exactly the class of bug the package exists to prevent, introduced
while fixing a different one.

Three hand-written tests caught those three fields. They would not catch
the fourth. The guard that replaced them introspects `OrderIntent`'s
declared fields, perturbs each one, and asserts the key changes — failing
if the record ever gains a field without an explicit decision about
whether it belongs in the key.

## Phase 5 — Minimum Viable Deployment

Goal: **one paper order transmitted and reconciled.** Not profitable, not
funded, not live.

1. Register an OANDA practice account (email only, no funding).
2. Generate a personal access token in the account portal.
3. Implement `OandaVenue(VenueAdapter)` — four methods: `submit`,
   `poll_fills`, `cancel`, `positions`, plus `confirm` returning a refusal
   since OANDA never asks.
4. Map `OrderIntent` → v20 order payload, including `timeInForce` and
   `positionFill`, with `clientExtensions.id = client_order_id`.
5. Submit one market order for the smallest unit.
6. Poll transactions, record the fill, reconcile against `/positions`.
7. Close it and reconcile to flat.

Everything except steps 1, 2 and 3 already exists and is tested.

## Phase 6 — Execution Failure Catalogue

| Failure | Modelled? | Where |
|---|---|---|
| Authentication rejected | **No** | adapter concern, unbuilt |
| Token expiry mid-session | **No** | adapter concern, unbuilt |
| Connectivity loss after submit | **Yes** | `UNKNOWN`, resolvable only by reconciliation |
| Order rejected by venue | **Yes** | `REJECTED`, carries the venue's own words |
| Venue asks a question | **Yes** (new) | `AWAITING_CONFIRMATION` |
| Venue asks a *second* question | **Yes** (new) | self-transition permitted |
| Duplicate submission | **Yes** | content-addressed key, checked before the network call |
| Partial fills | **Yes** | `PARTIALLY_FILLED`, multiple fills per order |
| Overfill | **Yes** | refused as an accounting fault |
| Stale/divergent positions | **Yes** | reported, never auto-corrected |
| Cancel loses race to fill | **Yes** | `CANCEL_REQUESTED` can reach `FILLED` |
| Venue outage | Partially | manifests as timeout → `UNKNOWN` |
| **Concurrent submission barred by venue** | **No** | IBKR constraint, unenforced |
| **Process restart with open orders** | **No** | book is in memory (carried from P402) |
| Rate limiting | **No** | adapter concern, unbuilt |

## Phase 7 — Broker Selection

Ranked by deployment simplicity for the actual next step — one paper
order — not by power, popularity or reputation.

| Rank | Broker | Why |
|---|---|---|
| **1** | **OANDA** | The only broker where every fact needed to write an adapter was retrieved from primary documentation. Free practice account, token auth, documented REST, client order id. No gateway, no volume minimum, no onboarding. |
| 2 | Tradovate | Free demo, Bearer auth, futures. Documentation is an SPA, so some fields remain unconfirmed. |
| 3 | TradeStation | Sandbox exists and order types are rich, but access runs through business development. |
| 4 | Interactive Brokers | **Most capable venue and the hardest first step.** Retail Web API needs a local Java gateway; paper requires a funded real account; documentation 403s. Correct destination, wrong starting point. |
| 5 | Pepperstone | cTrader API is reachable but FIX needs AUD$250m monthly volume and demos expire in 30 days. |
| — | IC Markets, NinjaTrader, AMP | **Not researched.** No opinion offered. |

**IBKR is where Aurum should end up and not where it should start.** It is
the only venue hosting every surviving edge, and the only one requiring a
funded account and a local gateway before the first call.

## Phase 8 — First Contact Checklist

Everything required before the first API call, in order:

1. OANDA practice account registered — *Amir, ~10 minutes*
2. Personal access token generated and stored in `apps/core/.env` beside
   the existing LSE key, never committed — *Amir, ~2 minutes*
3. Practice account id recorded — *Amir*
4. `OandaVenue` adapter implemented against `VenueAdapter` — *Aurum, ~1 day*
5. Instrument metadata for one pair (tick size, minimum unit) — *Aurum*
6. A written stop condition: what ends the experiment — *before step 7*
7. One market order for the minimum unit, reconciled — *Aurum*

Steps 1 to 3 cost about fifteen minutes and are the only ones Aurum cannot
do for itself.

## Phase 9 — Reverse Deployment Path

Working backwards from a paper order that transmitted and reconciled:

```
Paper order reconciled against the venue
└── Position endpoint queried and compared    [BUILT]
    └── Fill recorded from a transaction      [BUILT]
        └── Order acknowledged by the venue   [BUILT]
            └── Order accepted for submission
                ├── timeInForce present       [BUILT this milestone]
                ├── positionFill present      [BUILT this milestone]
                ├── clientExtensions.id set   [BUILT]
                └── Request authenticated
                    ├── Token in config       [MISSING — 2 minutes]
                    └── Adapter implemented   [MISSING — ~1 day]
                        └── API docs readable [VERIFIED for OANDA]
                            └── Practice account exists [MISSING — 10 minutes]
```

**Every remaining leaf is now either fifteen minutes of a person's time or
about a day of implementation.** P402's tree had three leaves blocked on
the same missing account; this one has that account plus one adapter.

## Phase 10 — Falsifying P402's Bottleneck Claim

What evidence would prove execution is *not* the bottleneck?

- **A venue offering a fully hosted execution path** — submit a strategy
  rather than orders — would make the adapter unnecessary. None of the
  five researched brokers offers this for external code.
- **Aurum having a verified edge worth deploying.** Six milestones produced
  333 DEAD and 0 ACTIVE, so this does not hold today. If it did, execution
  would still gate it — but the ordering of work would change.
- **A cheaper capital route that needs no execution at all** — for example,
  selling research rather than trading it. Not examined, and outside this
  milestone's scope. It is the one genuine alternative and it is
  unevaluated.
- **The adapter turning out to be weeks rather than a day.** Plausible if
  the first real API contact reveals further gaps, exactly as this
  milestone revealed three.

**The claim survives**, with one honest caveat: P403 found three design
gaps by reading documentation. There is no reason to believe the first
real connection will find zero.

## Phase 11 — Capital Intelligence Registry Update

| Category | Entry | Grade |
|---|---|---|
| Broker evidence | OANDA v20: token auth, free practice, REST + streaming | **VERIFIED** |
| Broker evidence | OANDA: `clientExtensions.id`, forbidden on MT4 accounts | **VERIFIED** |
| Broker evidence | OANDA: market orders restricted to FOK/IOC | **VERIFIED** |
| Broker evidence | IBKR: `cOID` unique 24h; reply/confirm; no concurrent orders | PARTIALLY VERIFIED |
| Broker evidence | Tradovate: `demo.tradovateapi.com`, Bearer, `isAutomated` required | PARTIALLY VERIFIED |
| Broker evidence | Pepperstone: FIX requires AUD$250m monthly volume | PARTIALLY VERIFIED |
| Venue evidence | IBKR is the only venue hosting all surviving edge families | PARTIALLY VERIFIED |
| API evidence | Submission is two-phase at IBKR, one-phase at OANDA | **VERIFIED** |
| Execution evidence | 9 → 10 order states; `time_in_force`, `position_effect`, `automated` | **MEASURED** — built and tested |
| Deployment evidence | OANDA practice: no identity check, no funding, no approval | **VERIFIED** |

---

## The twenty questions

**1. What is currently verified?** OANDA's entire v20 contract — auth,
practice environment, order types, time-in-force restrictions, client
order ids, position fill semantics. Partial contracts for IBKR, Tradovate,
TradeStation and Pepperstone.

**2. What remains unverified?** IC Markets, NinjaTrader and AMP entirely.
Tradovate's `customTag50` semantics. TradeStation's client-id support.
Every broker's rate limits and error taxonomy.

**3. Which assumptions survived?** That a client order id exists at real
venues; that a multi-state machine is needed; that reconciliation is
mandatory; that execution is the bottleneck.

**4. Which failed?** That an idempotency key is always available; that
submission is one-phase; that type/side/size/price is a complete order;
that a fill simply adds to a position; that broker documentation is
machine-readable.

**5. Which brokers are actually usable?** OANDA and Tradovate today,
TradeStation with onboarding, IBKR after a funded account.

**6. Which should be ignored?** Pepperstone's FIX path (AUD$250m volume
floor). No opinion on the three unresearched brokers.

**7. Shortest path to reality?** **OANDA practice.**

**8. Can Aurum connect to a real venue today?** **No.**

**9. If not, what is missing?** A practice account, a token, and an
adapter. Nothing else.

**10. Shortest path to first API contact?** Register an OANDA practice
account and generate a token. About fifteen minutes.

**11. Shortest path to first paper order?** That, plus roughly a day
implementing `OandaVenue` against the existing `VenueAdapter`.

**12. Shortest path to first live order?** The same adapter pointed at the
live host, after a stop condition is written down.

**13. What infrastructure still does not exist?** Any venue adapter;
order-book persistence across restarts; live monitoring; rate-limit and
token-refresh handling.

**14. What evidence still does not exist?** A single real API round trip.
Everything in this milestone is documentation, not contact. Re-running
P402's capability audit after these changes returns the same verdict and
the same single missing capability, which is the correct answer: adding
fields to an order record does not create a network client.

**15. Current bottleneck?** A practice account and one adapter — narrower
than P402's "no venue relationship", and the same shape.

**16. Highest expected-value next action?** Register the OANDA practice
account and generate the token.

**17. What should Amir do tomorrow morning?** Exactly that, then put the
token in `apps/core/.env` beside the LSE key. Fifteen minutes.

**18. What should Aurum build next?** `OandaVenue`, then order-book
persistence.

**19. What should Aurum stop building?** Anything in the research
direction. Unchanged since P400.

**20. Shortest evidence-backed path from simulation to reality?** Practice
account → token → adapter → one paper order reconciled → stop condition →
one live micro order → then, and only then, a prop evaluation.

---

## Verdict

**P402 predicted that a real API would reopen its design, and reading
three of them did — three times.** The most serious was not subtle: the
shipped `OrderIntent` could not express a legal order at either venue that
publishes its requirements, because it had no time-in-force field at all.

That is the value of this milestone and also its warning. Three gaps were
found by reading documentation, without a single byte crossing the network.
**There is no reason to expect the first real connection to find zero.**

**Reproducibility.** Every broker fact carries the domain it was retrieved
from on 2026-09-21. Facts from a direct documentation fetch are marked
VERIFIED; facts from a search summary of the broker's own domain are
PARTIALLY VERIFIED; the three brokers that were not researched are marked
as such rather than filled in. The execution changes are proven by 42
tests, including a structural guard that fails if `OrderIntent` gains a
field without an explicit decision about the idempotency key.
