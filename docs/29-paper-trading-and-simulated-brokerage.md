# /docs/29-paper-trading-and-simulated-brokerage.md

# Project Aurum — Paper Trading Engine, Simulated Brokerage, and Portfolio Ledger

| Field | Value |
|---|---|
| Document ID | DOC-29 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 13, direct task instruction |
| Not a `docs/05` §8 checklist item | See §1 — unlike `docs/19` (Milestone 12), no slot in `docs/05`'s Documentation Completion Checklist or its 21 mandated capability items names "paper trading". This document exists because ADR-0014 introduces a new module, not because a reserved document number was filled. |

Conventions: P-xx (docs/02), B-xx (docs/01 §7), `docs/11` (DOC-11, the backtest execution model this document extends rather than restates), `docs/08`/`docs/09` (account model and risk rules this document reuses), ADR-0003/ADR-0010 (numeric determinism), ADR-0014 (this module's own architecture decision).

---

## 1. Purpose and Honesty Statement

This document defines the deterministic rules for `aurum_core.paper` (ADR-0014): a simulated brokerage that accepts, fills, cancels, and expires orders against live-representative market data inside a portfolio that actually tracks cash, equity, margin, and P&L across a session — the first persisted position-lifecycle ledger anywhere in this platform.

**Three things this is not**, stated plainly before anything else:

1. **Not a real broker.** No order this module accepts ever leaves the Aurum process. `paper.broker.PaperBroker` is a `pipeline.TradeSink` implementation exactly like `research.execution.ExecutionSimulator` (backtest) and `shadow.runner.ShadowTradeSink` (observation-only) — a fourth execution model (P-03), never a network client, never a credential holder.
2. **Not real money.** Every currency figure in `paper`'s ledger originates from a session-declared starting balance (a caller-supplied number, exactly like `docs/08` §3.1's synthetic `AccountState` — never fetched, never real).
3. **Not `docs/15` §7's "Shadow" validation stage, and not a `docs/15` §8.1 promotion state.** `docs/15` §8.1's state machine is `registered → validated → shadow → challenger → champion`; it has no `paper` state, and this document does not add one — that would be a `docs/15` amendment this milestone was not asked to make. A paper trading session is evidence a future promotion review may cite, exactly as a shadow session or a backtest experiment already can; it is not itself a promotion gate.

**Relationship to `docs/19` (Observability) and `shadow` (ADR-0013, `docs/19` §1)**: `docs/19` §1 already distinguishes this milestone's predecessor ("shadow" = observation-only) from `docs/15` §7's Shadow stage. This document adds a third, more capable tier: **paper trading actually fills simulated orders and evolves a ledger; shadow never does either.** Both remain distinct from `docs/15` §7's Shadow stage (live-ready risk evaluator, real account) and from live trading (real broker, real money) — see the table below.

| Tier | Places a simulated order? | Evolves a ledger? | Real broker? | Real money? |
|---|---|---|---|---|
| Backtest (`research.execution`) | Yes (in-memory, per-run) | No (R-multiples only, no currency/account tracking) | No | No |
| Shadow (`shadow`, ADR-0013) | **No** | No | No | No |
| **Paper (`paper`, ADR-0014, this document)** | **Yes (persisted)** | **Yes (persisted, append-only)** | No | No |
| `docs/15` §7 Shadow validation stage | N/A (a promotion-review requirement, not a code path) | N/A | Implied by "does it survive the present" but not built by any milestone to date | Implied but not built |
| Live (unbuilt) | Yes | Yes | Yes | Yes |

## 2. Simulated Broker (`paper.broker.PaperBroker`)

### 2.1 Responsibilities

`PaperBroker.handle_approved_candidate` (the `TradeSink` entry point) is called once per risk-approved candidate. The broker then:

1. Evaluates order **acceptance** (§2.2) — deterministic, against already-observed facts only.
2. If accepted, tracks the order through DOC-11's existing entry-fill state machine (§3), reusing `research.execution`'s public pure functions directly (ADR-0014: "one source of truth for a shared mechanism").
3. On fill, opens a position (§5) and records a margin-reserved ledger entry (§4.3).
4. On stop/target/data-exhaustion, closes the position (§5) and records realised P&L/commission/margin-released ledger entries (§4.4).
5. On expiry (entry never triggered before `entry_valid_until`) or explicit cancellation, records the terminal order event and releases nothing (no margin was ever reserved for an unfilled order).

