"""Mechanical session/time windows (docs/07-sessions-and-time.md).

Every window is computed from local civil time via the IANA tz database
(`zoneinfo`, stdlib) for the specific calendar date in question — never
a fixed-UTC or fixed-offset constant (docs/07 §4-§8's normative rule).
This is what makes DST transitions (including the annual UK/US
divergence windows) correct automatically, with no special-case code.

Contains **zero trading-edge claims** (docs/07 §0): this module answers
"what time is it, session-wise," never "does this session matter."
"""

from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from aurum_core.common.time import require_utc

LONDON_TZ = ZoneInfo("Europe/London")
NEW_YORK_TZ = ZoneInfo("America/New_York")

LONDON_SESSION = (time(8, 0), time(16, 30))
NEW_YORK_SESSION = (time(8, 0), time(17, 0))
ASIAN_SESSION = (time(0, 0), time(8, 0))
"""docs/07 §7: anchored to the Europe/London local clock, per docs/16
§4's own framing."""

DAILY_CANDLE_BOUNDARY_LOCAL_TIME = time(17, 0)
"""docs/07 §9: daily candles close at 17:00 America/New_York local time
— Aurum's own internal convention, pending vendor reconciliation
(docs/06 §8)."""

SessionId = str  # "london", "new_york", "london_ny_overlap", "asia", "none"


def _window_for_local_date(
    local_date: date, start: time, end: time, tz: ZoneInfo
) -> tuple[datetime, datetime]:
    start_local = datetime.combine(local_date, start, tzinfo=tz)
    end_local = datetime.combine(local_date, end, tzinfo=tz)
    return start_local.astimezone(UTC), end_local.astimezone(UTC)


def london_session_window_utc(instant: datetime) -> tuple[datetime, datetime]:
    """The `Europe/London`-local-date London session window (docs/07
    §4) containing `instant`, as UTC instants."""
    require_utc(instant, field_name="instant")
    local_date = instant.astimezone(LONDON_TZ).date()
    return _window_for_local_date(local_date, *LONDON_SESSION, LONDON_TZ)


def new_york_session_window_utc(instant: datetime) -> tuple[datetime, datetime]:
    """The `America/New_York`-local-date New York session window
    (docs/07 §5) containing `instant`, as UTC instants."""
    require_utc(instant, field_name="instant")
    local_date = instant.astimezone(NEW_YORK_TZ).date()
    return _window_for_local_date(local_date, *NEW_YORK_SESSION, NEW_YORK_TZ)


def asian_session_window_utc(instant: datetime) -> tuple[datetime, datetime]:
    """The Europe/London-anchored Asian session window (docs/07 §7)
    containing `instant`, as UTC instants."""
    require_utc(instant, field_name="instant")
    local_date = instant.astimezone(LONDON_TZ).date()
    return _window_for_local_date(local_date, *ASIAN_SESSION, LONDON_TZ)


def overlap_window_utc(instant: datetime) -> tuple[datetime, datetime] | None:
    """The London/New York overlap window (docs/07 §6): the literal
    intersection of the two sessions' UTC windows for `instant`'s date —
    never a separately hand-maintained constant (exactly where a
    constant would silently be wrong across the UK/US DST divergence
    weeks, docs/07 §8)."""
    london_start, london_end = london_session_window_utc(instant)
    ny_start, ny_end = new_york_session_window_utc(instant)
    start = max(london_start, ny_start)
    end = min(london_end, ny_end)
    if start >= end:
        return None
    return start, end


def classify_session(instant: datetime) -> SessionId:
    """Mechanical session classification (docs/07 §4-§7) — descriptive
    time-context only, no tradeability implication (docs/07 §0)."""
    require_utc(instant, field_name="instant")
    overlap = overlap_window_utc(instant)
    if overlap is not None and overlap[0] <= instant < overlap[1]:
        return "london_ny_overlap"
    london_start, london_end = london_session_window_utc(instant)
    if london_start <= instant < london_end:
        return "london"
    ny_start, ny_end = new_york_session_window_utc(instant)
    if ny_start <= instant < ny_end:
        return "new_york"
    asia_start, asia_end = asian_session_window_utc(instant)
    if asia_start <= instant < asia_end:
        return "asia"
    return "none"


