# /docs/09-risk-rules.md

# Project Aurum — Risk Rules and Deterministic Sizing

| Field | Value |
|---|---|
| Document ID | DOC-09 |
| Status | APPROVED-DRAFT — **B-04/B-05 remain open** (see §9: a real, deterministic v1 risk engine is activated against docs/08's synthetic account/instrument model and this document's own research-default thresholds; nothing here is validated against a real account or broker); **execution venue constraint evaluation formalized, Milestone 67, see §11** — additive extension point only, no real venue's rules known |
| Version | 0.2.0 |
| Resolves | Neither B-04 nor B-05. Retires the specific blocking condition `risk.reference.AlwaysVetoRiskEvaluator`'s docstring names ("Do not implement production account sizing or live risk rules unless DOC-09 is approved") — this document *is* that approval, for a research-scoped evaluator only (§8). |
| Depends on | `docs/08` (account/instrument/portfolio/cost model), PD-12 (`docs/01` §4), `docs/11` §5 (cost model precedent) |
| Written | Milestone 10, per direct instruction ("If docs/09 is absent, create it as part of this milestone") |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), PD-xx (DOC-01 §4), RSK-xx (this document's own threshold register, §4 — `registry.parameters` display aliases per ADR-0012), ADR-0012 (parameter registry unification).

---

## 1. Purpose and Honesty Statement

`AlwaysVetoRiskEvaluator` (Milestone 4 onward) vetoes every candidate unconditionally because no approved sizing arithmetic or rule set existed — an honest fail-closed posture, not a stub (`risk/reference.py`'s own docstring). This document is that approval: a real, deterministic, fully-specified rule set and sizing formula, built entirely from (a) PD-12's own provisional defaults (`docs/01` §4 — an already-approved, if provisional, source) and (b) explicit, `registry`-versioned research-default parameters for everything PD-12 does not cover, each labelled `[RESEARCH DEFAULT — UNVALIDATED]` with a stated, checkable rationale — never a silent literal.

This activates `risk.DeterministicRiskEvaluator` (§8) as a **second** production evaluator alongside the unchanged `AlwaysVetoRiskEvaluator`. It does **not** make any strategy, account, or evaluation live-eligible — see §9 for exactly what remains blocked and why.

## 2. Where This Sits (unchanged from docs/03 §8)

Deterministic inputs only: candidate parameters, a versioned risk profile (this document, §3–§4), the caller-supplied account/portfolio/cost snapshot (`docs/08`), and (per §7) a market-open flag the caller already computes. Runs last, immediately before publication/execution. Emits an approval (hash-bound to the exact candidate parameters, docs/02 P-05) or a veto with machine-readable reason codes (§6). No override path exists for AI agents, the UI, or chat-level instructions (P-05) — nothing in this document or its implementation adds one.

## 3. Risk Profile

A `RiskProfile` (`risk.profile.RiskProfile`) bundles every numeric threshold below plus a `version` string (registry-versioned, docs/02 P-06 — a changed threshold is always a new profile version, never a mutation) and one operator-controlled flag:

- `emergency_halt_active: bool` (default `False`) — a change-controlled kill switch (docs/03 §8: "activation of a new profile is an audited operator action"). When `True`, every candidate is vetoed `EMERGENCY_HALT` regardless of every other check. This document does not implement automatic detection of *when* to set it — that is an operational decision by whoever deploys a new profile version, exactly as a human decides every other profile parameter.

`risk.profile.research_risk_profile(version: str)` constructs the reference v1 research profile from §4's values (registered once via `registry.ensure_parameter`/`register_parameter_version`, then read back — never a code literal duplicating what the registry already holds).

## 4. Threshold Register (all `[RESEARCH DEFAULT — UNVALIDATED]` unless marked PD-12-sourced)

Registered in `registry.parameters` under `parameter_id` `FP-0004`–`FP-0015` (continuing the existing FP-xx sequence — ADR-0012: "no new registry is created for strategy or regime parameters specifically"), `display_alias` `RSK-01`…`RSK-12`. Two count-valued parameters (`RSK-05`, `RSK-06`) are stored as `DecimalValue` at `scale=0` — ADR-0012 anticipates a dedicated integer column for count parameters but the registry schema does not yet implement one; a whole number at `scale=0` is exact and lossless, so this is a storage-representation choice, not an approximation.

| Alias | Name | v1 Default | Source / Rationale |
|---|---|---|---|
| RSK-01 | `risk_per_trade_fraction` | **0.25%** | **PD-12-sourced** ("Default per-trade risk 0.25%"). |
| RSK-02 | `max_risk_per_trade_fraction_post_validation` | **0.50%** | **PD-12-sourced** ("max 0.50% post-validation"). **Reserved, inert in v1**: applying a higher fraction requires the evaluator to know a strategy's `validation_status`, which `CandidateLike` does not carry (docs/03 §4: `risk` cannot import `strategies`, and adding an unused field to a structural Protocol speculatively is itself against this milestone's own instructions) — every v1 trade sizes at RSK-01 regardless of strategy status. Registered now so a future milestone that wires validation-status through does not invent the number at that point. |
| RSK-03 | `daily_loss_limit_fraction` | **0.75%** | **PD-12-sourced**. |
| RSK-04 | `weekly_loss_limit_fraction` | **2%** | **PD-12-sourced**. |
| RSK-05 | `max_full_risk_losses_per_day` | **2** | **PD-12-sourced** ("≤2 full-risk losses/day"). |
| RSK-06 | `max_simultaneous_positions` | **1** | **PD-12-sourced** ("one open position"). |
| RSK-07 | `min_reward_risk_ratio` | **1.5** | **PD-12-sourced** ("≥1.5R planned"). Compared against the candidate's own *gross* `planned_r_multiple` (docs/01's own wording, "planned" — not cost-adjusted; cost realism is separately enforced by RSK-10). |
| RSK-08 | `min_stop_distance_fraction` (of entry price) | **0.05%** | Research default. A stop this close to entry, on any realistic XAU/USD price level, is indistinguishable from quoting noise/rounding and would make Part C's `position_size = cash_risk / loss_per_unit` denominator near-zero — an oversized, structurally unsafe position rather than a real trade. Expressed as a *fraction of entry price*, not a fixed dollar amount, per `docs/16` §6's explicit normative consequence ("all Aurum thresholds are era-relative... never fixed dollar amounts"). |
| RSK-09 | `max_stop_distance_fraction` (of entry price) | **5%** | Research default. A stop this wide on the platform's finest decision timeframe (5m, DOC-01 §3.2) is inconsistent with every planned intraday strategy family (DOC-14/24/25 all size stops in bounded ATR multiples, not multi-percent swings) and more plausibly indicates a data or candidate-construction error — a sanity ceiling, not a strategy-specific judgement. |
| RSK-10 | `max_entry_cost_fraction_of_planned_risk` | **10%** | Research default, conservative round number pending real spread data (B-03). Caps combined entry-side cost (spread + 2×slippage, §5.3) as a fraction of the candidate's own stop distance — beyond this, execution friction rather than the strategy's own stop placement would dominate the realised R-multiple denominator (`docs/15` §5.6 cost realism, applied structurally). |
| RSK-11 | `max_account_state_age_seconds` | **300** (5 minutes) | Research default. Matches the platform's finest decision cadence (5m primary timeframe, DOC-01 §3.2) — an account snapshot older than one full decision cycle is presumptively stale. |
| RSK-12 | `max_cost_data_age_seconds` | **300** (5 minutes) | Same rationale as RSK-11, applied to the spread/slippage/commission quote. |