### 2.2 Order Acceptance — Two New Rejection Reasons Beyond DOC-11 §7

DOC-11 §7 names exactly two rejection conditions, both of which occur *before* an order would ever reach this module (a risk veto, or a structurally invalid `SetupCandidate` — `strategies.framework.SetupCandidate.__post_init__` already refuses degenerate geometry). Neither is this module's concern.

A **simulated broker**, unlike a backtest replaying already-verified history, can genuinely encounter two more conditions DOC-11 never had to model, because DOC-11's candle stream is always complete, verified, and in the past:

| Rejection reason | Deterministic check | Reused from |
|---|---|---|
| `MARKET_CLOSED` | `intelligence.sessions.is_weekend_closure(evaluation_time)` is `True` at the candidate's `evaluation_time` | `intelligence.sessions` (docs/07 §2/§3, unchanged) — reused directly, not reimplemented |
| `STALE_PRICE` | The most recent `CandleClosed` event's `close_time` known to the broker is older than a caller-supplied `max_staleness` threshold, measured against the candidate's own `evaluation_time` | Same comparison shape as `marketdata.providers.health.evaluate_heartbeat`'s staleness check (Milestone 7) — not imported (that function classifies *provider* health, a different subject), but the identical "two already-observed timestamps, deterministic threshold" pattern |

Both checks run **before** the order transitions to `PENDING_ENTRY` — a rejected order never enters DOC-11's fill state machine at all, mirroring §7's own "never placed, no trade attempted" framing for its two conditions.

**`STALE_PRICE`'s threshold is caller-supplied, never a code default** — mirrors `docs/08`'s and DOC-11 §5's own "no component has a built-in default" discipline for anything a real venue's actual behaviour would need to justify a specific number.

### 2.3 Order State Machine

```
SUBMITTED --(§2.2 accept)--> ACCEPTED --(DOC-11 §3 trigger)--> FILLED --(§3 exit)--> [position closed, §5]
          \-(§2.2 reject)--> REJECTED                        \-(DOC-11 §3 expiry)--> EXPIRED
                                                                \-(explicit cancel)--> CANCELLED
```

Every transition is an append-only `paper_events` row (`kind="order_*"`, §6.2) — "track status" (Part A) means *derive* status from the latest such event, never a mutable column, identical to every other insert-only role in this platform (`aurum_paper` has SELECT/INSERT only).

**Cancellation** (`cancel_order`) is not autonomously triggered by market conditions (DOC-11 has no such rule, and inventing one would be exactly the "invented plumbing" ADR-0013 already declined once for `risk.PortfolioState`). It has exactly one deterministic trigger in this milestone: `paper.broker.run_paper_cycle`'s own exception handler (§2.4) cancels every still-`ACCEPTED` order for a session before halting it — mirroring `shadow.runner.run_shadow_cycle`'s halt-on-exception pattern exactly. It is also exposed as a directly callable, independently tested function for future use.

### 2.4 Exception Handling

`run_paper_cycle` wraps `coordinator.handle_candle_closed` exactly as `shadow.runner.run_shadow_cycle` does: any genuine pipeline exception (never a normal reject/expire/veto outcome) is caught, every `ACCEPTED` order for the session is cancelled, the session is halted (§6), and the original exception is re-raised.

## 3. Execution / Fill Rules — Reused from DOC-11, Not Restated

