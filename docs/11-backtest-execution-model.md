# /docs/11-backtest-execution-model.md

# Project Aurum — Deterministic Backtest Execution Model

| Field | Value |
|---|---|
| Document ID | DOC-11 |
| Status | APPROVED-DRAFT — **B-09 partially resolved** (see §11: policy and mechanism decided; concrete spread/slippage magnitudes remain unset, deferred to real bid/ask data, B-03) |
| Version | 0.2.0 — `doc-11-v2` (§4.5 fill-candle rule, 2026-10-26, P836); `doc-11-v1` retained for replay only |
| Resolves | B-09 (partially — mechanism and ambiguity policy; not numeric cost magnitudes) |
| Informs | B-03 (spread data — this document defines how spread is *consumed*, not where it comes from) |
| Written | 2026-07-11, during Milestone 4, as this milestone's task explicitly required ("create DOC-11 first if it is still missing") |

Conventions: P-xx (docs/02), B-xx (docs/01 §7), docs/14 §9 (Trend Pullback's entry/stop/target logic — cited for illustration only; this document defines no strategy content and adopts none of docs/14's parameter values), docs/15 §5.6 ("cost realism" — this document is that fill model), ADR-0010 (`DecimalValue`, computed prices).

---

## 0. Purpose and Non-Goals

DOC-14 §9 and every future strategy spec define entry/stop/target **logic** (price levels, as a function of features) but explicitly defer **fill semantics** to this document ("Fill semantics per DOC-11/B-09"). This document is that deferred definition: given a `SetupCandidate` (a strategy's proposed order) and the subsequent, previously-unrevealed candle stream, exactly how does a trade get filled, exited, and costed — deterministically, identically in every replay.

**Non-goals**: this document does not define any strategy's entry/stop/target *logic* (that remains each strategy spec's own content); it does not set concrete spread/slippage/commission *magnitudes* (no real bid/ask series exists yet, B-03) — it fixes the **mechanism** those magnitudes plug into; it does not compute any metric or verdict (docs/15 §6, §7 own that); it makes no claim that any of these conventions describe a specific broker's actual execution behaviour — they are this project's own, deliberately conservative, engineering choice for what a backtest may assume, adopted specifically so that a discovered "edge" cannot be an artifact of an optimistic fill assumption.

## 1. Design Principle: Conservative by Construction

Every ambiguous case below is resolved in the direction that is **worse for the simulated trader**, never better. This is a explicit, load-bearing convention (not a default that happens to be conservative): P-14 (honest reporting) and docs/15 §1 ("most backtests flatter") both hold that an execution model with any optimistic bias will pass edges upstream to validation that would fail with real friction. Where this document had to choose between two defensible conventions, it always took the one that costs the simulated trader more.

## 2. Inputs

The execution simulator (`research.execution`) consumes, per trade attempt:

