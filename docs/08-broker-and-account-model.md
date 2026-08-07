# /docs/08-broker-and-account-model.md

# Project Aurum — Broker and Account Model

| Field | Value |
|---|---|
| Document ID | DOC-08 |
| Status | APPROVED-DRAFT — **B-04/B-05 remain open** (see §7: this document defines the *model* and *interface*, and provides research-default/synthetic *values* so a real sizing engine can be built and tested today; it does not, and cannot, confirm a real broker's actual facts); **"Broker" reviewed as an abstraction, confirmed already venue-neutral, no rename needed — Milestone 67, see §9** |
| Version | 0.2.0 |
| Resolves | Neither B-04 nor B-05 (both remain open — see §7). Unblocks the *structure* of the sizing arithmetic docs/03 §8 already flags as "blocked by B-04/B-05," per that same section's own distinction between the engine's structure (not blocked) and the sizing spec (blocked pending real broker facts) |
| Written | Milestone 10, per direct instruction ("Do not assume missing documents exist. If docs/08 is absent, create it as part of this milestone") |
| Scope discipline | This document owns the **account/instrument data model** — which fields exist, their types, and (clearly labelled) research-default values for testing. It does not own risk *rules* (docs/09), sizing *arithmetic* (docs/09 §5, implemented in `risk.sizing`), or execution/broker connectivity (out of scope for this and every prior milestone, NG-01). |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), PD-xx (DOC-01 §4), ADR-0003 (numeric determinism, `Price`), ADR-0010 (`DecimalValue`).

---

## 1. Purpose and Honesty Statement

B-05 ("Account and sizing model — nominal account vs read-only broker link vs prop profile; currency") and B-04 ("Broker contract specifications — lot conventions, margin, quote basis") are both open. No broker connection exists anywhere in this platform (NG-01: "No order execution or broker order routing... execution exists only inside the backtest simulator"), and none is being added by this milestone. This document therefore cannot state a single real, confirmed fact about an actual broker or account.

What it *can* do, honestly: define a **provider/broker-neutral data model** — the shape every account/instrument fact must take, in the platform's existing exact-decimal discipline (ADR-0003/ADR-0010) — and populate it with **explicitly labelled research-default/synthetic values** representative of a plausible nominal account, so `risk`'s sizing arithmetic (docs/09) has real, typed, testable inputs instead of either (a) fabricated silent constants buried in code, or (b) no sizing engine at all. Every value below is marked `[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]`. None may be read as a claim about Aurum's eventual real broker, account size, or trading conditions.

This mirrors `docs/10`'s own precedent for activating a real engine against honest, unvalidated defaults (regime thresholds there; account/instrument facts here) — same discipline, applied to a different blocker pair.

## 2. Scope: What This Model Covers

- **`AccountState`** (§3): a point-in-time, caller-supplied snapshot of account-level facts (balance, equity, margin, trading state).
- **`InstrumentMetadata`** (§4): static per-instrument broker/contract facts (contract size, tick economics, size limits, margin rate).
- **`PortfolioState`** (§5): the platform's own view of currently-open risk exposure — see §5 for why this is *not* a broker-fetched position list.
- **`CostAssumptions`** (§6): the same three-component cost model already approved for backtesting (DOC-11 §5), restated as a `risk`-owned type so `risk` never needs to import `research`.

None of these types is fetched autonomously by `risk` — `risk` may import only `common`, `registry`, `audit` (docs/03 §4); it has no path to a broker, and no other module in this platform has one either. Every instance of every type in this document is an **explicit input**, constructed by the caller (a research/backtest harness today; a future live integration once B-04/B-05/NG-01 are revisited) and passed into `DeterministicRiskEvaluator.evaluate(...)`. This is a direct, deliberate consequence of §1: a model cannot autonomously read facts nobody has connected it to.

## 3. `AccountState`