Once an order is `ACCEPTED`, entry-fill and exit (stop/target) resolution follow **DOC-11 §3/§4 exactly**, via the same public functions `research.execution.ExecutionSimulator` itself uses (`try_fill_entry`, `resolve_open_position`, `apply_entry_cost`, `apply_exit_cost`, `price_decimal`) — market/stop/limit entry rules, the stop-priority-on-ambiguity rule, gap handling (§3/§4's "candle opened through the level"), and the `entry_valid_until` expiry rule are **identical mechanism**, not a re-derived approximation. This document does not restate DOC-11's tables — see `docs/11` §3/§4 directly.

**Partial fills remain not modelled**, for the exact reason DOC-11 §6 already gives: OHLC bar data carries no volume/order-book depth from which a realistic partial-fill curve could be derived, and inventing one would fabricate liquidity data P-11 forbids presenting as real. This is unchanged by paper trading placing real (simulated) orders rather than backtesting them — the underlying data source is the same candle stream, with the same absence of depth information.

**Missing-data mid-trade**: identical to DOC-11 §8 — a position still open when the available `verified` candle stream ends resolves as `UNRESOLVED_DATA_ENDED`, never coerced into a synthetic outcome. In a live-representative paper run this state is expected to be transient (more candles will eventually arrive) rather than terminal the way it is in a bounded backtest; `paper.broker` treats it as terminal-for-now (the position closes and is recorded), and a resumed session with a new position is not the same continuation — no cross-session position carry-over exists. Unlike a `CLOSED_STOP`/`CLOSED_TARGET` exit, an `UNRESOLVED_DATA_ENDED` exit price is the broker's own **last observed close price** (a real, already-seen price, never a fabricated zero-move exit at the entry price) — its `gross_realized_pnl`/`net_realized_pnl` are real mark-to-market figures so the ledger stays balanced, but `r_multiple` is `None`, exactly mirroring `research.execution.TradeResult`'s own rule that R-multiple is only ever computed for the two numeric outcomes (§4.4).

## 4. Portfolio Ledger (`paper.ledger`)

### 4.1 Design: Append-Only Events, Derived Current State

Mirrors `shadow_events`' own "one generic, append-only, `kind`-discriminated table" shape exactly (ADR-0013's precedent, extended). Every ledger fact — cash movement, margin change, realised P&L, commission, fee, swap, drawdown snapshot, daily P&L snapshot — is one `paper_events` row. **Nothing is ever a mutable running total.** Current balance/equity/margin/drawdown are always a reduction over a session's own event log, computed on demand (identical discipline to `shadow.session.get_session_status`'s "latest event wins" pattern, generalised to a running sum instead of a latest-value lookup).

### 4.2 Ledger Entry Kinds

| Kind | Recorded when | Payload essentials |
|---|---|---|
| `cash_movement` | Any change to available cash (currently: only at session start, the initial deposit) | `amount` (signed), `reason` |
| `margin_reserved` | A position opens (fill) | `position_id`, `amount` (positive) |
| `margin_released` | A position closes | `position_id`, `amount` (positive, equal to the matching `margin_reserved`) |
| `realized_pnl` | A position closes with a numeric outcome (`CLOSED_STOP`/`CLOSED_TARGET`) | `position_id`, `amount` (signed, currency, gross — before commission) |
| `commission` | A position closes with a numeric outcome | `position_id`, `amount` (positive, currency, deducted) |
| `fee` | Reserved for a non-commission, non-swap charge (§4.6: structure only, never autonomously charged this milestone) | `position_id \| None`, `amount`, `reason` |
| `swap` | Reserved for overnight rollover (§4.6: structure only, never autonomously charged this milestone) | `position_id`, `amount`, `nights` |
| `equity_snapshot` | Once per `CandleClosed` cycle the session processes | `balance`, `equity`, `used_margin`, `floating_pnl`, `at` |
| `drawdown_snapshot` | Same cadence as `equity_snapshot` | `equity`, `peak_equity`, `drawdown` (peak − equity, ≥ 0) |
| `daily_pnl_snapshot` | Once per distinct calendar day observed in the session (UTC) | `day`, `realized_pnl_that_day` |

**"Trade history"** (Part B) is not a distinct ledger kind — it is `paper.positions.list_closed_positions` (§5), referenced from the ledger module as `paper.ledger.list_trade_history` (a thin re-export) so Part B's own vocabulary has a home without a second copy of position data.

### 4.3 Margin — Computed at Actual Fill Price, Not the Requested Price

`RiskApproval.margin_requirement` (docs/09 §5, Milestone 10) was computed against the candidate's *requested* `entry_price` at approval time. A real fill may differ (DOC-11 §3's gap rule: `max(entry_price, candle.open)` for a stop entry). `paper.ledger` recomputes margin at the **actual fill price**, reusing `risk.sizing.margin_requirement` directly (not a re-derived formula):