**Derived, never independently registered** (recomputed from RSK-01/RSK-06 whenever a `RiskProfile` is constructed, to avoid two sources of truth that could silently drift apart): `max_total_open_risk_fraction = max_risk_per_strategy_fraction = max_risk_per_direction_fraction = max_instrument_exposure_fraction = max_simultaneous_positions × risk_per_trade_fraction` (v1: `1 × 0.25% = 0.25%`). With only one position ever allowed open at a time, no portfolio-level ceiling can mathematically exceed the per-trade ceiling regardless of what independent number were chosen — deriving rather than separately stating them is the non-arbitrary choice. **Correlated-group exposure is not a separate figure**: XAU/USD is v1's only instrument (PD-01), so "instrument-level" and "correlated-group" exposure are definitionally identical computations (`docs/08` §5) — a genuine cross-instrument correlation model is deferred, not fabricated, exactly as instructed.

## 5. Deterministic Sizing Arithmetic

Implemented in `risk.sizing` as pure functions over `DecimalValue`/`Decimal` — no `float`, ever (ADR-0003/ADR-0010). Every step is conservative: rounding always reduces risk/size, never inflates it.

### 5.1 Riskable equity

```
riskable_equity = min(account_state.account_balance, account_state.account_equity)
```

Never assumes unrealised gains are safely spendable risk budget: an account with open paper *losses* (`equity < balance`) reduces the risk budget immediately; one with open paper *gains* (`equity > balance`) does not increase it until realised. Mirrors DOC-11 §1's "conservative by construction" principle, applied to sizing.

