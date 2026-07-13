opening_drive — spec: docs/25 (`0.1.0-PROPOSED`, §16 approval checklist still unsigned).

## Status (Milestone 8 — Opening Drive Strategy)

Implemented as a **research-only** hypothesis (task scope: run it through the Milestone 4 research pipeline ahead of approval — this is not an approval). `STRATEGY_VERSION = "0.1.0-research"`; `registry.strategy_state_events` records `activation_state="research_only"` permanently for this version.

- `parameters.py` — DOC-25 §11's 8 `FP-13xx` parameters (pure data; no `registry` import — see docstring for why `atr_period` is not among them).
- `rules.py` — DOC-25 §5's session-selection (London/New York, whichever most recently opened — the concrete proposal answering `docs/07` §11's "which one, or both" question), opening-range, drive-direction/size, and trigger primitives, computed directly over `MarketView`-served candles plus `intelligence.sessions`'s existing pure session-open functions (allowed: the import-linter contract forbids `strategies -> marketdata/api/risk/ai_gateway`, not `-> intelligence`). Needs no swing/level primitive at all — the opening window is anchored purely by session-open time, not price structure.
- `strategy.py` — `OpeningDriveStrategy`, DOC-25 §6-§9 implemented exactly as written, including its still-open items (§15 OD-1..OD-6) — every simplification/engineering judgement call is commented at the exact line it applies to.

Every rule was implemented as written; nothing was tuned, resolved, or silently strengthened to make implementation easier. Two independent mechanisms keep this off live trading regardless: `pipeline.eligibility` refuses any `activation_state != "live_eligible"` strategy whenever `clock.mode == "real"`, and — independently — `intelligence.RegimeEngine.classify()` always returns `"uncertain"` (B-06 open), which is outside this strategy's `supported_regimes` (`bull_trend`/`bear_trend`), so a real pipeline run rejects it at the eligibility stage before `evaluate()` is ever called.

**Not regime-disjoint from `strategies.trend_pullback` — deliberately** (DOC-25 §3, adopting `docs/17` §3.2's own [PROPOSED] compatibility-table entry): both occupy `bull_trend`/`bear_trend`, because both are trend-continuation hypotheses tested via structurally different trigger mechanisms (session-open breakout here, EMA-pullback there), not different market conditions. `pipeline.ranking`'s existing tie-break chain (unchanged since Milestone 5) is exactly the mechanism that resolves the case where both strategies fire for the same instrument/direction/cycle — no new pipeline code was needed for this, the identical "strategy-count/relationship-agnostic by construction" property `docs/24`'s addition already demonstrated for a regime-disjoint pair.

`range_reversion` remains exactly what it was: `DO NOT IMPLEMENT`, no spec approved, no executable logic (out of Milestone 8 scope).