```
margin = risk.sizing.margin_requirement(
    normalized_size=risk_approval.approved_size,
    instrument=instrument_metadata,
    entry_price=actual_fill_price,
)
```

This is the one place `paper` recomputes a figure `risk` already produced, and it does so using `risk`'s own pure function, never a duplicate. `instrument_metadata` (`risk.account.InstrumentMetadata`) is a required, explicit input to `PaperBroker`'s constructor — no default, mirroring `docs/08`'s own "no autonomous fetch" discipline.

### 4.4 Realised P&L — New Arithmetic, Because Backtest Never Needed It

`research.execution.TradeResult` has no currency P&L field — backtest reports R-multiples only, because it never tracks a real account or position size in lots (docs/08 §5: no such ledger existed before this milestone). `paper` genuinely needs currency P&L (`balance`/`equity` are currency figures), so this is new, small, and directly built on `risk.sizing`'s already-established `notional_units = size × contract_size` convention:

```
notional_units = risk_approval.approved_size.to_decimal() × instrument_metadata.contract_size.to_decimal()
raw_pnl_per_unit = (exit_price − entry_fill_price)   if long
                 = (entry_fill_price − exit_price)   if short
gross_realized_pnl = raw_pnl_per_unit × notional_units          # -> realized_pnl ledger entry
commission_per_unit = cost_model.commission_in_price_units(risk_per_unit=planned_stop_distance)
commission_amount = commission_per_unit × notional_units        # -> commission ledger entry
net_realized_pnl = gross_realized_pnl − commission_amount        # what actually moves `balance`
```

