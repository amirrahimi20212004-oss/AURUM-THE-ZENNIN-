# P404 — First Contact

**Date:** 2026-09-21
**Reproduce:** `apps/core/scripts/research/p404/contact.py`
**Raw output:** [`contact.json`](contact.json)
**Built this milestone:** `aurum_core.execution.oanda` — the adapter, 18 tests against recorded responses
**Report:** [The Wire Answers](https://claude.ai/artifact/FzfpSa3bdvqQuwRLrtfqs8)
**Predecessors:** [P350](../p350/00-capital-extraction-intelligence.md), [P351](../p351/00-capital-reality-intelligence.md), [P400](../p400/00-capital-geometry-intelligence.md), [P401](../p401/00-counterparty-reality-verification.md), [P402](../p402/00-execution-reality.md), [P403](../p403/00-reality-contact.md)

> ## Can Aurum communicate with a real broker?
>
> **Yes. It did.** For the first time in this repository's history,
> packets were exchanged with a broker.
>
> ```
> HTTP/2 401 · content-type: application/json · server: cloudflare
> requestid: 79565467296078414
> {"errorMessage":"Insufficient authorization to perform request."}
> ```
>
> No account exists, so every probe was an **unauthenticated, read-only
> GET**. That turns out to establish a great deal, because the paths an
> adapter must handle first are exactly the ones documentation describes
> least.
>
> **Six things were verified that no documentation stated:**
>
> | Finding | Consequence |
> |---|---|
> | The practice API is reachable from this environment | The proxy does not block it — previously unknown |
> | **Missing, invalid and malformed credentials are indistinguishable** | An adapter cannot tell an operator *which* auth fault occurred |
> | **The error envelope is not uniform** — 401 has `errorMessage` alone, 404 adds `errorCode` | Code requiring `errorCode` breaks on auth failure |
> | A non-API path returns `text/html`, not JSON | Parsing every body as JSON raises on the least informative replies |
> | **LIVE and PRACTICE are byte-identical when unauthenticated** | Nothing in a response tells you which account you reached |
> | Responses carry a `requestid` header | OANDA's own correlation id, traceable by their support |
>
> ## The safety finding
>
> `api-fxpractice.oanda.com` and `api-fxtrade.oanda.com` differ by a few
> characters and return *identical* responses to an unauthenticated
> request. **There is no way to tell from the wire which one answered.**
> So `OandaVenue` requires `environment` explicitly, has no default, and
> refuses any value it does not recognise. A configuration slip cannot
> quietly become a live order.
>
> ## The adapter is built
>
> P403 estimated "roughly a day". `aurum_core.execution.oanda` is written
> and tested against responses **captured from the real API**, not from a
> mock. It has never run an authenticated session, because no token
> exists — that remains the single missing piece.

---

## Phase 0 — Reality Contact Registry

| Assumption before P404 | Status now |
|---|---|
| OANDA's API is reachable from this environment | **VERIFIED** — 401 in 0.52s |
| The API serves JSON errors | **PARTIALLY VERIFIED** — JSON on API paths, HTML elsewhere |
| An adapter can classify auth failures | **INVALIDATED** — three distinct faults, one response |
| The error envelope is uniform | **INVALIDATED** — `errorCode` is conditional |
| Practice and live are distinguishable at runtime | **INVALIDATED** — identical unauthenticated |
| A timeout is a distinct, real failure mode | **VERIFIED** — reproduced against the streaming host over HTTP/2 |
| An `OandaVenue` can be implemented today | **VERIFIED** — it is, and is tested |
| The adapter works against a live account | **UNVERIFIED** — no token exists |
| Rate limits are discoverable before hitting them | **UNVERIFIED** — no rate-limit headers on any observed response |

## Phase 1 — OANDA Capability Matrix

| Capability | Status | Evidence |
|---|---|---|
| Practice host resolves and serves TLS | **MEASURED** | `api-fxpractice.oanda.com`, HTTP/2, Cloudflare |
| Live host resolves and serves TLS | **MEASURED** | `api-fxtrade.oanda.com`, 401 |
| Streaming host resolves | **MEASURED** | 405 over HTTP/1.1; hangs over HTTP/2 |
| Bearer token auth | DOCUMENTED | personal access token from the account portal |
| Practice account requires no funding or identity check | DOCUMENTED (P403) | not yet exercised |
| Order endpoint | DOCUMENTED | `POST /v3/accounts/{id}/orders` |
| Position endpoint | DOCUMENTED | `GET /v3/accounts/{id}/openPositions` |
| Order-by-client-id lookup | DOCUMENTED | `@{clientExtensions.id}` syntax |
| Rate limits | **UNKNOWN** | no rate-limit headers observed on any response |
| Token lifetime / rotation | **UNKNOWN** | not stated in anything retrieved |

**Two capabilities remain entirely unknown and both matter operationally.**
Rate limiting cannot be planned for if it is undiscoverable until hit, and
token expiry cannot be handled if its lifetime is unstated.

## Phase 2 — Adapter Gap Report

**Can an `OandaVenue` be implemented today? Yes — and it now is.**

`aurum_core.execution.oanda` implements the `VenueAdapter` seam:

| Method | Mapping |
|---|---|
| `submit` | `POST /v3/accounts/{id}/orders`, side as the sign of `units`, idempotency key as `clientExtensions.id`, carrying `timeInForce` and `positionFill` |
| `poll_fills` | `GET /v3/accounts/{id}/orders/@{client_order_id}` |
| `cancel` | `PUT /v3/accounts/{id}/orders/@{client_order_id}/cancel` |
| `positions` | `GET /v3/accounts/{id}/openPositions`, netting long and short |
| `confirm` | Refuses — OANDA has no confirmation step, and saying so beats silence |

**What remains missing:** a token. Nothing else.

**What is deliberately not handled, and is recorded rather than hidden:**
rate limiting (undiscoverable), token refresh (lifetime unstated), and
streaming (the HTTP/2 hang makes a streaming client a separate problem).

## Phase 3 — Reality Contact Path

| Step | Status |
|---|---|
| Network reachability | **DONE** — measured this milestone |
| Valid token | **MISSING** — ~10 minutes, Amir |
| Authenticated session | Blocked on the token |
| Account query | Adapter written, untested against a real account |
| Price query | Not implemented — not needed for a first order |
| Order submission | Adapter written |
| Order acknowledgement | Adapter written |

**Every step except the token is built.**

## Phase 4 — Failure Catalogue

Graded by whether the failure was **measured**, merely handled, or neither.

| Failure | Handled? | Evidence |
|---|---|---|
| Missing token | Yes | **MEASURED** — 401, exact body recorded |
| Invalid token | Yes | **MEASURED** — identical to missing |
| Malformed auth header | Yes | **MEASURED** — identical again |
| Unknown endpoint | Yes | **MEASURED** — 404 with `errorCode` |
| Non-JSON body | Yes | **MEASURED** — 403 `text/html` from the root path |
| Malformed JSON body | Yes | Handled; not observed in the wild |
| Request timeout | Yes | **MEASURED** — HTTP/2 hang against the streaming host |
| Order rejected | Yes | Reason passed through verbatim |
| Position read fails | Yes | **Raises** rather than returning an empty book |
| Rate limiting | **No** | No headers observed; undiscoverable in advance |
| Token expiry | **No** | Lifetime unstated |
| Disconnect mid-stream | **No** | Streaming not implemented |

**The position-read case deserves its own line.** Returning an empty tuple
on a failed read would make the reconciler compare the local book against
nothing and **report agreement** — the most dangerous possible answer. It
raises instead.

## Phase 5 — Assumption Exposure Matrix

Which of Aurum's assumptions have now faced a real API?

| Assumption | Exposed? |
|---|---|
| The host is reachable | **YES** — measured |
| Error bodies parse as JSON | **YES** — and partially falsified |
| Auth failures are classifiable | **YES** — falsified |
| A timeout is distinct from a rejection | **YES** — reproduced |
| Environments are distinguishable | **YES** — falsified |
| An idempotency key round-trips | **NO** — needs an authenticated write |
| A fill is reported as expected | **NO** |
| Reconciliation detects a real divergence | **NO** |
| Order state transitions match the venue's | **NO** |
| Costs match the model | **NO** |

**Five exposed, five untouched.** Everything on the unexposed half needs a
write, and a write needs a token.

## Phase 6 — Reverse Contact Tree

```
First paper order acknowledged
└── POST /v3/accounts/{id}/orders returns orderCreateTransaction
    ├── Adapter maps OrderIntent to the v20 payload   [BUILT, tested]
    ├── timeInForce + positionFill present            [BUILT in P403]
    ├── clientExtensions.id carries the key           [BUILT, tested]
    └── Request is authenticated
        ├── Token present in config                   [MISSING — 2 min]
        ├── Account id known                          [MISSING — with the account]
        └── Practice account exists                   [MISSING — 10 min]
            └── Host reachable                        [VERIFIED this milestone]
```

**One leaf moved from MISSING to VERIFIED this milestone. Three remain and
all three are the same fifteen minutes.**

## Phase 7 — Execution Falsification

What evidence would prove the stack still cannot survive real deployment?

- **A successful order whose fill never appears** under `poll_fills` —
  OANDA reports fills as transactions, and the adapter reads them off the
  order resource. If that mapping is wrong, orders would look unfilled
  while positions moved. **Untested and the most likely remaining defect.**
- **Rate limiting arriving as a Cloudflare challenge** rather than an
  OANDA JSON error — the body would be HTML and the adapter would report a
  useless reason. Handled without crashing; not handled usefully.
- **A token that expires mid-session**, which nothing currently detects.
- **`clientExtensions` rejected** on the account type actually opened,
  which OANDA's documentation says happens on MT4-linked accounts. That
  removes idempotency entirely and is a reason to choose the account type
  deliberately.
- **An h2 client being adopted later**, reintroducing the hang the current
  HTTP/1.1 transport cannot produce.

**The honest position:** six assumptions were replaced with measurement and
five remain untested. P403 warned the first real connection would probably
find more gaps. It found six — and the five untested ones are all on the
write path, which is where mistakes cost money.

## Phase 8 — Capital Intelligence Registry Update

| Category | Entry | Grade |
|---|---|---|
| Broker evidence | OANDA practice and live hosts reachable, HTTP/2, Cloudflare | **MEASURED** |
| API evidence | 401 body: `{"errorMessage":"Insufficient authorization to perform request."}` | **MEASURED** |
| API evidence | Error envelope non-uniform; `errorCode` conditional | **MEASURED** |
| API evidence | `requestid` header present on API responses | **MEASURED** |
| Authentication evidence | Three credential faults, one indistinguishable response | **MEASURED** |
| Deployment evidence | Practice and live indistinguishable from the wire | **MEASURED** |
| Execution evidence | `OandaVenue` implements the full adapter seam, 18 tests | **MEASURED** (against recorded responses) |
| Execution evidence | Authenticated round trip | **UNVERIFIED** |

---

## The eighteen questions

**1. What is currently verified?** That OANDA is reachable; the exact shape
of its auth, routing and non-API error responses; that credential faults
are indistinguishable; that environments are indistinguishable; that a
timeout is real and protocol-dependent.

**2. What remains unverified?** Everything requiring a write. Rate limits,
token lifetime, fill reporting, reconciliation against real positions.

**3. What assumptions survived P403?** That OANDA is the right first
target; that a client order id is supported; that the adapter is about a
day's work.

**4. What failed P403?** Nothing from P403 failed. P404 falsified three
things P403 had *assumed rather than measured*: uniform error envelopes,
classifiable auth failures, and distinguishable environments.

**5. Is OANDA still the best first target?** **Yes**, and now for a
measured reason rather than a documented one: it answered.

**6. Can Aurum implement `OandaVenue` today?** It has. Tested against real
recorded responses.

**7. What is missing?** A practice account and a token.

**8. Shortest path to authenticated API contact?** Register the account,
generate a token, put it in `apps/core/.env`. About fifteen minutes.

**9. Shortest path to a first account query?** The same fifteen minutes —
`GET /v3/accounts` is one call once a token exists.

**10. Shortest path to a first price query?** Not implemented and not
needed for a first order; roughly an hour if wanted.

**11. Shortest path to a first paper order?** Token, then one `submit`
call for the minimum unit, then `poll_fills` and `reconcile`.

**12. What assumptions remain untested?** The five on the write path:
idempotency round-trip, fill reporting, reconciliation, state transitions,
cost model.

**13. Highest-risk unknown?** **Fill reporting.** OANDA reports fills as
transactions and the adapter reads them off the order resource. If that
mapping is wrong, orders look unfilled while positions move — the failure
that produces a position nobody is tracking.

**14. Highest-value next action?** Register the practice account.

**15. What should Amir do next?** Register at OANDA (email only, no
funding, no identity check), generate a personal access token, and put it
in `apps/core/.env` beside the LSE key. Record the account id.

**16. What should Aurum build next?** Nothing until the token exists. Then:
exercise `poll_fills` against a real filled order, because that is the
highest-risk unknown.

**17. What should Aurum stop building?** Unchanged since P400 — anything in
the research direction.

**18. Shortest evidence-backed path to first broker communication?**
Already travelled for reads. For writes: account → token → one order.

---

## Verdict

**Aurum has made contact.** Six milestones of pricing, verifying and
architecting against documents, and this one exchanged packets. The
findings were not what the documentation implied: three properties that
every previous milestone had assumed — uniform errors, classifiable auth
failures, distinguishable environments — are all false, and each was
falsified in under a second by a request that carried no credentials.

**The adapter is written and the remaining gap is fifteen minutes of a
person's time.** That is the smallest the gap has ever been.

**What this milestone cannot claim:** no authenticated request has ever
been made. Five assumptions remain untested and all of them live on the
write path. The single most likely remaining defect is fill reporting,
because OANDA models fills as transactions and the adapter reads them off
the order — a mapping that is plausible, documented, and completely
unexercised.

**Reproducibility.** Every probe re-runs from
`scripts/research/p404/contact.py`. All are unauthenticated read-only GETs
against a public endpoint; no account exists, no credentials were sent,
no order was placed and nothing was modified. The adapter's tests replay
responses captured from the real API rather than from a mock, and
`RecordedTransport` raises rather than inventing a response it does not
hold.
