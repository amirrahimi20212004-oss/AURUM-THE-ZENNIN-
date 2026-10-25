"""Chronological development / validation / holdout partitions, and the
holdout gate (directive §21; Aurum ADR-0016 discipline).

Three rules, each enforced in code rather than by convention:

1. **Boundaries are fixed once per instrument, in calendar time, and
   persisted append-only.** The first `SplitPlan` recorded for an
   instrument key wins; a later dataset for the same instrument reuses
   it. Moving a boundary after seeing a result is itself holdout
   leakage, so there is no API to move one.
2. **A partition view never contains a bar past the partition's end.**
   Earlier bars are included as indicator warm-up (all computations are
   causal), but a strategy evaluated on `development` cannot read one
   validation price, and nothing evaluated on `validation` can read the
   holdout. Trades still open at the end resolve as `data_ended`.
3. **The holdout opens exactly once per (family, instrument), by a named
   human.** `HoldoutLedger.record_unlock` refuses AI/agent/system
   identities and a second unlock for the same pair. Its consumption is
   recorded so a consumed holdout is never re-presented as fresh
   independent evidence. The research loop never calls it.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import numpy as np

from aurum_core.strategy_lab.data.bars import BarSeries

Partition = Literal["development", "validation", "holdout"]
PARTITIONS: tuple[Partition, ...] = ("development", "validation", "holdout")

DEFAULT_DEV_FRACTION = 0.60
DEFAULT_VALIDATION_FRACTION = 0.20
"""Holdout is the remaining 0.20. Both are UNVALIDATED research defaults
(docs/84 parameter register): they set how much evidence each stage can
carry, not a fact about markets."""


class HoldoutViolationError(RuntimeError):
    """A read of the holdout was attempted without a recorded unlock."""


class HoldoutAlreadyUnlockedError(RuntimeError):
    """The (family, instrument) holdout was already unlocked once."""


@dataclass(frozen=True, slots=True)
class SplitPlan:
    instrument_key: str
    """`instrument|contract_type|provider` — a CFD and a future never
    share a plan, and neither do two vendors' versions of one market."""
    dev_end_ns: int
    validation_end_ns: int
    data_start_ns: int
    data_end_ns: int
    created_utc: str
    method: str

    def bounds(self, partition: Partition) -> tuple[int, int]:
        if partition == "development":
            return self.data_start_ns, self.dev_end_ns
        if partition == "validation":
            return self.dev_end_ns, self.validation_end_ns
        return self.validation_end_ns, self.data_end_ns + 1


