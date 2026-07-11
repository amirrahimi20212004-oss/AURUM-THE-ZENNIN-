strategies — strategy framework + one package per strategy. NO storage clients, NO ai_gateway, NO risk imports (docs/03 §4). Consumes MarketView only. Implementation gated: docs/05 §8; specs must be approved first (B-07).

## Status (Milestone 4 — Deterministic Backtesting, Research Validation, and Experiment Infrastructure)

`strategies.framework` is implemented — see `framework/README.md`. Every strategy package (`trend_pullback`, `failed_breakout`, `opening_drive`, `range_reversion`) remains `DO NOT IMPLEMENT`: B-07 open, no spec approved. No real strategy exists anywhere in this repository; `tests/support/fixture_strategies.py` (null-effect and deliberately-overfit fixtures) are test-only and never importable from production code.
