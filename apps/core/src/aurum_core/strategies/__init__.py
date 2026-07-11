"""strategies — strategy framework + one package per strategy. NO storage
clients, NO ai_gateway, NO risk imports (docs/03 §4). See README.md.

Milestone 4: `strategies.framework` (StrategyInterface, StrategyContext,
SetupCandidate/NoTrade) is implemented. Every strategy package
(`trend_pullback`, `failed_breakout`, `opening_drive`, `range_reversion`)
remains DO NOT IMPLEMENT: gated by docs/05 §8; specs must be approved
first (B-07)."""
