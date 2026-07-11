trend_pullback — spec: docs/14 (`0.1.0-PROPOSED`, §16 approval checklist still unsigned).

## Status (Milestone 5 — Multi-Strategy Opportunity Engine and First Strategy Candidate)

Implemented as a **research-only** hypothesis (task scope: run it through the Milestone 4 research pipeline ahead of approval — this is not an approval). `STRATEGY_VERSION = "0.1.0-research"`; `registry.strategy_state_events` records `activation_state="research_only"` permanently for this version.

- `parameters.py` — DOC-14 §11's 12 `FP-11xx` parameters (pure data; no `registry` import — see docstring for why `atr_period`/`ema_period` are not among them).
- `rules.py` — DOC-14 §5's swing-point/impulse-leg/pullback-depth primitives, computed directly over `MarketView`-served candles (not a Feature Engine feature — see docstring).
- `strategy.py` — `TrendPullbackStrategy`, DOC-14 §6-§9 implemented exactly as written, including its still-open items (§15 OD-1..OD-6) — every simplification/engineering judgement call is commented at the exact line it applies to.

Every rule was implemented as written; nothing was tuned, resolved, or silently strengthened to make implementation easier. Two independent mechanisms keep this off live trading regardless: `pipeline.eligibility` refuses any `activation_state != "live_eligible"` strategy whenever `clock.mode == "real"`, and — independently — `intelligence.RegimeEngine.classify()` always returns `"uncertain"` (B-06 open), which is outside this strategy's `supported_regimes`, so a real pipeline run rejects it at the eligibility stage before `evaluate()` is ever called.
