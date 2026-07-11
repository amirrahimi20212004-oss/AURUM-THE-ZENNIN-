failed_breakout — spec: docs/24 (`0.1.0-PROPOSED`, §16 approval checklist still unsigned).

## Status (Milestone 6 — Real Data Provider Activation, Failed Breakout Strategy, and Expanded Opportunity Selection)

Implemented as a **research-only** hypothesis (task scope: run it through the Milestone 4 research pipeline ahead of approval — this is not an approval). `STRATEGY_VERSION = "0.1.0-research"`; `registry.strategy_state_events` records `activation_state="research_only"` permanently for this version.

- `parameters.py` — DOC-24 §11's 14 `FP-12xx` parameters (pure data; no `registry` import — see docstring for why `atr_period` is not among them).
- `rules.py` — DOC-24 §5's reference-level (previous-day/session/prior-swing), sweep, rejection, retest, and trigger primitives, computed directly over `MarketView`-served candles (not a Feature Engine feature — see docstring) plus `intelligence.sessions`'s existing pure session-window functions (allowed: the import-linter contract forbids `strategies -> marketdata/api/risk/ai_gateway`, not `-> intelligence`).
- `strategy.py` — `FailedBreakoutStrategy`, DOC-24 §6-§9 implemented exactly as written, including its still-open items (§15 OD-1..OD-6) — every simplification/engineering judgement call is commented at the exact line it applies to.

Every rule was implemented as written; nothing was tuned, resolved, or silently strengthened to make implementation easier. Two independent mechanisms keep this off live trading regardless: `pipeline.eligibility` refuses any `activation_state != "live_eligible"` strategy whenever `clock.mode == "real"`, and — independently — `intelligence.RegimeEngine.classify()` always returns `"uncertain"` (B-06 open), which is outside this strategy's `supported_regimes` (`balanced_range`/`compression`), so a real pipeline run rejects it at the eligibility stage before `evaluate()` is ever called.

Deliberately regime-disjoint from `strategies.trend_pullback` by design (DOC-24 §3): Trend Pullback is trend-continuation only (`bull_trend`/`bear_trend`), Failed Breakout is range-boundary/reversion only (`balanced_range`/`compression`) — the two strategies are not competing hypotheses about the same market condition.
