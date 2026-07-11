"""research — hypothesis registration and reproducible dataset snapshots
(docs/15 §4-§5; Milestone 3). Owns schema `research`. See README.md for
what this milestone does and does not implement (no experiment tracker,
no promotion governance — no strategy exists yet for either to attach
to).

Public interface — import from here, not the submodules directly.
"""

from aurum_core.research.hypotheses import (
    VALID_STATUSES,
    HypothesisError,
    get_hypothesis,
    latest_status,
    record_hypothesis_status,
    register_hypothesis,
)
from aurum_core.research.snapshots import (
    HoldoutViolationError,
    assert_not_holdout,
    create_feature_regime_snapshot,
)

__all__ = [
    "VALID_STATUSES",
    "HoldoutViolationError",
    "HypothesisError",
    "assert_not_holdout",
    "create_feature_regime_snapshot",
    "get_hypothesis",
    "latest_status",
    "record_hypothesis_status",
    "register_hypothesis",
]
