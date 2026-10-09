"""Order-flow recorders for data that cannot be reconstructed later (M92 7-8).

A trade tape can be re-downloaded; the state of the order book at a past instant
cannot. Collection is therefore the point, and nothing in this package makes a
predictive claim.

The one thing to know before using any signed quantity here: Coinbase's `side`
field is the MAKER's side, so it is inverted as an aggressor flag. See
`semantics` — the mapping is asserted by a permanent test that fails loudly if
the venue changes.
"""

from aurum_core.orderflow.depth import DepthSnapshot, depth_collapse
from aurum_core.orderflow.recorder import (
    MIN_SEPARATION,
    DepthRecorder,
    JsonlSink,
    SemanticsViolationError,
    TradeRecorder,
)
from aurum_core.orderflow.semantics import (
    MAKER_SIDE_TO_AGGRESSOR,
    Aggressor,
    SemanticsCheck,
    aggressor_from_maker_side,
    verify_maker_side_semantics,
)
from aurum_core.orderflow.trades import (
    FlowWindow,
    Trade,
    aggregate,
    cumulative_delta,
)

__all__ = [
    "MAKER_SIDE_TO_AGGRESSOR",
    "MIN_SEPARATION",
    "Aggressor",
    "DepthRecorder",
    "DepthSnapshot",
    "FlowWindow",
    "JsonlSink",
    "SemanticsCheck",
    "SemanticsViolationError",
    "Trade",
    "TradeRecorder",
    "aggregate",
    "aggressor_from_maker_side",
    "cumulative_delta",
    "depth_collapse",
    "verify_maker_side_semantics",
]