`commission_in_price_units` and `planned_stop_distance` (`abs(candidate.entry_price − candidate.stop_price)`, the *requested* levels — matching DOC-11's own `_finish()` exactly) are the same values `research.execution.ExecutionSimulator._finish` already uses to compute R-multiple — `paper` positions therefore carry an `r_multiple` computed by the identical formula, directly comparable to a backtest `TradeResult.r_multiple` for the same strategy.

### 4.5 Derived (Never Stored) Current-State Reductions

| Figure | Formula (reduction over a session's own events) |
|---|---|
| `balance` | `starting_balance + Σ(net realised P&L, all closed positions)` — mirrors `risk.account.AccountState.account_balance`'s exact semantics ("excluding any currently-open unrealised P&L") |
| `used_margin` | `Σ(margin_reserved) − Σ(margin_released)` over currently-open positions |
| `floating_pnl` | `Σ` of each open position's mark-to-market P&L at the latest known close price (same `raw_pnl_per_unit × notional_units` formula as §4.4, using the position's still-open state and the most recent candle's close instead of an exit price) |
| `equity` | `balance + floating_pnl` — mirrors `AccountState.account_equity` exactly |
| `free_margin` | `equity − used_margin` — mirrors `AccountState.free_margin`'s property exactly |
| `drawdown` | `max(0, running_peak_equity − current_equity)`, `running_peak_equity` the maximum `equity_snapshot` value seen so far this session — same peak-to-trough shape as `research.metrics.max_drawdown`, applied to currency equity instead of cumulative R |

**A `risk.account.AccountState`/`PortfolioState` can be constructed directly from this reduction** at any point in a session — the capability ADR-0014's "Consequences" section names as this milestone's structural unlock. `paper` does so to feed the *next* candidate's risk evaluation a realistic, evolving account snapshot instead of a static docs/08 §3.1 fixture; `risk` itself is unchanged and unaware this is happening (it still just receives an `AccountState`/`PortfolioState` argument, exactly as its Protocol already requires).

### 4.6 Swap and Fees — Structure Only

`swap` and `fee` ledger kinds, and their recording functions (`record_swap_charge`, `record_fee`), exist and are independently tested. Neither is ever invoked by `PaperBroker`'s own normal order/position flow with a non-zero, autonomously-computed amount — there is no real overnight-rollover rate or non-commission fee schedule for any broker Aurum has evaluated (same absence DOC-11 §5/`docs/08` §7 already document for spread/slippage/commission magnitudes). A caller may explicitly record one (e.g. a future test simulating a known rollover charge); `paper` itself never fabricates the number.

## 5. Position Engine (`paper.positions`)

One append-only event pair per position, `kind="position_opened"` / `kind="position_closed"` (§6.2's generic `paper_events` table — no separate table, same discipline as §4.1).

**`position_opened`** (recorded at fill): `position_id`, `session_id`, `correlation_id`, `order_id`, `candidate_params_hash`, `strategy_id`, `strategy_version`, `regime_record_ref`, `provider`, `market_session` (`intelligence.sessions.classify_session` at fill time — `"london"`/`"new_york"`/`"asia"`/`"london_ny_overlap"`/`"none"`), `instrument`, `direction`, `entry_price` (actual fill), `stop_price`, `target_price`, `size` (`risk_approval.approved_size`), `margin_reserved`, `opened_at`.

**`position_closed`** (recorded at stop/target/data-exhaustion): `position_id`, `outcome` (`CLOSED_STOP | CLOSED_TARGET | UNRESOLVED_DATA_ENDED`), `exit_price`, `closed_at`, `holding_time_seconds` (`closed_at − opened_at`), `gross_realized_pnl`, `commission`, `net_realized_pnl`, `r_multiple` (§4.4).

**"Average price"** (Part C): with partial fills not modelled (§3), a position has exactly one fill — its average price *is* its entry price. The field is still named `average_price` in the public position dataclass (not `entry_price`) so a future partial-fill extension (should real depth data ever justify one, §3) would not need a field rename, only a computation change — the same "shape supports it, arithmetic doesn't yet" discipline `docs/08` §4's own docstring already uses for multi-currency instruments.

`list_open_positions`/`list_closed_positions`/`get_position` reduce over `paper_events`: an open position is one with a `position_opened` event and no matching `position_closed` event for the same `position_id`.

## 6. Paper Trade Session (`paper.session`)

Structurally identical to `shadow.session.ShadowSession` (ADR-0013 Part B) — immutable, insert-once metadata; lifecycle status (`running`/`halted`/`completed`) derived from the latest `session_status_changed` event, never a mutable column.

### 6.1 Session Metadata (additional fields beyond `ShadowSession`'s own)

`starting_balance`, `account_currency`, `instrument_metadata_ref` (content-addressed, `risk.identity`-style — the exact `InstrumentMetadata` this session's broker uses), `cost_assumptions_ref` (same, for the `CostModel`/`CostAssumptions` this session's broker uses), `max_staleness_seconds` (§2.2's `STALE_PRICE` threshold) — every other field (`provider`, `instrument`, `strategy_versions`, `feature_engine_version`, `feature_vector_schema_version`, `risk_profile_version`, `system_version`, `application_commit_hash`, `fingerprint`, `predecessor_session_id`, `created_at`) matches `ShadowSession` exactly, including the fingerprint's role (a session-scoped SHA-256 over every declared version, order-independent over `strategy_versions`).

### 6.2 Event Table

One generic `paper_events` table (`id`, `session_id`, `correlation_id` nullable, `kind`, `payload` JSONB, `recorded_at`) — identical shape to `shadow_events`. Every kind named in §2.3 (order lifecycle), §4.2 (ledger), §5 (position lifecycle), plus `session_status_changed` (§6), lives in this one table, distinguished only by `kind`.

## 7. Performance Metrics (`paper.metrics`)

Independently computed from `paper`'s own closed positions and `equity_snapshot`/`drawdown_snapshot` events — not a re-import of `research.metrics` (that module operates on R-multiple-only `TradeResult`s with no currency/equity concept; forcing paper's richer, currency-denominated data through it would fight the abstraction rather than fit it — the same "different data shape, independent but parallel implementation" choice `shadow.metrics` already made relative to `research.metrics` in Milestone 12). Formula *conventions* (win rate, profit factor, expectancy, consecutive streaks) mirror `research.metrics` exactly for cross-module vocabulary consistency, applied to currency P&L / `r_multiple` instead of R-multiples alone where currency is the more natural unit.

| Metric | Definition | `None` when |
|---|---|---|
| `equity_curve` | Ordered sequence of `(at, equity)` from every `equity_snapshot` event | Empty session (empty tuple, never `None`) |
| `balance_curve` | Same, but `balance` at each closed position | Empty session |
| `max_drawdown` | `max(peak_equity − equity)` over `equity_curve`, §4.5 | Empty session (`0`) |
| `win_rate` | `wins / closed_trade_count`, `closed_trade_count` = `CLOSED_STOP`/`CLOSED_TARGET` only | No closed trades |
| `profit_factor` | `gross_profit / abs(gross_loss)` (currency) | `gross_loss == 0` |
| `expectancy` | Mean `r_multiple` over closed trades (identical definition to `research.metrics.ResearchMetrics.expectancy`) | No closed trades |
| `average_r` | Mean `r_multiple` | No closed trades |
| `largest_win` / `largest_loss` | `max`/`min` of `net_realized_pnl` over closed trades | No closed trades |
| `max_consecutive_wins` / `max_consecutive_losses` | Identical streak formula to `research.metrics._max_consecutive_streaks` | `0` (never `None` — a count, not a ratio) |
| `average_trade_duration` | Mean `holding_time_seconds` over closed trades | No closed trades |
| `strategy_breakdown` / `regime_breakdown` | Same metrics, grouped by `strategy_id` / resolved regime label — mirrors `research.metrics.compute_strategy_breakdown`/`.compute_regime_breakdown`'s exact grouping discipline (regime label resolved via an injected `intelligence.get_regime_record_by_ref`-backed mapping, kept out of the pure metrics function itself) | Empty group dict |

## 8. Reports (`paper.reports`)

Every report is generated on demand from already-persisted `paper_events` rows — never hand-assembled, never a second bookkeeping path (mirrors `research.reports`/`shadow`'s own reporting discipline exactly).

| Report | Scope | Built from |
|---|---|---|
| Daily report | One calendar day (UTC) | `daily_pnl_snapshot` events + that day's closed positions |
| Weekly report | One `docs/07`-boundaried week (`intelligence.sessions.week_open_utc`, reused directly) | Seven days' daily reports, aggregated |
| Monthly report | One calendar month (UTC) | That month's daily reports, aggregated |
| Strategy report | One `strategy_id` | `paper.metrics.strategy_breakdown` for that key |
| Portfolio report | Whole session | Current `balance`/`equity`/`used_margin`/`drawdown` (§4.5) + open position count |
| Paper trading summary | Whole session | `paper.metrics`' full metric set (§7) + session metadata (§6.1) |

## 9. Resolution Status

**Resolves nothing new.** B-04 (broker contract specifications) and B-05 (account/sizing model) are unchanged — every `InstrumentMetadata`/starting-balance figure a paper session uses remains the same `docs/08` §3.1/§4.1 synthetic, labelled research-default data `risk` has used since Milestone 10; `paper` is a new *consumer* of that data, not a new source of it. B-03 (spread/bid-ask availability) is unchanged — `CostModel`/`CostAssumptions` still carry no built-in default. B-12 (alert delivery) is unchanged — nothing here adds a notification channel. B-14 (broker integration) is unchanged — `paper` has no import path to a broker adapter (ADR-0014).

**What genuinely is new**: the platform's first persisted, session-evolving position/ledger state, and the demonstrated capability (§4.5) of constructing a realistic `AccountState`/`PortfolioState` from it — a structural building block a future live-integration decision (B-14, `docs/23`) could reuse, though this milestone does not wire it toward one.

## 10. Acceptance Criteria for This Document

- [x] AC-29-1: Every simulated-broker capability the Milestone 13 brief names (accept/reject/fill/cancel/expire, status/timestamps/fills/commissions/spread/slippage tracking) has a defined, deterministic rule above (§2, §3).
- [x] AC-29-2: No entry/exit fill rule is re-derived from DOC-11 — every mechanism is reused by direct function call (§3).
- [x] AC-29-3: Every ledger figure (§4) is either an append-only event or a pure reduction over append-only events — no mutable running total anywhere.
- [x] AC-29-4: Margin and realised P&L formulas are stated exactly, in terms of already-existing `risk.sizing`/`research.execution` primitives, not invented independently (§4.3, §4.4).
- [x] AC-29-5: This document's relationship to `docs/15` §7/§8, `docs/05`, and NG-01 is stated honestly — no promotion state invented, no roadmap slot claimed that wasn't reserved (§1, and ADR-0014's own Context).
- [x] AC-29-6: Swap/fee "structure only" is defined precisely enough to test that no autonomous non-zero charge is ever fabricated (§4.6).

---
*End of DOC-29.*
