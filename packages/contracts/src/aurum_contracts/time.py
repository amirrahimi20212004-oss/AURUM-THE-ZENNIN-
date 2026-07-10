"""UTC-only timestamp validation (docs/04 §5; ADR-0007).

Deliberately duplicated from `aurum_core.common.time`, not imported:
this package must not depend on application modules (Sprint 1 Ticket 3's
binding requirement), so it cannot import anything from `aurum_core`,
even a small shared helper. The logic is trivial (~10 lines) and stable;
if it ever needs to change, both copies must be updated together.
"""

from datetime import datetime, timedelta

_ZERO_OFFSET = timedelta(0)


def require_utc(value: datetime, *, field_name: str) -> datetime:
    """Return `value` unchanged if it is a timezone-aware UTC datetime.

    Raises ValueError for naive datetimes and for datetimes carrying any
    timezone other than UTC.
    """
    offset = value.utcoffset()
    if value.tzinfo is None or offset is None:
        raise ValueError(f"{field_name} must be timezone-aware, got a naive datetime")
    if offset != _ZERO_OFFSET:
        raise ValueError(f"{field_name} must be UTC, got offset {offset}")
    return value
