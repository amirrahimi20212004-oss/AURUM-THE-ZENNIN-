framework — StrategyInterface, StrategyContext, SetupCandidate/NoTrade, MarketView/FeatureView structural types. docs/03 §6.

## Status (Milestone 4 — Deterministic Backtesting, Research Validation, and Experiment Infrastructure)

Implemented: `StrategyInterface` (`(StrategyContext) -> SetupCandidate | NoTrade`, exactly the pure-function shape docs/14 §9 describes for a strategy, generalised — no strategy content), `StrategyContext` (immutable: instrument, evaluation_time, `MarketViewLike`, `FeatureViewLike`, `RegimeRecord | None`, config_version, resolved parameters), `SetupCandidate` (field list per docs/14 §10, degenerate-geometry rejection built into `__post_init__`), `NoTrade` (reason codes, P-12).

`MarketViewLike`/`FeatureViewLike`/`CandleLike`/`ServedFeatureValueLike` (`types.py`) are structural `Protocol`s, not imports of `marketdata`/`intelligence` — `strategies` is not allowed to import either (docs/03 §4). `pipeline`/`research.backtest` construct the real `MarketView`/`FeatureView` and pass them in; Python's structural typing does the rest.

No strategy implements `StrategyInterface` in production code this milestone (B-07 open) — only test fixtures (`tests/support/fixture_strategies.py`) do, to exercise the pipeline/backtest code path end-to-end without fabricating a real trading strategy.

## Status (Milestone 5 — Multi-Strategy Opportunity Engine and First Strategy Candidate)

`strategies.trend_pullback.TrendPullbackStrategy` is now this Protocol's first real, production implementation — see `strategies/trend_pullback/README.md`. Everything above about the framework itself is unchanged: `StrategyContext`/`SetupCandidate`/`NoTrade`/the structural `MarketViewLike`/`FeatureViewLike` types were designed in Milestone 4 to support exactly this without modification, and did.
