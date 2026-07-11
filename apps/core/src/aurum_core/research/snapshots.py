"""Research-side dataset snapshot access (DOC-15 §5.1 partition
discipline; task scope item 9). `research` reads only snapshot manifests
here, never live tables directly (docs/15 §2) — actually *building* a
snapshot requires reading canonical candles via `marketdata.MarketView`,
which docs/03 §4's import matrix does not permit `research` to do
directly, so that half lives in `intelligence.snapshots` (which may
reach `marketdata`) and is only re-exported here for callers who prefer
importing everything from `research`.
"""

from datetime import datetime

from aurum_core.intelligence.snapshots import create_feature_regime_snapshot
from aurum_core.registry import get_dataset_snapshot_manifest

__all__ = [
    "HoldoutViolationError",
    "assert_not_holdout",
    "create_feature_regime_snapshot",
]


class HoldoutViolationError(RuntimeError):
    """DOC-15 §5.4: the final holdout region is structurally unreadable
    except through a single, logged holdout unlock. This milestone
    provides no unlock path (no experiment exists yet to unlock one for)
    — every read against a holdout region is, for now, unconditionally
    refused."""


def assert_not_holdout(*, manifest_id: str, evaluation_time: datetime) -> None:
    """Raise `HoldoutViolationError` if `evaluation_time` falls at or
    after the manifest's registered `holdout_start` (DOC-15 §5.4). A
    manifest with no `holdout_start` has no holdout region at all —
    nothing to guard, so this is a no-op for it. Call this before any
    future code reads snapshot data for anything resembling
    optimisation/tuning; it is intentionally *not* wired into
    `create_feature_regime_snapshot` itself, which must be able to
    register a manifest that has a holdout region without tripping it.
    """
    manifest = get_dataset_snapshot_manifest(manifest_id)
    holdout_start = manifest["holdout_start"]
    if holdout_start is not None and evaluation_time >= holdout_start:
        raise HoldoutViolationError(
            f"evaluation_time {evaluation_time.isoformat()} falls inside manifest "
            f"{manifest_id!r}'s holdout region (holdout_start="
            f"{holdout_start.isoformat()}) — DOC-15 §5.4 forbids reading it "
            f"outside a registered holdout unlock, which this milestone does "
            f"not implement"
        )
