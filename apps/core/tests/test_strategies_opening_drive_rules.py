"""DOC-25 §5 session-selection, opening-range, drive-direction, and
trigger rule tests (Milestone 8). Pure functions over hand-verified
synthetic candle series — no database required. See module docstring in
`strategies/opening_drive/rules.py` for why these are computed directly
over `CandleLike` sequences rather than through the Feature Engine.

January 2026 dates are used throughout so both UK (GMT) and US (EST) are
on standard time — London opens 08:00 UTC, New York opens 13:00 UTC,
avoiding any DST-transition complexity in these fixtures (docs/07 §8's
DST property tests own that concern separately).
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TypedDict

from aurum_core.strategies.opening_drive.rules import (
    OpeningDriveCycleOutcome,
    evaluate_opening_drive_cycle,
    select_active_session,
)
from support.trend_pullback_fixtures import FakeCandle, build_candle_series

_STEP = timedelta(minutes=5)
_LONDON_OPEN = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
_NEW_YORK_OPEN = datetime(2026, 1, 5, 13, 0, tzinfo=UTC)

# Hand-verified long drive: window (idx0-2) closes up 3 from its own
# open (>= 0.15*5=0.75 threshold); OR.high=1904, OR.low=1899. idx3 stays
# inside the range (no trigger, no invalidation); idx4 triggers
# (close=1905 > OR.high).
_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1900", "1902", "1899", "1901"),  # idx0 (window start, open=1900)
    ("1901", "1903", "1900", "1902"),  # idx1
    (
        "1902",
        "1904",
        "1901",
        "1903",
    ),  # idx2 (window end, close=1903; OR.high=1904, OR.low=1899)
    ("1902", "1903", "1900", "1902"),  # idx3 (inside range, awaiting)
    ("1903", "1906", "1902", "1905"),  # idx4 (trigger, close=1905 > 1904)
]

# Hand-verified short drive: window closes down 4 from its own open
# (<= -0.75 threshold); OR.high=1904, OR.low=1898. idx3 stays inside the
# range; idx4 triggers (close=1897 < OR.low).
_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1903", "1904", "1902", "1902"),  # idx0 (window start, open=1903)
    ("1902", "1903", "1900", "1901"),  # idx1
    (
        "1901",
        "1902",
        "1898",
        "1899",
    ),  # idx2 (window end, close=1899; OR.high=1904, OR.low=1898)
    ("1899", "1901", "1898", "1900"),  # idx3 (inside range, awaiting)
    ("1900", "1901", "1896", "1897"),  # idx4 (trigger, close=1897 < 1898)
]


class _CycleParams(TypedDict):
    opening_window_candles: int
    min_drive_atr: Decimal
    trigger_window: int
    atr: Decimal


_DEFAULTS: _CycleParams = {
    "opening_window_candles": 3,
    "min_drive_atr": Decimal("0.15"),
    "trigger_window": 6,
    "atr": Decimal("5"),
}


def _candles(
    ohlc: list[tuple[str, str, str, str]], *, start: datetime = _LONDON_OPEN
) -> tuple[FakeCandle, ...]:
    return build_candle_series(
        ohlc,
        instrument="XAU/USD",
        timeframe="5m",
        start=start,
        step=_STEP,
        id_prefix="c",
    )


def _evaluation_time_for(
    ohlc: list[tuple[str, str, str, str]], *, start: datetime = _LONDON_OPEN
) -> datetime:
    return start + _STEP * len(ohlc)


def test_select_active_session_picks_london_before_ny_opens() -> None:
    kind, opened_at = select_active_session(datetime(2026, 1, 5, 9, 0, tzinfo=UTC))
    assert kind == "london"
    assert opened_at == _LONDON_OPEN


def test_select_active_session_picks_new_york_once_it_opens() -> None:
    kind, opened_at = select_active_session(datetime(2026, 1, 5, 14, 0, tzinfo=UTC))
    assert kind == "new_york"
    assert opened_at == _NEW_YORK_OPEN


def test_select_active_session_falls_back_to_yesterday_before_todays_london_open() -> (
    None
):
    # Before today's London open (08:00), the most recent open is
    # yesterday's New York open (13:00 the previous day) -- later than
    # yesterday's London open (08:00 the previous day).
    kind, opened_at = select_active_session(datetime(2026, 1, 5, 3, 0, tzinfo=UTC))
    assert kind == "new_york"
    assert opened_at == datetime(2026, 1, 4, 13, 0, tzinfo=UTC)


def test_evaluate_opening_drive_cycle_window_forming_with_too_few_candles() -> None:
    ohlc = _LONG_OHLC[:2]  # only 2 of 3 opening_window_candles
    outcome = evaluate_opening_drive_cycle(
        _candles(ohlc),
        evaluation_time=_evaluation_time_for(ohlc),
        **_DEFAULTS,
    )
    assert outcome.state == "window_forming"
    assert outcome.reason_codes == ("C-02", "OPENING_WINDOW_NOT_FORMED")
    assert outcome.direction is None


def test_evaluate_opening_drive_cycle_drive_too_shallow() -> None:
    flat_ohlc = [("1900", "1901", "1899", "1900") for _ in range(3)]
    outcome = evaluate_opening_drive_cycle(
        _candles(flat_ohlc),
        evaluation_time=_evaluation_time_for(flat_ohlc),
        **_DEFAULTS,
    )
    assert outcome.state == "drive_too_shallow"
    assert outcome.reason_codes == ("C-03", "DRIVE_TOO_SHALLOW")
    assert outcome.direction is None


def test_evaluate_opening_drive_cycle_long_triggers() -> None:
    outcome = evaluate_opening_drive_cycle(
        _candles(_LONG_OHLC),
        evaluation_time=_evaluation_time_for(_LONG_OHLC),
        **_DEFAULTS,
    )
    assert outcome.state == "triggered"
    assert outcome.reason_codes == ("TR-01",)
    assert outcome.direction == "long"
    assert outcome.opening_range_high == Decimal("1904")
    assert outcome.opening_range_low == Decimal("1899")
    assert outcome.window_start_candle_id == "c-0"
    assert outcome.window_end_candle_id == "c-2"
    assert outcome.trigger_candle_id == "c-4"


def test_evaluate_opening_drive_cycle_short_triggers() -> None:
    outcome = evaluate_opening_drive_cycle(
        _candles(_SHORT_OHLC),
        evaluation_time=_evaluation_time_for(_SHORT_OHLC),
        **_DEFAULTS,
    )
    assert outcome.state == "triggered"
    assert outcome.direction == "short"
    assert outcome.opening_range_high == Decimal("1904")
    assert outcome.opening_range_low == Decimal("1898")
    assert outcome.trigger_candle_id == "c-4"


def test_evaluate_opening_drive_cycle_awaiting_trigger_before_expiry() -> None:
    ohlc = _LONG_OHLC[:4]  # through idx3, no trigger yet
    outcome = evaluate_opening_drive_cycle(
        _candles(ohlc),
        evaluation_time=_evaluation_time_for(ohlc),
        **_DEFAULTS,
    )
    assert outcome.state == "awaiting_trigger"
    assert outcome.reason_codes == ("C-04", "AWAITING_TRIGGER")
    assert outcome.direction == "long"


def test_evaluate_opening_drive_cycle_invalidated_rebreak() -> None:
    ohlc = [
        *_LONG_OHLC[:3],  # window forms, OR.low=1899
        ("1902", "1903", "1897", "1898"),  # idx3 closes below OR.low (1898 < 1899)
    ]
    outcome = evaluate_opening_drive_cycle(
        _candles(ohlc),
        evaluation_time=_evaluation_time_for(ohlc),
        **_DEFAULTS,
    )
    assert outcome.state == "invalidated_rebreak"
    assert outcome.reason_codes == ("I-01", "INVALIDATED_OPENING_RANGE_REBREAK")
    assert outcome.direction == "long"


def test_evaluate_opening_drive_cycle_trigger_expired() -> None:
    tight_trigger_window: _CycleParams = {**_DEFAULTS, "trigger_window": 1}
    # Two non-triggering candles after the window close (idx3, idx4),
    # both staying inside [OR.low, OR.high] -- trigger_window=1 means
    # the deadline (window_end_index + 1) has already passed by idx4.
    ohlc = [
        *_LONG_OHLC[:3],
        ("1902", "1903", "1900", "1902"),
        ("1902", "1903", "1900", "1902"),
    ]
    outcome = evaluate_opening_drive_cycle(
        _candles(ohlc),
        evaluation_time=_evaluation_time_for(ohlc),
        **tight_trigger_window,
    )
    assert outcome.state == "trigger_expired"
    assert outcome.reason_codes == ("I-03", "TRIGGER_EXPIRED")
    assert outcome.direction == "long"


def test_evaluate_opening_drive_cycle_is_deterministic_across_calls() -> None:
    def _evaluate() -> OpeningDriveCycleOutcome:
        return evaluate_opening_drive_cycle(
            _candles(_LONG_OHLC),
            evaluation_time=_evaluation_time_for(_LONG_OHLC),
            **_DEFAULTS,
        )

    assert _evaluate() == _evaluate()