### 5.2 Cash risk

```
cash_risk = riskable_equity × risk_profile.risk_per_trade_fraction        # RSK-01
stop_distance = |candidate.entry_price − candidate.stop_price|
```

Rejected before this point if `stop_distance / candidate.entry_price` falls outside `[RSK-08, RSK-09]` (`STOP_DISTANCE_TOO_SMALL` / `STOP_DISTANCE_TOO_LARGE`), or if `candidate.planned_r_multiple < RSK-07` (`REWARD_RISK_TOO_LOW`).

### 5.3 Cost-aware effective loss per unit

```
round_trip_price_adjustment = cost_assumptions.spread + 2 × cost_assumptions.slippage
```

(entry pays spread + slippage, exit pays slippage again — exactly `research.execution`'s existing `_apply_entry_cost`/`_apply_exit_cost` shape, DOC-11 §5, restated here as a structural mirror per `docs/08` §6.)

Rejected if `round_trip_price_adjustment / stop_distance > RSK-10` (`SPREAD_TOO_WIDE`).

```
if cost_assumptions.commission_rate is not None:
    effective_loss_per_unit = (stop_distance + round_trip_price_adjustment) × (1 + commission_rate)
    usable_cash_risk = cash_risk
elif cost_assumptions.commission_flat is not None:
    effective_loss_per_unit = stop_distance + round_trip_price_adjustment
    usable_cash_risk = cash_risk − commission_flat        # flat fee does not scale with size — reserved out of the budget up front
else:
    effective_loss_per_unit = stop_distance + round_trip_price_adjustment
    usable_cash_risk = cash_risk
```

A flat commission that alone consumes the entire cash risk budget (`usable_cash_risk ≤ 0`) is `COST_DATA_MISSING` — never sized to zero and silently approved.

### 5.4 Raw position size and broker normalization

```
raw_size_lots = usable_cash_risk / (effective_loss_per_unit × instrument.contract_size)
normalized_size = floor_to_increment(raw_size_lots, instrument.size_increment)   # rounds DOWN only, never up
```

- `normalized_size < instrument.min_size` → `SIZE_BELOW_MINIMUM` (never rounded up to the minimum — that would silently exceed the approved cash risk).
- `normalized_size > instrument.max_size` → `SIZE_ABOVE_MAXIMUM` (never silently capped — capping without recomputing every downstream figure would misstate the approval).
- `margin_requirement = normalized_size × instrument.contract_size × candidate.entry_price × instrument.margin_requirement_rate`; if this exceeds `account_state.free_margin` → `INSUFFICIENT_MARGIN`.

### 5.5 Portfolio-level checks (using `docs/08` §5's `PortfolioState`)

- `portfolio_state.position_count ≥ risk_profile.max_simultaneous_positions` → `POSITION_LIMIT`.
- Same `(strategy_id, direction, instrument)` already present in `portfolio_state.open_positions` → `DUPLICATE_EXPOSURE`.
- `portfolio_state.total_open_cash_risk + cash_risk > max_total_open_risk_fraction × riskable_equity` → `TOTAL_OPEN_RISK_LIMIT`.
- Same for `open_cash_risk_by_strategy`/`by_direction`/`by_instrument` against their (derived, §4) ceilings → `STRATEGY_RISK_LIMIT` / `DIRECTIONAL_RISK_LIMIT` (the instrument-level ceiling shares `TOTAL_OPEN_RISK_LIMIT`'s code in v1, since with `max_simultaneous_positions=1` and one instrument the two computations are identical — no separate reason code is needed until a second instrument exists).
- `account_state.realised_pnl_today ≤ −(risk_profile.daily_loss_limit_fraction × account_state.daily_start_equity)`, **or** `portfolio_state.weekly_realised_pnl ≤ −(risk_profile.weekly_loss_limit_fraction × portfolio_state.weekly_start_equity)`, **or** `portfolio_state.full_risk_losses_today ≥ risk_profile.max_full_risk_losses_per_day` → `DAILY_LOSS_LIMIT`. **Reason-code reuse, disclosed**: Part F's closed 22-code list has no separate weekly or loss-streak code; all three are "today's/this-week's realised-outcome circuit breaker" and share one code by design. **Milestone 15 Part D**: `RiskVeto.daily_loss_limit_detail` now carries which sub-condition(s) actually fired directly on the veto record itself — one or more of `DAILY`/`WEEKLY`/`LOSS_STREAK` (`risk.reasons.ALL_DAILY_LOSS_LIMIT_DETAIL_VALUES`), populated only when `DAILY_LOSS_LIMIT` itself fired. This is a separate, additive field, not a 23rd reason code — Part F's 22-code list (§6, AC-09-4) is unchanged. Before this field the sub-condition was still recoverable, just indirectly (re-fetch the referenced account/portfolio snapshot and re-run this section's own comparisons); it is never lost either way.

### 5.6 Estimated execution cost and resulting exposure (persisted, `RiskApproval` fields)

```
estimated_execution_cost = normalized_size × instrument.contract_size × round_trip_price_adjustment
                            + (commission_flat if commission_flat mode else normalized_size × instrument.contract_size × stop_distance × commission_rate)
resulting_total_open_risk = portfolio_state.total_open_cash_risk + cash_risk
```

## 6. Veto Reason Codes (exhaustive — this document does not introduce any code beyond this list)

`ACCOUNT_STATE_MISSING`, `ACCOUNT_STATE_STALE`, `RISK_PROFILE_MISSING`, `INVALID_ENTRY`, `INVALID_STOP`, `INVALID_TARGET`, `STOP_DISTANCE_TOO_SMALL`, `STOP_DISTANCE_TOO_LARGE`, `REWARD_RISK_TOO_LOW`, `COST_DATA_MISSING`, `SPREAD_TOO_WIDE`, `SIZE_BELOW_MINIMUM`, `SIZE_ABOVE_MAXIMUM`, `INSUFFICIENT_MARGIN`, `DAILY_LOSS_LIMIT`, `TOTAL_OPEN_RISK_LIMIT`, `STRATEGY_RISK_LIMIT`, `DIRECTIONAL_RISK_LIMIT`, `POSITION_LIMIT`, `DUPLICATE_EXPOSURE`, `MARKET_CLOSED`, `DATA_STALE`, `EMERGENCY_HALT`.

- `ACCOUNT_STATE_MISSING` — `account_state` or `portfolio_state` was not supplied (`None`) to the evaluator. Both share this code: both are "the account/portfolio picture," docs/08 §5.
- `ACCOUNT_STATE_STALE` — `evaluation_time − account_state.as_of > RSK-11`.
- `RISK_PROFILE_MISSING` — `risk_profile` was not supplied (`None`).
- `INVALID_ENTRY` / `INVALID_STOP` / `INVALID_TARGET` — defence-in-depth re-check of `SetupCandidate`'s own construction invariant (entry/stop/target ordering, non-positive prices) for any `CandidateLike` that reaches the evaluator without having actually passed through `SetupCandidate.__post_init__` (the Protocol does not itself guarantee this — mirrors `pipeline.validation`'s own "defence-in-depth" geometry re-check).
- `STOP_DISTANCE_TOO_SMALL` / `STOP_DISTANCE_TOO_LARGE` — §5.2.
- `REWARD_RISK_TOO_LOW` — §5.2.
- `COST_DATA_MISSING` — `cost_assumptions` was not supplied, or §5.3's flat-commission reservation leaves nothing to size against.
- `SPREAD_TOO_WIDE` — §5.3.
- `SIZE_BELOW_MINIMUM` / `SIZE_ABOVE_MAXIMUM` — §5.4.
- `INSUFFICIENT_MARGIN` — §5.4.
- `DAILY_LOSS_LIMIT` — §5.5 (covers daily, weekly, and loss-streak sub-conditions, disclosed above; `RiskVeto.daily_loss_limit_detail` disambiguates which, Milestone 15 Part D).
- `TOTAL_OPEN_RISK_LIMIT` / `STRATEGY_RISK_LIMIT` / `DIRECTIONAL_RISK_LIMIT` — §5.5.
- `POSITION_LIMIT` — §5.5.
- `DUPLICATE_EXPOSURE` — §5.5.
- `MARKET_CLOSED` — the caller-supplied `market_open` flag (§7) is `False`. `risk` cannot classify sessions itself (cannot import `intelligence`); this is the identical caller-supplies-the-fact pattern `account_state`/`portfolio_state` already use.
- `DATA_STALE` — `evaluation_time − cost_assumptions.as_of > RSK-12`.
- `EMERGENCY_HALT` — `risk_profile.emergency_halt_active is True` (§3). Checked first, short-circuits every other rule.

Multiple reason codes may co-occur on one veto (mirrors `pipeline.validation`'s "traceability over economy" convention) — the evaluator collects every check that fails, once foundational preconditions (account/profile presence, structural candidate validity) pass; a precondition failure short-circuits, since no further arithmetic is meaningful without it.

## 7. Pipeline Integration

- **Research/backtest mode**: `research.backtest.run_backtest` may construct `risk.DeterministicRiskEvaluator` with an explicit research `RiskProfile` (`risk.profile.research_risk_profile`) and an explicit `docs/08`-shaped account/instrument/portfolio/cost snapshot. This is real sizing arithmetic exercised against real (if synthetic) inputs — not a fixture shortcut.
- **Live/`UltronCoordinator` default remains `AlwaysVetoRiskEvaluator`, unchanged.** This document does not flip that default. Nothing in `pipeline.coordinator`'s construction changes; a caller who explicitly injects a `DeterministicRiskEvaluator` may do so (the `RiskEvaluator` Protocol admits either), but no code path in this platform does so for anything other than research/backtest use, and none may until B-04/B-05 resolve and every §9 condition is met.
- **No strategy-specific sizing shortcuts**: `DeterministicRiskEvaluator` reads only `CandidateLike`'s existing fields — it cannot and does not special-case any `strategy_id`.
- **Risk stays downstream of ranking**: unchanged — `UltronCoordinator` already calls `risk_evaluator.evaluate` exactly once, on the ranking winner only, after every earlier gate.
- **v1 backtest integration uses a static per-run account/portfolio snapshot** (disclosed simplification, §9) — `ExecutionSimulator` does not yet feed closed/open positions back into a live-updating `PortfolioState` between candles within one run. The sizing/limit arithmetic itself is fully real and is proven against live-updating scenarios by unit tests constructing `PortfolioState` snapshots directly; only the backtest *wiring*'s dynamism is deferred.

## 8. `DeterministicRiskEvaluator` — What "Research-Ready, Not Live-Ready" Means

Real, deterministic, fully-specified arithmetic (§5) and rule set (§6) — not a stub, not a fixture. Genuinely usable for research/backtest sizing and veto-rate analysis today. **Not live-ready**: every account/instrument fact it consumes is synthetic (`docs/08`), B-04/B-05 remain open, and no code path wires it into any live signal. Live eligibility requires, at minimum, the §9 acceptance steps from both `docs/08` and this document, plus whatever live-integration work is separately scoped once B-04/B-05 close.

## 9. B-04/B-05 Resolution Status

**Neither blocker is resolved.** This document supplies the *rule set and arithmetic* docs/03 §8 already said was not blocked; it does not supply a real broker or account, which remain B-04/B-05's actual content. See `docs/08` §7 for the shared acceptance steps. Additionally, for this document specifically:

- Every RSK-xx threshold not sourced from PD-12 (RSK-08/09/10/11/12) is a reasoned but unvalidated round number, exactly like `docs/10`'s RP-xx precedent — none has been checked against real spread/slippage data (B-03) or real trading outcomes (B-11).
- PD-12 itself is explicitly "Provisional defaults (final rules in risk-rules doc, blocked by B-05)" (`docs/01` §4) — this document *is* that risk-rules doc, but PD-12's own numbers remain provisional until B-05 resolves; this document inherits, not removes, that provisional status.

## 9a. Portfolio Capital-Budget Injection (ADR-0026, `docs/42`, Milestone 24)

`DeterministicRiskEvaluator` (`evaluator.py`) has never read `RSK-01` itself — it only ever reads `risk_profile.risk_per_trade_fraction` off whatever `RiskProfile` its constructor is given; `research_risk_profile()` (§3) is simply the one factory that populates that field from `RSK-01`'s registry default. Milestone 24 adds a second, equally small factory in `risk.profile`:

```python
def with_assigned_capital_budget(
    profile: RiskProfile, *, risk_per_trade_fraction: DecimalValue
) -> RiskProfile:
    return dataclasses.replace(profile, risk_per_trade_fraction=risk_per_trade_fraction)
```

A caller obtains a portfolio-assigned budget from `aurum_core.portfolio.budgeting` (`docs/42` §6) and applies it via this function before constructing the evaluator — the identical "explicit, caller-supplied snapshot" discipline §5.5's `PortfolioState` already established. **§5's sizing arithmetic and `evaluator.py`'s veto logic are byte-for-byte unchanged by this addition.** `risk` does not import `portfolio` (`docs/42` §7 states why this is structurally required, not stylistic). No live call site invokes this path yet — `pipeline` is not modified by Milestone 24.

## 10. Acceptance Criteria for This Document

- [x] AC-09-1: Every PD-12 figure is reproduced exactly and cited as PD-12-sourced, not re-derived or altered.
- [x] AC-09-2: Every non-PD-12 threshold is `[RESEARCH DEFAULT — UNVALIDATED]` with a stated, checkable rationale (§4).
- [x] AC-09-3: The sizing formula (§5) is complete, conservative (rounds only against the trader), and implementable without guessing any intermediate step.
- [x] AC-09-4: Every veto reason code in §6 is exactly one of Part F's given 22 — none invented, none omitted; every reuse (weekly/loss-streak under `DAILY_LOSS_LIMIT`, instrument under `TOTAL_OPEN_RISK_LIMIT`) is explicitly disclosed.
- [x] AC-09-5: Pipeline integration (§7) does not change the live coordinator's fail-closed default.
- [x] AC-09-6: B-04/B-05 resolution status is stated precisely — neither resolved (§9).

## 11. Milestone 67 — Execution Venue Constraint Evaluation

Per ROADMAP.md M67: primarily a formalization/parameterization milestone, not a redesign. Aurum's intended deployment path — paper trading, then funded trading programs, then personal live brokerage accounts (`docs/23` §6's own stage table) — means a high-quality signal may still be rejected, resized, or delayed because the *active execution venue* imposes a deterministic constraint the signal or the account's ordinary risk state does not otherwise trip: a funded-evaluation account's trailing drawdown (a high-water-mark concept, not this document's fixed daily/weekly reset), a consistency rule, a scaling plan, a minimum-trading-days requirement, a weekend- or news-trading restriction specific to one venue. Before this milestone, none of these had any representation anywhere in this platform.

### 11.1 Is "Broker" the correct abstraction? (answered in `docs/08` §9)

No type anywhere in `risk.account` (`AccountState`, `InstrumentMetadata`, `PortfolioState`, `CostAssumptions`) was ever actually named "Broker" — every one is already a caller-supplied, venue-neutral snapshot (§2). "Broker" appears only in this document pair's own title and in the B-04/B-05 blocker names. There is therefore nothing to rename. See `docs/08` §9 for the full reasoning; this section covers only what *was* genuinely missing: a way to express a constraint *type* the fixed RSK-01..12 threshold set (§4) does not cover.

### 11.2 Final definition

**`risk.venue.VenueConstraintCheck`** — a `Protocol`-typed extension point (the same "narrow interface, zero or minimal concrete implementations shipped" pattern `ARCHITECTURE.md` §5 already names for every other seam in this platform: `StateHandler`, `VerificationCheck`, `ResearchProvider`, ...). `check(candidate, *, account_state, portfolio_state, evaluation_time) -> str | None` returns a short, code-like violation identifier or `None`. **`risk.venue.VenueProfile`** bundles zero or more checks under one `venue_profile_id`, recorded on the resulting decision the same way `risk_profile_version` already is.

`DeterministicRiskEvaluator` gains one new, optional constructor parameter, `venue_profile: VenueProfile | None = None`. When `None` (every pre-existing caller, unconditionally), this stage is skipped entirely — zero behaviour change, verified by every one of this document's own 36 pre-existing T-VETO tests passing unmodified. When supplied, its checks run in a genuinely new, fourth stage — **after** every RSK-01..12 check (§5) has already passed, never before and never instead of them:

1. **Signal Quality** — the candidate's own geometry/structural validity (§6: `INVALID_ENTRY`/`INVALID_STOP`/`INVALID_TARGET`, `STOP_DISTANCE_TOO_SMALL`/`_TOO_LARGE`, `REWARD_RISK_TOO_LOW`) — unchanged.
2. **Risk Evaluation** — sizing, margin, portfolio-limit, and loss-circuit-breaker checks (§5.4/§5.5) — unchanged.
3. **Execution Venue Constraint Evaluation** (new) — every `VenueConstraintCheck` in the supplied `VenueProfile`, evaluated only once stages 1–2 have both already cleared.
4. **Final Decision** — `RiskApproval` if nothing above objected; `RiskVeto` otherwise.

A **new veto reason code**, `VENUE_CONSTRAINT_VIOLATION`, is emitted if and only if stage 3 finds a violation — never co-occurring with any of §6's original 22 codes, since stage 3 never runs unless stages 1–2 already fully cleared. A new, additive `RiskVeto.venue_constraint_violation_detail: tuple[str, ...] | None` field (mirroring Milestone 15 Part D's `daily_loss_limit_detail` exactly — same shape, same "`None` unless the parent code fired" validation rule) carries which check(s) actually fired. A new `venue_profile_id: str | None` field on **both** `RiskApproval` and `RiskVeto` records which profile (if any) the decision was evaluated against, whether or not it objected — mirroring `risk_profile_version`'s own audit-trail role. This is precisely the mechanism that distinguishes "bad signal" (any of §6's original 22 codes — the candidate or the account's own risk state was the problem) from "good signal rejected because venue constraints prohibit execution" (`VENUE_CONSTRAINT_VIOLATION` alone, on a candidate that had already cleared every other check).

**§5's sizing arithmetic is byte-for-byte unchanged.** No RSK-xx threshold changed meaning, no formula step was added or reordered — the new stage is strictly additive, running after, never instead of, the existing computation.

### 11.3 Why not extend §6's 22-code list directly, or fold this into `DAILY_LOSS_LIMIT`'s pattern outright?

AC-09-4 certifies that §6's list, **as Milestone 10 originally wrote it**, is exactly Part F's given 22 codes — a claim about that milestone's own deliverable, not a promise that no future milestone may ever add a code for a genuinely new capability that milestone never covered. `VENUE_CONSTRAINT_VIOLATION` is added via this addendum, not by silently editing §6's original text, and `risk.reasons`'s own module-level documentation states plainly why this is not a retroactive violation of AC-09-4. The `daily_loss_limit_detail` precedent could not be reused *as-is*, because its three sub-conditions (daily/weekly/loss-streak) are a closed, fully-known triad the evaluator already fully understands — venue constraint *types* are the opposite: open-ended, vendor-specific, and (per this milestone's explicit instruction) never to be invented here. One new code plus an *undeclared*, open-vocabulary detail field is the smallest faithful extension of that same pattern to a genuinely open-ended case.

### 11.4 Alternatives considered

1. **Extend `RiskProfile`'s existing RSK-xx fields directly** (e.g. add `max_trailing_drawdown_fraction`). Rejected: every existing RSK-xx threshold is a single number checked once against a fixed comparison (§5); trailing drawdown needs a high-water-mark concept `AccountState`/`PortfolioState` do not carry at all, and a consistency rule or scaling plan is not expressible as a single threshold under any comparison this evaluator already performs. Adding fields for constraint *shapes* that don't exist yet would be exactly the kind of speculative, unconfirmed modelling this milestone's own instructions prohibit.
2. **A wholly separate evaluator/module the caller chains after `DeterministicRiskEvaluator`.** Rejected as unnecessarily invasive: it would require every caller to learn and wire a second `RiskEvaluator`-shaped object, duplicate the `RiskDecision`-construction/persistence machinery, and still need some way to distinguish its own vetoes from this evaluator's — all of which the chosen in-evaluator, additive-stage design already provides for free, at far smaller diff size, with zero change to any existing call site.
3. **Reuse an existing code** (e.g. `MARKET_CLOSED` or `RISK_PROFILE_MISSING`) for venue-constraint rejections. Rejected: both already have a distinct, documented meaning (§6); overloading either would make an existing, already-tested caller's interpretation of that code silently wrong the moment a venue profile is supplied.

### 11.5 Assumptions

- **A venue-constraint check never fires unless the candidate is otherwise fully risk-approved.** This is a design choice (§11.2, stage ordering), not a discovered fact — it is what makes the "bad signal vs. good-signal-rejected-by-venue" distinction structurally guaranteed rather than merely usually true.
- **Venue constraint checks are pure and stateless** (`VenueConstraintCheck.check`'s own docstring) — same inputs, same output, always (P-01), the identical discipline `RiskEvaluator.evaluate` itself already follows. A future real check needing state beyond `candidate`/`account_state`/`portfolio_state`/`evaluation_time` (e.g. a running trading-day counter) is that future milestone's own problem to solve with real, confirmed requirements in hand — this milestone does not speculatively pre-provision for it.
- **No real venue's rules are known.** Every field in `docs/08` remains exactly as synthetic as before (`docs/08` §7 unchanged); this addendum adds a mechanism, not a value.

### 11.6 Relationship between execution venue and deterministic risk evaluation

Unchanged relationship, restated precisely: `risk.venue` is downstream of and strictly additive to everything §2–§10 already define. `RiskProfile`/`AccountState`/`InstrumentMetadata`/`PortfolioState`/`CostAssumptions` are untouched; §5's formula is untouched; §6's original 22 codes are untouched; `pipeline.coordinator`'s `AlwaysVetoRiskEvaluator` default is untouched (§7, still true) — this milestone does not wire `DeterministicRiskEvaluator` into any live path, exactly as `docs/23` §9 already prohibits outside a separately-scoped future milestone. Deployment-stage governance (paper → funded evaluation → personal live) is `docs/23` §6's own territory; this addendum does not restate or duplicate it — a `VenueProfile` is simply the mechanism a future, real venue's confirmed constraints would plug into once `docs/23`'s own gates are satisfied.

### 11.7 Remaining open questions

- No real venue (paper, funded-evaluation, or personal-live) has confirmed constraint rules — B-04/B-05 remain exactly as open as `docs/08` §7/§9 state; this addendum resolves neither.
- Zero concrete `VenueConstraintCheck` implementations are shipped anywhere in this codebase as of this milestone — deliberately; see `docs/08` §9.
- Whether a future real venue's rules need data this Protocol's signature does not carry (e.g. a trading-day counter) is unknown until such a venue's rules are actually confirmed.
- `docs/23`'s own deployment-stage go/no-go checklist (§8) is entirely unaffected and remains the actual gate on ever using any of this in a live path.

---
*End of DOC-09.*
