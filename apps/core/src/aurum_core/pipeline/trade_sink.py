"""`TradeSink` — what happens to a risk-*approved* candidate (docs/02
P-03: "backtest, shadow, and live run the same strategy, regime, and
risk code, differing only in event source... and execution model").

The decision path up to and including risk approval is identical in
every mode (`UltronCoordinator` itself, unconditionally) — what differs
is what receives an approved candidate: live/shadow would hand it to a
Signal Publisher (`signals`, not built — out of this milestone's scope,
no broker/live signals), backtest hands it to
`research.execution.ExecutionSimulator`. Injecting this as a Protocol
keeps that divergence outside the coordinator's own code, exactly where
P-03 says the difference belongs.
"""

from typing import Protocol

from aurum_core.risk import RiskApproval
from aurum_core.strategies.framework import SetupCandidate


class TradeSink(Protocol):
    def handle_approved_candidate(
        self,
        *,
        correlation_id: str,
        candidate: SetupCandidate,
        risk_approval: RiskApproval,
    ) -> None: ...