def is_weekend_closure(instant: datetime) -> bool:
    """docs/07 §2/§3: `[Friday 22:00 UTC, Sunday 22:00 UTC)` is expected
    closure — a fixed-UTC weekly boundary by deliberate design (not
    DST-sensitive; docs/07 §2 explains why)."""
    require_utc(instant, field_name="instant")
    weekday = instant.weekday()  # Monday=0 ... Sunday=6
    if weekday == 4:  # Friday
        return instant.hour >= 22
    if weekday == 5:  # Saturday
        return True
    if weekday == 6:  # Sunday
        return instant.hour < 22
    return False


def daily_candle_boundary_utc(local_date: date) -> datetime:
    """docs/07 §9: the UTC instant `local_date`'s daily candle closes at
    (17:00 America/New_York local time, DST-aware)."""
    local = datetime.combine(
        local_date, DAILY_CANDLE_BOUNDARY_LOCAL_TIME, tzinfo=NEW_YORK_TZ
    )
    return local.astimezone(UTC)


def week_open_utc(reference: datetime) -> datetime:
    """docs/07 §2: the most recent Sunday 22:00 UTC at or before
    `reference`."""
    require_utc(reference, field_name="reference")
    days_since_sunday = (
        reference.weekday() + 1
    ) % 7  # Monday=0 -> 1, ..., Sunday=6 -> 0
    candidate = reference.replace(
        hour=22, minute=0, second=0, microsecond=0
    ) - timedelta(days=days_since_sunday)
    if candidate > reference:
        candidate -= timedelta(days=7)
    return candidate


MajorSessionKind = Literal["london", "new_york"]


def _most_recent_session_open(
    evaluation_time: datetime, *, tz: ZoneInfo, session_start: time
) -> datetime:
    """The most recent instant at or before `evaluation_time` at which a
    session starting at `session_start` local civil time in `tz` opened —
    today's local-calendar occurrence if it has already started
    (regardless of whether it has *closed* yet), else the most recent
    prior local-calendar day's.

    **Bug fixed by this milestone (66), found via its own DST-transition
    test suite**: "yesterday" must be computed as the local calendar's
    own previous date (`date - timedelta(days=1)`, pure date arithmetic,
    never timezone-dependent), never by subtracting a fixed 24-hour UTC
    duration and re-deriving the local date from that. A fixed UTC
    subtraction can straddle a DST transition and land on the *wrong*
    local calendar date — up to a full extra day stale — silently
    returning an incorrect session-open instant for a real window of
    evaluation instants near every spring-forward transition. This
    function's original form (moved here unchanged from `strategies.
    opening_drive.rules` when this milestone promoted it) carried exactly
    that flaw; see `test_intelligence_sessions_opening_drive_dst.py` for
    the regression coverage."""
    local_date = evaluation_time.astimezone(tz).date()
    start = datetime.combine(local_date, session_start, tzinfo=tz).astimezone(UTC)
    if start <= evaluation_time:
        return start
    previous_date = local_date - timedelta(days=1)
    return datetime.combine(previous_date, session_start, tzinfo=tz).astimezone(UTC)


def opening_drive_active_session_utc(
    evaluation_time: datetime,
) -> tuple[MajorSessionKind, datetime]:
    """docs/07 §16 (formalizing docs/25 §5.1 OW-01): Opening Drive's own
    session-selection rule — whichever of London (§4) / New York (§5)
    most recently opened at or before `evaluation_time`, treated as
    mutually exclusive (never concurrent candidates). Pure composition
    of the already-approved `london_session_window_utc`/
    `new_york_session_window_utc` — no new DST logic is introduced here.
    Ties (both opening at the identical instant — not reachable under
    §4/§5's real session hours, kept only for totality) are broken by a
    fixed, documented, arbitrary priority: London wins, the same
    tie-break convention `docs/24` §5.2 already establishes for its own
    level-kind tie-break.

    **Mechanical only** (docs/07 §0): this function answers *which
    session is currently the candidate*, never *whether that session's
    open shows real predictive drift* — that empirical question is
    Opening Drive's own, still-unresolved research half (docs/07 §16;
    `docs/25` §13), unaffected by this function's existence.
    """
    require_utc(evaluation_time, field_name="evaluation_time")
    london_open = _most_recent_session_open(
        evaluation_time, tz=LONDON_TZ, session_start=LONDON_SESSION[0]
    )
    ny_open = _most_recent_session_open(
        evaluation_time, tz=NEW_YORK_TZ, session_start=NEW_YORK_SESSION[0]
    )
    if ny_open > london_open:
        return "new_york", ny_open
    return "london", london_open
