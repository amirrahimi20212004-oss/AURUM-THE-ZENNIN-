"""`AlwaysVetoRiskEvaluator` — the only production `RiskEvaluator` this
milestone ships.

Every candidate is vetoed, unconditionally. This is not a stub standing
in for real sizing logic — it is the honest, fail-closed behaviour
required by the current state of two blockers: B-04/B-05 (account and
sizing model) and DOC-09 (risk-rules document) are both open, so there
is no approved arithmetic by which this evaluator could compute a
position size (task scope: "Do not implement production account sizing
or live risk rules unless DOC-09 is approved"). Mirrors
`intelligence.RegimeEngine.classify()`'s always-`"uncertain"` behaviour
from Milestone 3 — the same "infrastructure real, thresholds/models
absent" pattern, applied to risk.

A *test-only* fixture evaluator that can approve (to exercise the
execution-simulation code path) lives in `tests/support/fixture_risk.py`
— never in this module, exactly as `marketdata.FixtureFileAdapter` is
real/shipped while `tests.support.marketdata_fake_adapter` is test-only.
"""

from datetime import datetime

from aurum_core.risk.decisions import RiskVeto
from aurum_core.risk.identity import compute_candidate_params_hash
from aurum_core.risk.types import CandidateLike

NO_APPROVED_RISK_PROFILE_VERSION = "v0-unapproved-no-sizing-model"
"""Explicit, honestly-named "no approved profile" version string —
the same `"v0-..."` convention `registry.PHASE1_EMPTY_CONFIGURATION_VERSION`
uses for "this is a real, deliberate empty state," never a fabricated
placeholder. (`intelligence.regime` used to be another example of this
pattern before Milestone 9 activated a real, documented config —
`docs/10` — for it.)"""


class AlwaysVetoRiskEvaluator:
    risk_profile_version = NO_APPROVED_RISK_PROFILE_VERSION

    def evaluate(
        self, candidate: CandidateLike, *, evaluation_time: datetime
    ) -> RiskVeto:
        return RiskVeto(
            candidate_params_hash=compute_candidate_params_hash(candidate),
            risk_profile_version=self.risk_profile_version,
            reason_codes=("NO_APPROVED_RISK_PROFILE",),
            evaluated_at=evaluation_time,
        )
