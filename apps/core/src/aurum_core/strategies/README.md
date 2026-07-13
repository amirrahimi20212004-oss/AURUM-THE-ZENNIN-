strategies — strategy framework + one package per strategy. NO storage clients, NO ai_gateway, NO risk imports (docs/03 §4). Consumes MarketView only. Implementation gated: docs/05 §8; specs must be approved first (B-07).

## Status (Milestone 4 — Deterministic Backtesting, Research Validation, and Experiment Infrastructure)

`strategies.framework` is implemented — see `framework/README.md`. Every strategy package (`trend_pullback`, `failed_breakout`, `opening_drive`, `range_reversion`) remains `DO NOT IMPLEMENT`: B-07 open, no spec approved. No real strategy exists anywhere in this repository; `tests/support/fixture_strategies.py` (null-effect and deliberately-overfit fixtures) are test-only and never importable from production code.

## Status (Milestone 5 — Multi-Strategy Opportunity Engine and First Strategy Candidate)

`trend_pullback` now has a real, production implementation of DOC-14 (`0.1.0-PROPOSED`) — the task's explicit instruction was to run this hypothesis through the Milestone 4 research pipeline *ahead of* the §16 approval checklist, so this is not an approval: `STRATEGY_VERSION = "0.1.0-research"` and its Strategy Registry `activation_state` is permanently `"research_only"` (`pipeline.strategy_bootstrap`). See `trend_pullback/strategy.py`'s module docstring for the two independent reasons it can never become live-eligible.

`rules.py` implements DOC-14 §5's swing-point/impulse-leg/pullback-depth primitives directly over `MarketView`-served candles rather than through the Feature Engine — see that module's docstring for why (a bounded historical scan `FeatureView`'s single-current-value interface can't serve, and a strategy-specific rule set, not a shared cross-strategy descriptor). Two new Feature Engine features it *does* consume as real-time quantities — `atr`, `ema_close_1h` — were added to `intelligence.engine` for this milestone.

`failed_breakout`/`opening_drive`/`range_reversion` remain exactly what they were: `DO NOT IMPLEMENT`, no spec approved, no executable logic — now additionally registered in `registry.strategy_registrations` as `implementation_status="not_implemented"` so the Strategy Registry (and the Opportunity Engine built on it) can report their absence honestly rather than by their mere absence from a Python mapping.

## Status (Milestone 6 — Real Data Provider Activation, Failed Breakout Strategy, and Expanded Opportunity Selection)

`failed_breakout` now has a real, research-only implementation of DOC-24 (`0.1.0-PROPOSED`) — same posture as Milestone 5's Trend Pullback: `STRATEGY_VERSION = "0.1.0-research"`, `activation_state="research_only"` permanently. See `failed_breakout/strategy.py`'s module docstring for the two independent reasons it can never become live-eligible, and `failed_breakout/README.md` for the file-by-file summary.

Deliberately regime-disjoint from `trend_pullback` (DOC-24 §3): Trend Pullback is trend-continuation only; Failed Breakout is range-boundary/reversion only (`balanced_range`/`compression`). Both are now real entries in `registry.strategy_registrations`/`build_strategy_registry()` (`pipeline.strategy_bootstrap`), so the Opportunity Engine (`pipeline.eligibility`/`.validation`/`.ranking`) genuinely compares two independent strategies' candidates — no change was needed to that engine itself to support a second strategy (Milestone 5 built it strategy-count-agnostic from the start).

`opening_drive`/`range_reversion` remain exactly what they were: `DO NOT IMPLEMENT`, no spec approved, no executable logic (out of Milestone 6 scope by direct instruction).

## Status (Milestone 8 — Opening Drive Strategy)

`opening_drive` now has a real, research-only implementation of DOC-25 (`0.1.0-PROPOSED`) — same posture as Milestones 5/6: `STRATEGY_VERSION = "0.1.0-research"`, `activation_state="research_only"` permanently. See `opening_drive/README.md` for the file-by-file summary and `opening_drive/strategy.py`'s module docstring for the two independent reasons it can never become live-eligible.

**Not regime-disjoint from `trend_pullback` — deliberately** (DOC-25 §3, adopting `docs/17` §3.2's own [PROPOSED] compatibility-table entry): both occupy `bull_trend`/`bear_trend`, two structurally different trend-continuation mechanisms (session-open breakout vs. EMA-pullback) rather than different market conditions. All three real strategies now register in `registry.strategy_registrations`/`build_strategy_registry()` (`pipeline.strategy_bootstrap`) — no change was needed to the Opportunity Engine (`pipeline.eligibility`/`.validation`/`.ranking`) to support a third strategy, verified (not assumed) by extending `tests/test_pipeline_opportunity_engine_two_strategies.py` with a genuine three-candidate ranking case.

`range_reversion` remains exactly what it was: `DO NOT IMPLEMENT`, no spec approved, no executable logic (out of Milestone 8 scope).