| Field | Type | Meaning |
|---|---|---|
| `account_id` | `str` | Opaque identifier for the account this snapshot describes. Format unresolved, same status as every other identifier under ADR-0008 — carried as an opaque non-empty string. |
| `account_currency` | `str` | ISO-4217-shaped currency code (e.g. `"USD"`). |
| `account_balance` | `DecimalValue` | Closed-trade balance, excluding any currently-open unrealised P&L. |
| `account_equity` | `DecimalValue` | `account_balance` adjusted for `unrealised_pnl` — the real-time net worth figure sizing must actually use (§9's `riskable_equity` derivation, docs/09 §5). |
| `unrealised_pnl` | `DecimalValue` | Mark-to-market P&L of currently-open exposure. May be negative. |
| `realised_pnl_today` | `DecimalValue` | Cumulative realised P&L since the most recent daily reset boundary (docs/07's existing daily-candle-boundary convention — see §5's note on why `risk` does not compute this boundary itself). |
| `daily_start_equity` | `DecimalValue` | `account_equity` as of the most recent daily reset boundary — the reference point PD-12's daily loss limit measures drawdown against. |
| `used_margin` | `DecimalValue` | Margin currently committed to open exposure. |
| `leverage` | `DecimalValue` | Account-level maximum leverage ratio (e.g. `20` for 20:1), an account-side ceiling distinct from the instrument-level `margin_requirement_rate` (§4) actually used in sizing arithmetic — real brokers frequently apply an instrument-specific margin rate independent of the account's nominal maximum, especially for metals. |
| `trading_state` | `Literal["active", "restricted", "halted"]` | Collapses "broker restrictions" (Part A's field) into one tri-state flag. **Simplification, disclosed**: a real broker may expose a richer set of restriction *reasons* (e.g. margin call, KYC hold, regulatory restriction); modelling each would require enumerating restriction taxonomies no real broker connection exists to confirm (B-04). `"restricted"`/`"halted"` are suficient today to drive a conservative veto; the *reason* a real integration would need is deferred to that integration's own design. |
| `as_of` | `datetime` (UTC) | Snapshot timestamp — the input `ACCOUNT_STATE_STALE` (docs/09 §4) measures freshness against. |

**Derived, not stored** (`risk.account.AccountState.free_margin` property): `free_margin = account_equity - used_margin`. The Part A field list separately names `available_margin` and `free_margin`; without a real broker margin API (B-04) there is no honest way to compute a distinct "available for new positions" figure that differs from the standard equity-minus-used-margin definition — a real broker's `available_margin` may apply additional buffers this model cannot fabricate. This document therefore treats them as **one concept**, `free_margin`, and documents the simplification rather than inventing a second, indistinguishable number.

### 3.1 Research-default synthetic instance

`[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]` — a nominal $100,000 account, no open exposure, full margin available:

| Field | Value |
|---|---|
| `account_currency` | `"USD"` |
| `account_balance` / `account_equity` / `daily_start_equity` | `100000.00` |
| `unrealised_pnl` / `realised_pnl_today` | `0.00` |
| `used_margin` | `0.00` |
| `leverage` | `20` |
| `trading_state` | `"active"` |

Rationale: a round, easily-audited nominal figure — chosen for testability, not because it approximates any real or intended account size. `research.fixture_risk`/tests construct their own `AccountState` instances explicitly; this default exists only as a documented reference point, never a code default silently applied when an account state is omitted (docs/09 §4: a missing account state is `ACCOUNT_STATE_MISSING`, never a silent fallback to this or any other value).

## 4. `InstrumentMetadata`

| Field | Type | Meaning |
|---|---|---|
| `instrument` | `str` | e.g. `"XAU/USD"` (PD-01 — the only instrument in v1). |
| `contract_size` | `DecimalValue` | Units of the underlying per 1.0 lot. |
| `tick_size` | `DecimalValue` | Minimum price increment. |
| `min_size` / `max_size` / `size_increment` | `DecimalValue` | Broker-enforced position-size bounds and granularity, in lots. |
| `margin_requirement_rate` | `DecimalValue` | Fraction of notional value required as margin (e.g. `0.05` ⇒ 20:1-equivalent). |

**Derived, not stored** (`risk.account.InstrumentMetadata.tick_value` property): `tick_value = tick_size * contract_size`. This assumes a *linear* instrument quoted in the account's own currency (true for XAU/USD against a USD account — no FX conversion step). **Disclosed simplification**: a genuinely multi-instrument or multi-currency-account future would need a separate FX conversion step this model does not include (Part H's own instruction: "the data model must not hard-code a single-instrument future" — this document's *type shape* (one `InstrumentMetadata` per instrument, looked up by `instrument` string) already supports that; the linear/same-currency *arithmetic* simplification is what would need extending, not the shape).

### 4.1 Research-default synthetic instance (XAU/USD)

`[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]`:

| Field | Value | Basis |
|---|---|---|
| `contract_size` | `100` (troy oz / lot) | A commonly-used gold CFD/futures lot convention — **not confirmed for any broker Aurum will actually use**; stated only so `tick_value` is computable for tests. |
| `tick_size` | `0.01` | Matches the platform's existing price-quoting convention (two decimal places, consistent with every `Price`-typed XAU/USD value already in `marketdata`). |
| `min_size` | `0.01` lots | Common retail-CFD minimum; synthetic. |
| `max_size` | `50` lots | A conservative synthetic ceiling — deliberately far above any size PD-12's 0.25%-of-equity default risk would ever produce on the §3.1 nominal account, so it constrains nothing in ordinary testing and exists only so `SIZE_ABOVE_MAXIMUM` is a reachable, testable code path. |
| `size_increment` | `0.01` lots | Matches `min_size` — no fractional-of-minimum increments. |
| `margin_requirement_rate` | `0.05` (20:1) | Matches the §3.1 account's synthetic `leverage`. |

## 5. `PortfolioState` — Why Not a Broker-Fetched Position List

Part H asks for a data model covering current open cash risk, pending approved risk, strategy/direction/instrument-level risk, correlated-group risk, and daily/weekly realised loss. A live system would source "current open positions" from a broker connection; none exists (§1). This platform also has **no persisted position-lifecycle ledger anywhere** — `research.execution.ExecutionSimulator` tracks pending/open simulated trades only in per-run memory (`research/execution.py`'s own `_PendingTrade`, never written to a table), and `risk.risk_decisions` (docs/03 §8's "current risk-state ledger, its own schema") records every *decision* `risk` has made, but not what happened to an approved candidate afterward — `risk` is never told when a position closes, because nothing in the platform tells it.

Inventing an auto-tracked, `risk`-owned position ledger now — without any real fills, any live signal path, or even a persisted backtest position table to source it from — would fabricate a capability this milestone was not asked to build (OUT OF SCOPE explicitly excludes broker execution and live signal publication; building a fills-tracking ledger with nothing to feed it would be exactly this kind of invented plumbing). Per Part H's own permission ("even if partially synthetic"), this document instead defines `PortfolioState` as an **explicit, caller-supplied snapshot** — structurally identical in spirit to `AccountState` (§3): a fact the evaluator consumes, never one it autonomously derives.

| Field | Type | Meaning |
|---|---|---|
| `as_of` | `datetime` (UTC) | Snapshot timestamp. |
| `open_positions` | `tuple[OpenExposure, ...]` | Every currently-open exposure the caller knows about. |
| `weekly_start_equity` | `DecimalValue` | Equity as of the most recent weekly reset boundary — PD-12's weekly loss limit reference point. Kept here rather than on `AccountState` because weekly aggregation is a `risk`-side bookkeeping concept the account statement itself does not carry (unlike the daily figures a broker statement typically does report). |
| `weekly_realised_pnl` | `DecimalValue` | Cumulative realised P&L since the weekly reset boundary. |
| `full_risk_losses_today` | `int` | Count of today's closed trades that lost the full planned risk (realised R ≤ −1) — PD-12's loss-streak counter. |

`OpenExposure` (one currently-open position, as known to the caller):

| Field | Type | Meaning |
|---|---|---|
| `strategy_id` | `str` | |
| `direction` | `Literal["long", "short"]` | |
| `instrument` | `str` | |
| `approved_cash_risk` | `DecimalValue` | The `cash_risk` (docs/09 §5) that was approved for this still-open position — the figure every portfolio-level limit (docs/09 §4) sums over. |
| `opened_at` | `datetime` (UTC) | |

**Derived** (`risk.account.PortfolioState` properties, never stored): `total_open_cash_risk`, `open_cash_risk_by_strategy(strategy_id)`, `open_cash_risk_by_direction(direction)`, `open_cash_risk_by_instrument(instrument)`, `position_count`.

**Correlated-group exposure — explicitly deferred, not fabricated.** Part H forbids inventing a correlation matrix. XAU/USD is v1's only instrument (PD-01); with one instrument, "correlated-group exposure" and "instrument-level exposure" are definitionally the same computation (`open_cash_risk_by_instrument`) — there is no second instrument to correlate against. A genuine cross-instrument correlation model is deferred until a second instrument and real co-movement data both exist (neither does).

**Reset-boundary computation is explicitly out of this document's scope.** *Which* timestamp counts as "the most recent daily/weekly reset boundary" is `docs/07`'s existing daily-candle-boundary convention (17:00 `America/New_York`, DST-aware) — owned by `intelligence.sessions`, a module `risk` may not import (docs/03 §4). Constructing a correctly-boundaried `PortfolioState` is therefore the **caller's** responsibility (the research/backtest harness today), exactly as constructing a correctly-timestamped `AccountState` already is.

## 6. `CostAssumptions`

Structurally identical to the already-approved `research.execution.CostModel` (DOC-11 §5: spread, slippage, one of flat/rate commission, no built-in default). Restated as a `risk`-owned type — `risk.account.CostAssumptions` — purely because `risk` cannot import `research` (docs/03 §4's import matrix runs `research → pipeline → risk`, never the reverse); this is a structural mirror of an already-approved concept, not a new one, and `research.backtest`'s Milestone 10 integration (docs/09 §7) constructs a `CostAssumptions` from its own `CostModel` at the call boundary.

| Field | Type | Meaning |
|---|---|---|
| `spread` | `DecimalValue` | Same DOC-11 §5 semantics — charged once per round trip, worse entry fill. |
| `slippage` | `DecimalValue` | Same DOC-11 §5 semantics — additional worse-fill adjustment, entry and exit. |
| `commission_flat` | `DecimalValue \| None` | Mutually exclusive with `commission_rate` (same DOC-11 §5 rule). |
| `commission_rate` | `DecimalValue \| None` | |
| `as_of` | `datetime` (UTC) | When these cost assumptions were themselves last confirmed current — the input `DATA_STALE` (docs/09 §4) measures freshness against. `CostModel` (DOC-11) has no such field because a backtest's cost model is fixed for the whole run; a live risk evaluation needs to know whether its *spread quote* is fresh, hence the addition here. |

No component has a built-in default here either, for the identical DOC-11 §5 reason: B-03 (spread/bid-ask availability) remains open, so any concrete number is a modelling input the caller must supply explicitly, never a value this document or `risk` invents.

## 7. B-04/B-05 Resolution Status

**Neither blocker is resolved by this document.**

- **NOT RESOLVED (B-04 — broker contract specifications)**: `contract_size`, `tick_size`, `min_size`/`max_size`/`size_increment`, `margin_requirement_rate` (§4.1) are synthetic placeholders with a stated but unconfirmed basis. No real broker has been contacted or contracted.
- **NOT RESOLVED (B-05 — account and sizing model)**: §3.1's nominal $100,000 account is a testing fixture, not a decision about what kind of account (nominal, read-only broker link, prop-firm profile) Aurum will actually run against, nor its real currency or size.
- **WHAT THIS DOCUMENT DOES RESOLVE**: docs/03 §8's own stated distinction — "Sizing arithmetic spec is blocked by B-04/B-05; the engine's structure... is not" — by providing a real, typed, documented *shape* for every account/instrument fact the sizing arithmetic (docs/09 §5) needs, so that structure can be built and tested against honest synthetic values today, and swapped for real values the moment B-04/B-05 resolve without any change to `risk`'s internal arithmetic (only the *inputs* change).

### Acceptance steps to fully resolve B-04/B-05 (none require guessing)

1. Confirm a broker (or brokers) Aurum will actually connect to, and obtain their real contract specifications (§4's fields) in writing.
2. Decide the account model (nominal ledger vs. read-only broker API link vs. prop-firm evaluation profile) and its real currency/size (B-05's own stated scope).
3. Replace every §3.1/§4.1 synthetic value with the confirmed real figures — a data change, not a `risk` code change, given this document's typed model.
4. Only then may `activation_state` for any strategy/risk-profile combination be reconsidered for `live_eligible` — this document does not and cannot make that determination (docs/09 §8/§9).

## 8. Acceptance Criteria for This Document

- [x] AC-08-1: Every field Part A of the Milestone 10 brief names has a typed home in §3–§6.
- [x] AC-08-2: No field uses a binary float — every monetary/price/size quantity is `DecimalValue`.
- [x] AC-08-3: Every concrete value is labelled `[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]` and carries a stated (if unconfirmed) basis — none is presented as real.
- [x] AC-08-4: `PortfolioState`'s caller-supplied-snapshot design is justified against what the platform can actually compute today (§5), not silently assumed.
- [x] AC-08-5: The instrument-keyed shape of `InstrumentMetadata`/`PortfolioState` does not hard-code a single-instrument future, even though XAU/USD is the only populated instance.
- [x] AC-08-6: B-04/B-05 resolution status is stated precisely — neither resolved — with explicit, actionable next steps (§7).

## 9. Milestone 67 — Is "Broker" the Correct Abstraction?

Per ROADMAP.md M67: Aurum's intended deployment path is paper trading, then funded trading programs, then personal live brokerage accounts (`docs/23` §6). This section answers the milestone's own explicit question directly, before describing what it actually changed (`docs/09` §11 has the mechanism).

### 9.1 Finding

**No type in this document, or anywhere in `risk.account`, was ever actually named "Broker."** `AccountState`, `InstrumentMetadata`, `PortfolioState`, and `CostAssumptions` (§3–§6) are already exactly what a venue-neutral model should be: explicit, caller-supplied snapshots `risk` never fetches itself (§1/§2). A paper account, a funded-evaluation account, and a personal live broker account all construct the *same* four types — nothing here assumes any one of them specifically. "Broker" appears only in this document's own title and in the B-04/B-05 blocker names (`docs/01` §7), never as a code-level concept. **There is therefore nothing to rename, and no redesign is warranted** — the smallest architectural amendment necessary (per this milestone's own instruction) is exactly that: none, to these four types.

### 9.2 What was genuinely missing

Not the account/instrument *shape* — the ability to express a **constraint type** that does not fit any existing field. `docs/23` §6's three post-paper-trading stages (broker demo, live trial, scaled live) implicitly assume a personal-live-account model; nothing anywhere names or accounts for a funded-evaluation program's own distinct rule shapes — a trailing drawdown measured against a high-water mark (not this document's `daily_start_equity`/`weekly_start_equity` fixed-reset figures, docs/09 §5.5), a consistency rule, a scaling plan, a minimum-trading-days requirement. "Maximum position size" is explicitly *not* one of these gaps — it is already `InstrumentMetadata.max_size` (§4), constructed differently per venue like every other field here.

`docs/09` §11 adds `risk.venue.VenueConstraintCheck` (a `Protocol`, zero concrete implementations shipped — see that section for the full design and why) and `risk.venue.VenueProfile` — a small, additive, downstream extension. **This document's own types (§3–§6) are completely unchanged by that addition.** The deterministic sizing engine itself (`risk.sizing`) is untouched; only `DeterministicRiskEvaluator`'s optional inputs grew a new, opt-in venue-specific channel.

### 9.3 Alternatives considered

1. **Rename `AccountState`/the document itself around "Venue" or "ExecutionVenue" terminology.** Rejected: nothing about the existing names is broker-specific in practice (§9.1); renaming working, tested, already-approved types for a purely cosmetic reason would be a needless breaking change this milestone's own "do not redesign" instruction explicitly warns against.
2. **Add funded-program-specific fields directly to `AccountState`/`PortfolioState`** (e.g. `high_water_mark`, `trading_days_elapsed`). Rejected: with no real funded program's rules confirmed, any such field's exact definition (what resets it, what counts as a "trading day") would be invented, not confirmed — precisely what this milestone's own instructions prohibit. `docs/09` §11's Protocol-based extension point defers that definition entirely to whichever future milestone has real, confirmed rules to implement it against.
3. **Model "venue kind" as a closed enum** (e.g. `Literal["paper", "funded_eval", "personal_live"]`) somewhere in this document. Rejected: `docs/09` §11's `VenueProfile.venue_profile_id` is an open string precisely so a future, real venue never needs this document or `risk.venue` edited to be named — "future execution venues should be addable without changing the sizing engine" (this milestone's own instruction) applies to *naming* a venue, not only to checking its rules.

### 9.4 Assumptions

- A funded-evaluation account and a personal-live account both fit `AccountState`/`InstrumentMetadata`/`PortfolioState`/`CostAssumptions`'s existing shape for everything these types already model (balance, equity, margin, exposure, cost) — only constraint *types* beyond RSK-01..12 needed new plumbing, not the account facts themselves.
- `docs/23` §6's deployment-stage table remains the authoritative process gate for advancing between paper, funded, and personal-live execution — this document does not add or alter a stage.

### 9.5 Relationship to `docs/09`'s deterministic risk evaluation

Unchanged, restated precisely: this document owns the account/instrument/portfolio/cost **data model** (§2, unchanged); `docs/09` owns risk *rules* and sizing *arithmetic*, now including the optional venue-constraint stage (`docs/09` §11); execution/broker connectivity remains out of scope for both documents and for this milestone (NG-01, unchanged).

### 9.6 §7's Acceptance Steps — Confirmed, Nothing to Replace

Objective 3 of this milestone was to replace remaining synthetic values only where genuine confirmed information exists. **None exists.** B-04/B-05 remain exactly as open as §7 already states — no broker has been contacted, no funded-program contract obtained, no account model decided. Every value in §3.1/§4.1 remains `[RESEARCH DEFAULT — SYNTHETIC, NOT A CONFIRMED BROKER FACT]`, unchanged by this milestone. This is confirmed explicitly, not silently skipped.

### 9.7 Remaining open questions

- Which real venue(s) Aurum will actually use at each `docs/23` §6 stage remains an open business decision, same status as B-04/B-05/B-14 (`docs/01` §7).
- No real funded-evaluation program's actual trailing-drawdown/consistency/scaling/minimum-trading-days rules are known — `docs/09` §11's `VenueConstraintCheck` Protocol exists for whichever future milestone has real, confirmed rules to implement against it.
- Whether a real venue's rules ever need account/portfolio facts beyond what `AccountState`/`PortfolioState` already carry is unknown until such a venue's rules are confirmed (`docs/09` §11.5).

---
*End of DOC-08.*
