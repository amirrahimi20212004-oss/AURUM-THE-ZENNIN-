"""Session calendars — venue daily closure and venue weekly reopen
(docs/07 §3a, Milestone 73).

A session calendar declares, for one venue family, the mechanical facts
that make "expected slot" mean something narrower than "every interval,
continuously": a recurring daily closure, and a weekly reopen anchored to
local civil time rather than docs/07 §2's fixed-UTC boundary.

**Opt-in by construction.** Only an instrument whose metadata declares a
`session_calendar_ref` resolves one. Everything else keeps docs/07 §2's
fixed-UTC default byte-identically — the conservative behaviour that has
always applied, and the reason adding a calendar can never widen what
counts as `verified` for an instrument that has not declared one.

Every window is resolved through the IANA tz database for the specific
evaluation date (docs/07 §8: "never a fixed-UTC or fixed-offset
constant"), so DST transitions are correct as a *consequence* of the
representation rather than through any special-case branch.
"""

from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionCalendar:
    """One venue family's declared mechanical schedule (docs/07 §3a).

    `daily_closure_start`/`daily_closure_end` and `weekly_reopen` are all
    *local civil times* in `anchor_timezone`, never UTC instants.
    """

    ref: str
    anchor_timezone: str
    daily_closure_start: time
    daily_closure_end: time
    weekly_reopen: time
    basis: str

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.anchor_timezone)


CME_METALS_V1 = SessionCalendar(
    ref="cme-metals-v1",
    anchor_timezone="America/New_York",
    daily_closure_start=time(17, 0),
    daily_closure_end=time(18, 0),
    weekly_reopen=time(18, 0),
    basis=(
        "DOC-16 §1/§4 tier [F] (CME Globex ~23h/day, maintenance pause "
        "17:00-18:00 New York); vendor-confirmed DOC-06 §16 (five sampled "
        "dates 2022-01 -> 2026-07, each returning exactly 23 1h candles)"
    ),
)

_SESSION_CALENDARS: dict[str, SessionCalendar] = {
    CME_METALS_V1.ref: CME_METALS_V1,
}


def get_session_calendar(ref: str | None) -> SessionCalendar | None:
    """Resolve a declared `session_calendar_ref`. `None` in -> `None`
    out: an instrument that declares no calendar keeps docs/07 §2's
    fixed-UTC default. An *unrecognised* ref also resolves to `None`
    rather than raising — the fail-closed direction, since the effect is
    that more gaps stay `UNEXPLAINED_GAP`, never fewer."""
    if ref is None:
        return None
    return _SESSION_CALENDARS.get(ref)


def is_within_daily_closure(
    calendar: SessionCalendar, *, slot: datetime, duration: timedelta
) -> bool:
    """True iff the slot's whole interval `(slot - duration, slot]` lies
    inside the calendar's daily closure window.

    docs/07 §12(2)'s "falls entirely within" is normative here, not
    decorative: testing only the `close_time` instant excludes the candle
    closing *at* the window's start (which is present in real data) while
    leaving the genuinely absent one flagged — measured to reduce
    XAU/USD's 1h unexplained gaps from 15 to 14 instead of to 6.

    Sunday is excluded: the venue is reopening that evening, so its
    pre-reopen closure is `is_before_weekly_reopen`'s concern, not a
    recurring intraday pause.
    """
    local_end = slot.astimezone(calendar.tz)
    local_start = (slot - duration).astimezone(calendar.tz)
    if local_end.weekday() > 4:  # Saturday/Sunday
        return False
    if local_start.date() != local_end.date():
        return False
    return (
        local_start.time() >= calendar.daily_closure_start
        and local_end.time() <= calendar.daily_closure_end
    )


def is_within_weekly_closure(
    calendar: SessionCalendar, *, slot: datetime, duration: timedelta
) -> bool:
    """True iff the slot falls in the venue's weekend closure, evaluated
    **entirely in the anchor timezone**: shut from Friday's daily-closure
    start until Sunday's reopen.

    This is the calendar-scoped correction to docs/07 §2's fixed
    `22:00 UTC` boundary (see §2's Milestone 73 materiality amendment).
    The fixed rule treats the slot covering `21:00-22:00 UTC` on Sunday
    as tradeable, but under EDT that is `17:00-18:00` New York — still
    shut. One slot per Sunday, and one unexplained slot marks a whole
    region `bad`, which is what halved the largest contiguous verifiable
    XAU/USD region from 14.17 days to 7.00.

    **The whole test must live in local time.** Mixing a UTC weekday
    check with a local-time one silently drops the Sunday 00:00-04:00 UTC
    slots, which are *Saturday* evening in New York — a real bug caught
    by running this against the live corpus, where it left 12 unexplained
    1h gaps instead of the predicted 4.
    """
    local_end = slot.astimezone(calendar.tz)
    local_start = (slot - duration).astimezone(calendar.tz)
    weekday = local_end.weekday()
    if weekday == 4:  # Friday — the daily pause becomes the weekend
        return local_start.time() >= calendar.daily_closure_start
    if weekday == 5:  # Saturday
        return True
    if weekday == 6:  # Sunday, up to and including the reopen instant
        return local_end.time() <= calendar.weekly_reopen
    return False
