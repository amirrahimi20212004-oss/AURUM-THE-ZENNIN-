"""UTC-only timestamp validation ("typed time", docs/03 §3; docs/04 §5).

Stdlib-only, consistent with `common`'s import rule (docs/03 §4). All
stored timestamps in Aurum are UTC, timezone-aware, never naive, at every
layer (docs/04 §5) — this module is the single place that rule is
enforced in code.
"""

from datetime import datetime, timedelta

_ZERO_OFFSET = timedelta(0)


def require_utc(value: datetime, *, field_name: str) -> datetime:
    """Return `value` unchanged if it is a timezone-aware UTC datetime.

    Raises ValueError for naive datetimes and for datetimes carrying any
    timezone other than UTC (docs/04 §5: "All stored timestamps are UTC
    ... timezone-aware, never naive, at every layer").
    """
    offset = value.utcoffset()
    if value.tzinfo is None or offset is None:
        raise ValueError(f"{field_name} must be timezone-aware, got a naive datetime")
    if offset != _ZERO_OFFSET:
        raise ValueError(f"{field_name} must be UTC, got offset {offset}")
    return value
