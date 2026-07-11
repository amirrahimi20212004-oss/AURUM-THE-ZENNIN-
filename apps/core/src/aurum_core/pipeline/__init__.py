"""pipeline — Ultron Coordinator: per-candle state machine, health gates,
MarketView construction, reproducibility fingerprints (docs/03 §5.3).
See README.md. Sole owner of the `decisions` schema (ADR-0006).

Milestone 4: strategy invocation, feature/regime consultation, and risk
evaluation are real (`TradeSink` is injected — see `trade_sink.py` — so
what happens to an *approved* candidate stays outside this module, per
P-03). Signal publication itself (`signals`) still does not exist —
out of scope.

Public interface (import from here, not `aurum_core.pipeline.models`/
`db`/`repository` directly):
"""

from aurum_core.pipeline.coordinator import UltronCoordinator
from aurum_core.pipeline.fingerprint import ReproducibilityFingerprint
from aurum_core.pipeline.replay_runner import run_replay
from aurum_core.pipeline.repository import (
    get_fingerprint,
    get_no_trade_reason_codes,
    get_risk_decision_ref,
    get_setup_candidate,
)
from aurum_core.pipeline.trade_sink import TradeSink

__all__ = [
    "ReproducibilityFingerprint",
    "TradeSink",
    "UltronCoordinator",
    "get_fingerprint",
    "get_no_trade_reason_codes",
    "get_risk_decision_ref",
    "get_setup_candidate",
    "run_replay",
]