def propose_split(
    bars: BarSeries,
    *,
    instrument_key: str,
    dev_fraction: float = DEFAULT_DEV_FRACTION,
    validation_fraction: float = DEFAULT_VALIDATION_FRACTION,
) -> SplitPlan:
    """Fractions of *calendar time*, snapped to the next UTC midnight so
    no session is split across two partitions mid-day."""
    if not (0 < dev_fraction < 1 and 0 < validation_fraction < 1):
        raise ValueError("fractions must be in (0, 1)")
    if dev_fraction + validation_fraction >= 1:
        raise ValueError("development + validation must leave a non-empty holdout")
    start, end = int(bars.open_ns[0]), int(bars.open_ns[-1])
    day = 86_400 * 1_000_000_000

    def snap(ns: float) -> int:
        return (int(ns) // day + 1) * day

    dev_end = snap(start + (end - start) * dev_fraction)
    val_end = snap(start + (end - start) * (dev_fraction + validation_fraction))
    if not (start < dev_end < val_end <= end):
        raise ValueError("dataset too short for a three-way split")
    return SplitPlan(
        instrument_key=instrument_key,
        dev_end_ns=dev_end,
        validation_end_ns=val_end,
        data_start_ns=start,
        data_end_ns=end,
        created_utc=datetime.now(tz=UTC).isoformat(),
        method=f"calendar-fraction dev={dev_fraction} val={validation_fraction} snapped-utc-midnight",
    )


@dataclass(frozen=True, slots=True)
class PartitionView:
    """Bars `[0, end_index)` plus the index from which decisions count.
    `bars` never extends past the partition end."""

    partition: Partition
    bars: BarSeries
    decision_start_index: int
    start_ns: int
    end_ns: int


@dataclass(frozen=True, slots=True)
class HoldoutUnlock:
    unlock_id: str
    family_id: str
    instrument_key: str
    reviewer_identity: str
    reason: str
    unlocked_utc: str


def partition_view(
    bars: BarSeries,
    plan: SplitPlan,
    partition: Partition,
    *,
    unlock: HoldoutUnlock | None = None,
) -> PartitionView:
    if partition == "holdout" and (
        unlock is None or unlock.instrument_key != plan.instrument_key
    ):
        raise HoldoutViolationError(
            f"holdout for {plan.instrument_key} requires a recorded human unlock"
        )
    start, end = plan.bounds(partition)
    end_index = int(np.searchsorted(bars.open_ns, end, side="left"))
    start_index = int(np.searchsorted(bars.open_ns, start, side="left"))
    view = bars.slice(0, end_index)
    return PartitionView(partition, view, start_index, start, end)


_NON_HUMAN = re.compile(
    r"^(|claude|ai|agent|assistant|system|bot|automation|scheduler|research[_ -]?loop|codex|chatgpt|gpt)$",
    re.IGNORECASE,
)


class HoldoutLedger:
    """Append-only JSONL ledger of split plans, unlocks and consumptions.

    One file per lab state directory. Records are never edited or
    deleted; the only correction is a later, explicit record."""

    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)

    def _records(self) -> list[dict[str, object]]:
        out: list[dict[str, object]] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
        return out

    def _append(self, record: dict[str, object]) -> None:
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    def plan_for(self, instrument_key: str) -> SplitPlan | None:
        for record in self._records():
            if (
                record["kind"] == "split_plan"
                and record["instrument_key"] == instrument_key
            ):
                payload = {k: v for k, v in record.items() if k != "kind"}
                return SplitPlan(**payload)  # type: ignore[arg-type]
        return None

    def get_or_create_plan(self, bars: BarSeries, *, instrument_key: str) -> SplitPlan:
        existing = self.plan_for(instrument_key)
        if existing is not None:
            return existing
        plan = propose_split(bars, instrument_key=instrument_key)
        self._append({"kind": "split_plan", **asdict(plan)})
        return plan

    def unlock_for(self, family_id: str, instrument_key: str) -> HoldoutUnlock | None:
        for record in self._records():
            if (
                record["kind"] == "holdout_unlock"
                and record["family_id"] == family_id
                and record["instrument_key"] == instrument_key
            ):
                payload = {k: v for k, v in record.items() if k != "kind"}
                return HoldoutUnlock(**payload)  # type: ignore[arg-type]
        return None

    def record_unlock(
        self,
        *,
        family_id: str,
        instrument_key: str,
        reviewer_identity: str,
        reason: str,
    ) -> HoldoutUnlock:
        if _NON_HUMAN.match(reviewer_identity.strip()):
            raise HoldoutViolationError(
                f"reviewer_identity {reviewer_identity!r} is not a named human; the AI "
                "plane has no authority to open a holdout"
            )
        if len(reason.strip()) < 20:
            raise HoldoutViolationError(
                "a holdout unlock needs a written reason (>= 20 chars)"
            )
        if self.unlock_for(family_id, instrument_key) is not None:
            raise HoldoutAlreadyUnlockedError(
                f"holdout for ({family_id}, {instrument_key}) was already unlocked; a "
                "family gets one look, ever"
            )
        unlock = HoldoutUnlock(
            unlock_id=f"unlock-{family_id}-{instrument_key}".replace("|", "_"),
            family_id=family_id,
            instrument_key=instrument_key,
            reviewer_identity=reviewer_identity.strip(),
            reason=reason.strip(),
            unlocked_utc=datetime.now(tz=UTC).isoformat(),
        )
        self._append({"kind": "holdout_unlock", **asdict(unlock)})
        return unlock

    def record_consumption(self, unlock: HoldoutUnlock, *, experiment_id: str) -> None:
        if self.is_consumed(unlock):
            raise HoldoutAlreadyUnlockedError(
                f"holdout {unlock.unlock_id} already consumed; it is no longer independent"
            )
        self._append(
            {
                "kind": "holdout_consumed",
                "unlock_id": unlock.unlock_id,
                "experiment_id": experiment_id,
                "consumed_utc": datetime.now(tz=UTC).isoformat(),
            }
        )

    def is_consumed(self, unlock: HoldoutUnlock) -> bool:
        return any(
            r["kind"] == "holdout_consumed" and r["unlock_id"] == unlock.unlock_id
            for r in self._records()
        )

    def summary(self) -> dict[str, int]:
        records = self._records()
        return {
            "split_plans": sum(r["kind"] == "split_plan" for r in records),
            "holdout_unlocks": sum(r["kind"] == "holdout_unlock" for r in records),
            "holdouts_consumed": sum(r["kind"] == "holdout_consumed" for r in records),
        }
