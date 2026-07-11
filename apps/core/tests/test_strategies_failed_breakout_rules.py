"""DOC-24 §5 reference-level, sweep, rejection, retest, and trigger rule
tests (Milestone 6). Pure functions over hand-verified synthetic candle
series — no database required. See module docstring in
`strategies/failed_breakout/rules.py` for why these are computed
directly over `CandleLike` sequences rather than through the Feature
Engine.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TypedDict

from aurum_core.strategies.failed_breakout.rules import (
    evaluate_sweep_cycle,
    find_confirmed_swing_highs,
    find_confirmed_swing_lows,
    previous_day_level,
    prior_swing_level,
    select_active_level,
    session_level,
)
from support.trend_pullback_fixtures import FakeCandle, build_candle_series

_START = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
_STEP = timedelta(minutes=5)

# Hand-verified short setup: swing high R (idx1, high=1900) confirmed by
# idx2; sweep begins idx3 (high=1903), extends to idx4 (high=1904),
# rejects at idx5 (close=1899, <= R); retest at idx7 (low=1899 <= R +
# retest_proximity); trigger at idx8 (close=1897 < idx7.low and < R).
_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1895", "1896", "1894", "1895"),  # idx0
    ("1897", "1900", "1896", "1898"),  # idx1 (R, swing high)
    ("1898", "1899", "1897", "1898"),  # idx2 (confirms idx1)
    ("1899", "1904", "1898", "1902"),  # idx3 (sweep begins, high ties idx4)
    ("1902", "1904", "1900", "1901"),  # idx4 (sweep extends, X=1904, ties idx3)
    ("1901", "1902", "1898", "1899"),  # idx5 (rejection, close<=R)
    ("1899", "1903", "1902", "1900"),  # idx6 (not yet a retest, high ties idx7)
    ("1900", "1903", "1899", "1899"),  # idx7 (retest, low<=R+proximity, ties idx6)
    ("1899", "1899", "1896", "1897"),  # idx8 (trigger, close<low7 and <R)
]
"""Every OHLC value above was chosen so that candle `idx1` is the *only*
confirmed swing high (k=1) in the series: idx3/idx4 tie at high=1904 and
idx6/idx7 tie at high=1903 — DOC-14/DOC-24 §5.1's "any tie disqualifies"
rule means neither member of either pair can itself become a competing,
more-recently-established level that would supersede idx1 (§5.2)."""

_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1905", "1906", "1904", "1905"),  # idx0
    ("1903", "1904", "1900", "1902"),  # idx1 (R, swing low)
    ("1902", "1903", "1901", "1902"),  # idx2 (confirms idx1)
    ("1901", "1902", "1896", "1898"),  # idx3 (sweep begins, low ties idx4)
    ("1899", "1900", "1896", "1899"),  # idx4 (sweep extends, X=1896, ties idx3)
    ("1898", "1902", "1899", "1901"),  # idx5 (rejection, close>=R)
    ("1898", "1898", "1897", "1898"),  # idx6 (not yet a retest, low ties idx7)
    ("1897", "1900", "1897", "1900"),  # idx7 (retest, high>=R-proximity, ties idx6)
    ("1901", "1904", "1901", "1903"),  # idx8 (trigger, close>high7 and >R)
]


class _SweepCycleParams(TypedDict):
    k: int
    level_lookback: int
    min_sweep_atr: Decimal
    max_sweep_atr: Decimal
    sweep_timeout: int
    retest_window: int
    retest_proximity_atr: Decimal
    trigger_expiry: int
    atr: Decimal


_DEFAULTS: _SweepCycleParams = {
    "k": 1,
    "level_lookback": 9,
    "min_sweep_atr": Decimal("0.15"),
    "max_sweep_atr": Decimal("1.5"),
    "sweep_timeout": 6,
    "retest_window": 12,
    "retest_proximity_atr": Decimal("0.20"),
    "trigger_expiry": 6,
    "atr": Decimal("5"),
}


def _candles(
    ohlc: list[tuple[str, str, str, str]], *, id_prefix: str = "c"
) -> tuple[FakeCandle, ...]:
    return build_candle_series(
        ohlc,
        instrument="XAU/USD",
        timeframe="5m",
        start=_START,
        step=_STEP,
        id_prefix=id_prefix,
    )


def test_find_confirmed_swing_highs_and_lows() -> None:
    highs = find_confirmed_swing_highs(_candles(_SHORT_OHLC), k=1)
    assert any(p.index == 1 and p.price == Decimal("1900") for p in highs)
    lows = find_confirmed_swing_lows(_candles(_LONG_OHLC), k=1)
    assert any(p.index == 1 and p.price == Decimal("1900") for p in lows)


def test_previous_day_level_short_uses_previous_utc_calendar_day() -> None:
    prev_day_candles = build_candle_series(
        [
            ("1900", "1902", "1899", "1901"),
            ("1901", "1955", "1900", "1954"),
            ("1954", "1954", "1950", "1951"),
        ],
        instrument="XAU/USD",
        timeframe="5m",
        start=datetime(2026, 1, 5, 10, 0, tzinfo=UTC),
        step=_STEP,
        id_prefix="p",
    )
    current_candles = build_candle_series(
        [("1951", "1952", "1949", "1950")],
        instrument="XAU/USD",
        timeframe="5m",
        start=datetime(2026, 1, 6, 1, 0, tzinfo=UTC),
        step=_STEP,
        id_prefix="cur",
    )
    candles = prev_day_candles + current_candles
    level = previous_day_level(
        candles, evaluation_time=candles[-1].close_time, direction="short"
    )
    assert level is not None
    assert level.kind == "previous_day"
    assert level.value == Decimal("1955")
    assert level.source_candle_id == "p-1"
    assert level.established_index == 2


def test_session_level_short_uses_most_recently_completed_session() -> None:
    # New York's session (13:00-22:00 UTC on 2026-01-06) closes later
    # than London's own same-day session (08:00-16:30) — session_level
    # must pick NY's, not London's.
    session_candles = build_candle_series(
        [
            ("1900", "1902", "1899", "1901"),
            ("1901", "1950", "1900", "1949"),
            ("1949", "1949", "1945", "1946"),
        ],
        instrument="XAU/USD",
        timeframe="5m",
        start=datetime(2026, 1, 6, 13, 0, tzinfo=UTC),
        step=_STEP,
        id_prefix="s",
    )
    current_candles = build_candle_series(
        [("1946", "1947", "1944", "1945")],
        instrument="XAU/USD",
        timeframe="5m",
        start=datetime(2026, 1, 6, 22, 0, tzinfo=UTC),
        step=_STEP,
        id_prefix="cur",
    )
    candles = session_candles + current_candles
    level = session_level(
        candles, evaluation_time=candles[-1].close_time, direction="short"
    )
    assert level is not None
    assert level.kind == "session"
    assert level.value == Decimal("1950")
    assert level.source_candle_id == "s-1"
    assert level.established_index == 2


def test_prior_swing_level_short_picks_most_recent_confirmed_high() -> None:
    level = prior_swing_level(
        _candles(_SHORT_OHLC), direction="short", k=1, level_lookback=9
    )
    assert level is not None
    assert level.kind == "prior_swing"
    assert level.value == Decimal("1900")
    assert level.established_index == 2  # swing index 1 + k(1)


def test_select_active_level_short_finds_prior_swing() -> None:
    level = select_active_level(
        _candles(_SHORT_OHLC),
        evaluation_time=_candles(_SHORT_OHLC)[-1].close_time,
        direction="short",
        k=1,
        level_lookback=9,
    )
    assert level is not None
    assert level.value == Decimal("1900")


def test_evaluate_sweep_cycle_short_triggers() -> None:
    outcome = evaluate_sweep_cycle(
        _candles(_SHORT_OHLC), direction="short", **_DEFAULTS
    )
    assert outcome.state == "triggered"
    assert outcome.reason_codes == ("TR-01",)
    assert outcome.level is not None
    assert outcome.level.value == Decimal("1900")
    assert outcome.sweep_extreme == Decimal("1904")
    assert outcome.rejection_candle_id == "c-5"
    assert outcome.retest_candle_id == "c-7"
    assert outcome.trigger_candle_id == "c-8"


def test_evaluate_sweep_cycle_long_triggers() -> None:
    outcome = evaluate_sweep_cycle(_candles(_LONG_OHLC), direction="long", **_DEFAULTS)
    assert outcome.state == "triggered"
    assert outcome.level is not None
    assert outcome.level.value == Decimal("1900")
    assert outcome.sweep_extreme == Decimal("1896")


def test_evaluate_sweep_cycle_no_level_when_nothing_confirmed() -> None:
    flat_ohlc = [("1900", "1901", "1899", "1900") for _ in range(9)]
    outcome = evaluate_sweep_cycle(_candles(flat_ohlc), direction="short", **_DEFAULTS)
    assert outcome.state == "no_level"
    assert outcome.reason_codes == ("C-02", "NO_ELIGIBLE_REFERENCE_LEVEL")


def test_evaluate_sweep_cycle_no_sweep_when_level_never_swept() -> None:
    ohlc = [
        *_SHORT_OHLC[:3],
        ("1898", "1899", "1897", "1898"),  # never exceeds R=1900
        ("1897", "1898", "1896", "1897"),
    ]
    outcome = evaluate_sweep_cycle(_candles(ohlc), direction="short", **_DEFAULTS)
    assert outcome.state == "no_sweep"
    assert outcome.reason_codes == ("C-02", "NO_SWEEP_DETECTED")


def test_evaluate_sweep_cycle_sweep_too_shallow() -> None:
    shallow: _SweepCycleParams = {
        **_DEFAULTS,
        "min_sweep_atr": Decimal("2.0"),
    }  # 2*5=10 > excursion(4)
    outcome = evaluate_sweep_cycle(_candles(_SHORT_OHLC), direction="short", **shallow)
    assert outcome.state == "sweep_too_shallow"
    assert outcome.reason_codes == ("C-02", "SWEEP_TOO_SHALLOW")


def test_evaluate_sweep_cycle_sweep_too_deep() -> None:
    strict: _SweepCycleParams = {
        **_DEFAULTS,
        "max_sweep_atr": Decimal("0.5"),
    }  # 0.5*5=2.5 < excursion(4)
    outcome = evaluate_sweep_cycle(_candles(_SHORT_OHLC), direction="short", **strict)
    assert outcome.state == "sweep_too_deep"
    assert outcome.reason_codes == ("C-02", "SWEEP_TOO_DEEP")


def test_evaluate_sweep_cycle_accepted_no_rejection() -> None:
    # Never closes back inside R=1900 within sweep_timeout.
    ohlc = [
        *_SHORT_OHLC[:3],
        ("1899", "1903", "1898", "1902"),  # idx3 sweep begins, closes above R
        ("1902", "1904", "1901", "1903"),  # idx4 still above R
        ("1903", "1905", "1902", "1904"),  # idx5 still above R
        ("1904", "1906", "1903", "1905"),  # idx6 still above R
        ("1905", "1907", "1904", "1906"),  # idx7 still above R
        ("1906", "1908", "1905", "1907"),  # idx8 sweep_timeout(6) elapsed, still above
    ]
    outcome = evaluate_sweep_cycle(_candles(ohlc), direction="short", **_DEFAULTS)
    assert outcome.state == "sweep_accepted"
    assert outcome.reason_codes == ("C-02", "SWEEP_ACCEPTED_NO_REJECTION")


def test_evaluate_sweep_cycle_retest_not_reached() -> None:
    tight_retest: _SweepCycleParams = {**_DEFAULTS, "retest_window": 1}
    outcome = evaluate_sweep_cycle(
        _candles(_SHORT_OHLC), direction="short", **tight_retest
    )
    assert outcome.state == "retest_not_reached"
    assert outcome.reason_codes == ("I-04", "RETEST_NOT_REACHED")


def test_evaluate_sweep_cycle_invalidated_rebreak_after_rejection() -> None:
    ohlc = [
        *_SHORT_OHLC[:6],  # through rejection at idx5
        ("1899", "1905", "1898", "1904"),  # idx6 rebreaks X=1904 (high=1905>1904)
    ]
    outcome = evaluate_sweep_cycle(_candles(ohlc), direction="short", **_DEFAULTS)
    assert outcome.state == "invalidated_rebreak"
    assert outcome.reason_codes == ("I-01", "INVALIDATED_REBREAK")


def test_evaluate_sweep_cycle_trigger_expired() -> None:
    # 7 trailing non-triggering candles push the total series to 15
    # candles; the default `level_lookback` (9) would otherwise age R's
    # own establishing index (2) out of D-03's own lookback window
    # before expiry can be observed — widen just this test's
    # `level_lookback` so the only thing under test (trigger expiry) is
    # what actually fires (identical fix shape to Milestone 5's own
    # `leg_lookback`-staleness test).
    non_triggering_tail = [("1899", "1900", "1898", "1899.5")] * 7
    ohlc = [*_SHORT_OHLC[:8], *non_triggering_tail]
    params: _SweepCycleParams = {**_DEFAULTS, "level_lookback": 20}
    outcome = evaluate_sweep_cycle(_candles(ohlc), direction="short", **params)
    assert outcome.state == "trigger_expired"
    assert outcome.reason_codes == ("I-05", "TRIGGER_EXPIRED")


def test_evaluate_sweep_cycle_awaiting_trigger_before_expiry() -> None:
    ohlc = [*_SHORT_OHLC[:8], ("1899", "1900", "1898", "1899.5")]
    outcome = evaluate_sweep_cycle(_candles(ohlc), direction="short", **_DEFAULTS)
    assert outcome.state == "awaiting_trigger"
    assert outcome.reason_codes == ("C-04", "AWAITING_TRIGGER")
