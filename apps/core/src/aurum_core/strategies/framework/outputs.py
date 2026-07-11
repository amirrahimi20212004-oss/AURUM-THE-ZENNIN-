"""`SetupCandidate` / `NoTrade` — a strategy's raw `evaluate()` output
(docs/03 §6; field list per docs/14 §10's "SetupCandidate Payload" —
that section is used here only as the template for what a candidate
must carry, not as strategy content; no docs/14 parameter or rule is
adopted). `pipeline` (or `research.backtest`) wraps whichever of these
is returned into a persisted, correlation-ID-bearing record — these
types themselves carry no correlation ID because they are not yet a
pipeline-run-scoped record until a coordinator receives them (ADR-0006's
lifecycle-category distinction, applied one level down).

No free text anywhere on `SetupCandidate`: only rule-ID/reason codes
(`rule_trace`, `reason_codes`) — narrative belongs to the AI plane
(P-04), which cannot write here regardless since these are plain
in-process dataclasses, not an `ai_gateway`-writable schema.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_contracts import DecimalValue

from aurum_core.common.time import require_utc

Direction = Literal["long", "short"]
EntryType = Literal["market", "limit", "stop"]

_VALID_DIRECTIONS = frozenset({"long", "short"})
_VALID_ENTRY_TYPES = frozenset({"market", "limit", "stop"})


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


def _require_nonempty_tuple(value: tuple[str, ...], *, field_name: str) -> None:
    if len(value) == 0:
        raise ValueError(f"{field_name} must contain at least one entry")


@dataclass(frozen=True, slots=True, kw_only=True)
class SetupCandidate:
    strategy_id: str
    strategy_version: str
    direction: Direction
    entry_type: EntryType
    entry_price: DecimalValue
    stop_price: DecimalValue
    target_price: DecimalValue
    entry_valid_until: datetime
    trigger_candle_id: str
    source_candle_ids: tuple[str, ...]
    rule_trace: tuple[str, ...]
    parameters_used: tuple[str, ...]
    regime_record_ref: str | None
    feature_vector_ref: str | None
    evaluation_time: datetime

    def __post_init__(self) -> None:
        _require_nonempty(self.strategy_id, field_name="strategy_id")
        _require_nonempty(self.strategy_version, field_name="strategy_version")
        if self.direction not in _VALID_DIRECTIONS:
            raise ValueError(
                f"direction must be one of {sorted(_VALID_DIRECTIONS)}, got {self.direction!r}"
            )
        if self.entry_type not in _VALID_ENTRY_TYPES:
            raise ValueError(
                f"entry_type must be one of {sorted(_VALID_ENTRY_TYPES)}, got {self.entry_type!r}"
            )
        require_utc(self.evaluation_time, field_name="evaluation_time")
        require_utc(self.entry_valid_until, field_name="entry_valid_until")
        if self.entry_valid_until < self.evaluation_time:
            raise ValueError("entry_valid_until must not precede evaluation_time")
        _require_nonempty(self.trigger_candle_id, field_name="trigger_candle_id")
        _require_nonempty_tuple(self.source_candle_ids, field_name="source_candle_ids")
        _require_nonempty_tuple(
            self.rule_trace, field_name="rule_trace"
        )  # RE-P3-style explainability: which conditions fired

        entry = self.entry_price.to_decimal()
        stop = self.stop_price.to_decimal()
        target = self.target_price.to_decimal()
        # Degenerate-geometry rejection (DOC-14 §9 C-07's concept,
        # generalised to any strategy): a candidate whose stop/target
        # aren't on the correct sides of entry is structurally invalid,
        # never merely "risky" — reject before it ever reaches risk
        # evaluation or the executor.
        if self.direction == "long":
            if not (stop < entry < target):
                raise ValueError(
                    f"long candidate must satisfy stop < entry < target, got "
                    f"stop={stop}, entry={entry}, target={target}"
                )
        else:
            if not (target < entry < stop):
                raise ValueError(
                    f"short candidate must satisfy target < entry < stop, got "
                    f"target={target}, entry={entry}, stop={stop}"
                )

    @property
    def planned_r_multiple(self) -> Decimal:
        """Planned reward:risk ratio (DOC-14 §10: "computed planned
        R:R") — derived, never a separately-supplied field that could
        drift from the actual prices."""
        entry = self.entry_price.to_decimal()
        stop = self.stop_price.to_decimal()
        target = self.target_price.to_decimal()
        return abs(target - entry) / abs(entry - stop)


@dataclass(frozen=True, slots=True, kw_only=True)
class NoTrade:
    strategy_id: str
    strategy_version: str
    reason_codes: tuple[str, ...]
    evaluation_time: datetime

    def __post_init__(self) -> None:
        _require_nonempty(self.strategy_id, field_name="strategy_id")
        _require_nonempty(self.strategy_version, field_name="strategy_version")
        require_utc(self.evaluation_time, field_name="evaluation_time")
        _require_nonempty_tuple(
            self.reason_codes, field_name="reason_codes"
        )  # P-12: No Trade always carries reason codes
