"""pipeline — Ultron Coordinator: per-candle state machine, health gates,
MarketView construction, reproducibility fingerprints (docs/03 §5.3).
See README.md. Sole owner of the `decisions` schema (ADR-0006).

Implemented (Sprint 1 Milestone 1): the walking-skeleton path only —
`CandleClosed` in, `NoTradeRecorded` out, given a genuinely empty
strategy registry. MarketView, strategy invocation, risk veto, and
signal publication are not implemented (later phases; strategies/risk/
signals modules do not exist yet).

Public interface (import from here, not `aurum_core.pipeline.models`/
`db`/`repository` directly):
"""

from aurum_core.pipeline.coordinator import UltronCoordinator
from aurum_core.pipeline.fingerprint import ReproducibilityFingerprint
from aurum_core.pipeline.repository import get_fingerprint, get_no_trade_reason_codes

__all__ = [
    "ReproducibilityFingerprint",
    "UltronCoordinator",
    "get_fingerprint",
    "get_no_trade_reason_codes",
]