- One `SetupCandidate` (`strategies.framework`): `direction` (long/short), `entry_type` (market/limit/stop), `entry_price`, `stop_price`, `target_price`, `trigger_candle_id`, `entry_valid_until` (an evaluation-time bound — DOC-14 §9's `trigger_expiry` concept, generalised: entry orders are not valid forever).
- The candle stream **strictly after** the trigger candle, in ascending `close_time` order, revealed one at a time — never the trigger candle itself (§9), never a candle not yet reached (P-02).
- A `CostModel` (§5): spread, slippage, commission — all `DecimalValue`, all explicit, none defaulted.

## 3. Order Types and Entry Simulation

| `entry_type` | Trigger condition (long; short mirrors: swap high↔low, ≥↔≤) | Fill price |
|---|---|---|
| `market` | Triggers on the first candle *after* the trigger candle (there is no such thing as an immediate fill on the trigger candle itself — the candle that produced the signal is already closed by the time an order could be placed, P-02) | The triggering candle's `open` — never its `close` or any intra-candle level, since a market order placed "at the decision instant" can only reach the venue in time for the *next* candle's open, and using anything else about that next candle before it has fully closed would be look-ahead |
| `stop` (breakout/momentum entry) | First subsequent candle whose `high >= entry_price` | `max(entry_price, candle.open)` — if the candle opened already through the stop level (a gap), the fill is the worse open price, never the nominal stop level. This directly implements §1: never assume the order queued ahead of the gap. |
| `limit` (retracement/pullback entry) | First subsequent candle whose `low < entry_price` (**strict**, not `<=`) | Exactly `entry_price` | 

**Why `<` and not `<=` for limit entries**: a limit order resting at a price level competes with every other resting order at that exact price (queue priority) — a single touch that immediately reverses is the single most common case where a real limit order does *not* fill. Assuming any touch fills is the textbook optimistic-backtest error this document exists to avoid (§1). Requiring the candle's low to trade **through** the level (strictly below it, for a long) is the conservative proxy this project adopts in the absence of order-book data. This is a policy choice, not a claim about `londonstrategicedge.com` or any specific venue's actual queue behaviour.

**Entry expiry**: if `entry_valid_until` is reached before any candle satisfies the trigger condition, the order transitions to `EXPIRED_UNFILLED` (§8) — never left open indefinitely, never silently filled at a stale price.

## 4. Exit Simulation: Stop and Target

Once filled, every position carries exactly one stop and one target (DOC-14 §9's shape; this document does not invent trailing stops, partial targets, or time-based exits — no current or pending spec defines any, and inventing one here would be exactly the "strategy content" this document is not authorised to write).

For each subsequent candle, in order:

1. **Both stop and target within the same candle's `[low, high]` range** (the case OHLC data cannot disambiguate — we do not know whether price hit the stop or the target *first* within that candle): **the stop is assumed hit first**, unconditionally, regardless of direction or how "close" the target looks. This is the single most consequential conservative-by-construction rule in this document (§1) — it is not configurable per strategy or per run, because making it configurable would create exactly the "researcher discretion over an ambiguous case" that turns into optimistic curve-fitting.
2. **Only the stop is within range**: exit at the stop price, unless the candle **gapped through** the stop (opened beyond it) — then exit at `candle.open` (worse than the nominal stop, §1), mirroring the entry gap rule (§3).
3. **Only the target is within range**: exit at the target price exactly, **even if the candle traded further in the trade's favour** (e.g. gapped through the target). A target is modelled as a resting limit order to close; per §3's limit-order reasoning, a limit order does not receive positive slippage — it fills at its own price or not at all. This project never grants a better-than-planned exit.
4. **Neither is within range**: position remains open; continue to the next candle.

### 4.5 The fill candle (added in `doc-11-v2`)

`doc-11-v1` started the loop above at the candle *after* the fill, so the fill candle itself was never checked. A stop-entry whose own candle also traded through the stop therefore survived that candle and could go on to reach its target: an optimistic gap in a model whose §1 requires every ambiguity to go against the trader (docs/84 §9 F3). `doc-11-v2` checks the fill candle, and resolves it as follows:

| Entry type | Stop on the fill candle | Target on the fill candle |
|---|---|---|
| `market` | The fill is the candle's open, so the whole candle is post-fill: steps 1–4 apply unchanged, including step 2's gap rule. | As steps 1–4. |
| `stop` | If the range reaches the stop, it is assumed hit **after** the fill (stop-priority), exiting at the stop level. The open preceded the fill, so step 2's gap rule cannot apply. | Credited if the range reaches it: the target lies beyond the entry level, so any path reaching it crossed — filled — the entry first. Step 1 still applies when both are in range. |
| `limit` | As for `stop`. | **Never credited.** Price may have printed the target before coming back to fill the limit; OHLC cannot rule it out, so the conservative answer is no. |

Excursions on the fill candle use the whole range for MAE (a pre-fill extreme can only overstate adverse excursion) and only provably post-fill levels for MFE (the whole range for `market`, the favourable extreme for `stop`, the close for `limit`).

`research.ExecutionSimulator` and `paper.PaperBroker` share this rule through `research.execution.resolve_fill_candle`, so backtest and paper stay in parity. Every experiment records `execution_model_version`; rows written under `doc-11-v1` are left exactly as recorded (append-only), `ExecutionSimulator(execution_model_version="doc-11-v1")` replays them bit-for-bit, and `research.require_single_execution_model` refuses to pool a family whose trials span both versions.

## 5. Cost Model

Three cost components, each an explicit, required `DecimalValue` on the `CostModel` passed into every backtest run — **none has a built-in default**, because any concrete number here would be an unverified market claim about spread/slippage magnitude, and B-03 (bid/ask availability) is still open:

- **Spread**: charged once per round-trip trade, applied as a worse entry fill (added against the trader's direction) — never charged as a "convenience" flat fee subtracted from P&L, so it interacts correctly with R-multiple-based metrics (§6 of docs/15).
- **Slippage**: an additional, separately-configurable worse-fill adjustment applied at both entry and exit, representing execution latency/market-impact beyond the spread itself.
- **Commission**: a flat or proportional per-trade fee (implementation supports both `DecimalValue` flat-per-trade and a proportional rate; a run must pick exactly one mode, never silently combine them), deducted from realised R.

**Frictionless runs**: a `CostModel` may be explicitly constructed with all three components at zero — this is permitted (docs/15 §5.6: "Frictionless results may be shown only as diagnostics") but every such run is tagged `frictionless_diagnostic_only=True` on its experiment record (§ research.experiments), and the validation pipeline (§7 of docs/15; `research.validation`) refuses to advance a frictionless run past the `feasibility` stage toward any verdict. This is the enforcement mechanism for docs/15 §5.6, not a new rule invented here.

## 6. Partial Fills

**Not modelled.** OHLC bar data carries no volume/order-book depth from which a realistic partial-fill or liquidity-exhaustion curve could be derived; inventing one would fabricate exactly the kind of liquidity data this project's data-lineage rules (P-11) forbid presenting as real. Every order is simulated as filling completely (at the price rules of §3/§4) or not at all (§3's expiry, §8's data-exhaustion case). This is a documented, deliberate simplification, not a silent gap — a future document may add depth-aware partial fills if a data source justifies it.

## 7. Rejected Orders

An order is rejected — never placed, no trade attempted — when:
- The Risk Engine vetoes the candidate before the order would be placed (`risk` module, out of this document's scope — this document only governs what happens *after* an approval).
- The `SetupCandidate` itself fails structural validation (degenerate geometry — entry/stop/target on the wrong side of each other for the stated direction; `strategies.framework.SetupCandidate.__post_init__`) — this never reaches the executor at all.

## 8. Missing-Data and Gap Behaviour

- **Gaps** (a candle's `open` distant from the prior candle's `close`, without an intervening print at intermediate levels) are handled entirely by §3's and §4's "candle opened through the level" rules — there is no separate gap-detection step; a gap is just the ordinary case where `open` already satisfies (or exceeds) a trigger/stop condition before the candle's `high`/`low` are even considered.
- **Data exhaustion mid-trade**: if the available (verified) candle stream ends while a position is still open (stop/target neither hit), the trade resolves as `UNRESOLVED_DATA_ENDED` (§9) — never coerced into a synthetic win, loss, or breakeven. `research.metrics` excludes `UNRESOLVED_DATA_ENDED` trades from win-rate/expectancy computation and reports their count separately (P-14: an unresolved trade silently folded into "loss" or dropped entirely would misstate both the edge and the data coverage).
- **Unverified data mid-trade**: the executor only ever consumes candles through `marketdata.MarketView` (bounded, `verified`-only, exactly as live decision-making would — P-02/P-03); if verified data is simply absent for a stretch (rather than the stream having ended), the effect is identical to data exhaustion from the executor's point of view — it has no candle to resolve against and reports `UNRESOLVED_DATA_ENDED`.

## 9. Position State Machine

```
PENDING_ENTRY --(§3 trigger)--> OPEN --(§4.2 stop)--> CLOSED_STOP
             \--(§3 expiry)--> EXPIRED_UNFILLED    \--(§4.3 target)--> CLOSED_TARGET
                                                     \--(§8 data ends)--> UNRESOLVED_DATA_ENDED
```

Every terminal state is a `TradeResult` (`research.execution`), persisted append-only (task scope item 12) — including `EXPIRED_UNFILLED` and `UNRESOLVED_DATA_ENDED`, which are first-class outcomes, not discarded non-trades (mirrors P-12: an execution outcome that isn't a completed win/loss trade is still a real, recorded fact).

## 10. No-Look-Ahead Guarantee

The executor is structurally incapable of look-ahead: it is constructed with (a) the `SetupCandidate` and (b) a `marketdata.MarketView` whose `evaluation_time` is fixed at construction to the last candle actually revealed so far, advanced one candle at a time by the caller (the backtest engine, `research.backtest`) — the same time-bounding mechanism every other Aurum read path uses (docs/03 §6), not a parallel one invented for this document. The executor never receives, and has no code path to request, a candle whose `close_time` is later than the `MarketView` it was last given. T-LOOKAHEAD (task scope item 13) proves this the same way `test_market_view.py` does: delete future rows, re-run, assert identical output.

## 11. Status of B-09

**Resolved by this document**: fill-price rules for market/stop/limit entries, the stop-priority ambiguity rule, gap handling, cost-model *mechanism* (three components, frictionless tagging), partial-fill non-modelling, rejected-order conditions, missing-data handling, and the position state machine.

**Not resolved (remains open, tracked as the residual of B-09/B-03)**: the actual numeric spread/slippage values for XAU/USD (no confirmed bid/ask series exists — B-03), and "parity tolerance" (docs/05 §8 item 6's own phrase) — the acceptable numeric divergence between a live/shadow run and its backtest replay of the same window, which cannot be fixed until real spread data and at least one live/shadow run both exist. Both remain explicitly deferred, not fabricated.

**Confirmed empirically after Milestone 65 (2026-08-07).** The statement above was written before any real data existed and has now been checked against the ingested corpus rather than left as an assumption: Milestone 65's real `XAU/USD` payload carries exactly `open`/`high`/`low`/`close`/`volume`/`symbol`/`ts` — **no bid/ask field** — `marketdata.dataset_vendor_lse` sets `bid=None, ask=None`, and **no bid/ask column exists at any persistence layer** (`raw_bars`, `normalised_bars`, `candles`, all verified by schema introspection). Ingesting real market data therefore did **not** advance B-03, and anyone reading "M65 delivered real data" as "spread magnitudes are now derivable" is mistaken — ROADMAP.md asserted exactly that until it was corrected on the same date. Scope note for whoever closes B-03: the L1 *contract* already models this (`dataset_contract.ImportedBar` carries `bid`/`ask` as `PriceQuad | None`), so the work is **a vendor that publishes bid/ask, plus persistence columns** — not a contract redesign.

## 12. Acceptance Criteria for This Document

- [x] AC-11-1: Every ambiguity type task scope item 3 lists (market/limit entry, candle-level ambiguity, stop/target ordering, spread, slippage, commissions, partial fills, rejected orders, missing data, gap behaviour, position states, no-look-ahead) is addressed above.
- [x] AC-11-2: No rule resolves an ambiguity in the trader's favour (§1 self-audit: §3 gap-through entries are worse, §4.1 stop-priority is worse, §4.3 caps favourable gaps, §4.5 resolves the fill candle against the trader, §6 refuses to invent liquidity). *Corrected 2026-10-26:* this box was ticked under `doc-11-v1` while the fill candle was skipped, which did favour the trader; it is accurate only from `doc-11-v2`.
- [x] AC-11-3: No concrete spread/slippage/commission magnitude is asserted as a fact about any market (§5, §11).
- [ ] AC-11-4: Parity tolerance is fixed — **not done**, blocked on B-03 and the existence of at least one live/shadow run (§11).

---
*End of DOC-11.*
