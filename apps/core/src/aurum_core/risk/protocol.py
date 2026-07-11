"""`RiskEvaluator` (docs/03 §8: "deterministic inputs only... Emits
either an approval record... or a veto record"). Runs last, immediately
before publication/execution (docs/03 §5.3) — never before a candidate
has already passed strategy evaluation.
"""

from datetime import datetime
from typing import Protocol

from aurum_core.risk.decisions import RiskDecision
from aurum_core.risk.types import CandidateLike


class RiskEvaluator(Protocol):
    risk_profile_version: str

    def evaluate(
        self, candidate: CandidateLike, *, evaluation_time: datetime
    ) -> RiskDecision: ...
