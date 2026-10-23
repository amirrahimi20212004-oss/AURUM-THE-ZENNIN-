"""C3 adapter and execution-model acceptance gates (owner decision B).

Every gate runs on fixtures or synthetic bars. No historical outcome is
computed anywhere in this file.

Gate 1  canonical fixtures reproduced through the in-memory views, and the
        canonical `FeatureEngine.evaluate` (storage stubbed) agrees with
        the adapter's feature vector.
Gate 2  replay parity: NOT AVAILABLE here (no Postgres/TimescaleDB); the
        adapter declares itself provisional. Asserted, not hidden.
Gate 3  future-data corruption leaves every earlier decision unchanged.
Gate 4  no input served after the decision time.
Gate 5  time exits and mask boundaries across UK and US DST transitions.
Gate 6  conservative fills; no INTRADAY position crosses 17:00 ET or the
        mask, even across data gaps.
Gate 7  deterministic repeated execution.
"""

from __future__ import annotations

import contextlib
import random
import sys
from collections.abc import Iterator, Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from aurum_contracts import (
    DecimalValue,
    FeatureId,
    FeatureValueEntry,
    FeatureVector,
    Price,
)

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import c3_adapter as ad  # type: ignore[import-not-found]
import c3_exec as ex  # type: ignore[import-not-found]
import c3_guard  # type: ignore[import-not-found]

from aurum_core.intelligence import engine as fe
from aurum_core.marketdata.market_view import ServedCandle
from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from support.trend_pullback_fixtures import FakeFeatureView, FakeMarketView
from test_strategies_failed_breakout_strategy import (
    _INSTRUMENT,
    _LONG_OHLC,
    _SHORT_OHLC,
    _START,
    _STEP,
    _build_context,
    _default_parameters,
    _evaluation_time_for,
    _regime_record,
)

ET = ZoneInfo("America/New_York")
BAR = timedelta(minutes=5)


# ---------------------------------------------------------------- helpers
def _in_memory_context(fake: StrategyContext) -> StrategyContext:
    """The same inputs as a canonical fixture context, served by the adapter's views."""
    assert isinstance(fake.market_view, FakeMarketView)
    assert isinstance(fake.feature_view, FakeFeatureView)
    candles = tuple(
        ServedCandle(**{k: getattr(c, k) for k in ServedCandle.__dataclass_fields__})
        for c in fake.market_view._series["5m"]
    )
    mv = ad.InMemoryMarketView(
        evaluation_time=fake.evaluation_time,
        series={"5m": ad.Series(candles)},
        instrument=fake.instrument,
    )
    entries = tuple(v.entry for v in fake.feature_view._values.values()) or (
        # a vector cannot be empty: an unrelated feature stands in when ATR is absent
        FeatureValueEntry(
            feature_id=FeatureId("rolling_range"),
            definition_version="v1",
            value=DecimalValue.from_str("1"),
            status="OK",
        ),
    )
    vector = FeatureVector(
        instrument=fake.instrument,
        evaluation_time=fake.evaluation_time,
        vector_schema_version=fe.FEATURE_VECTOR_SCHEMA_VERSION,
        entries=entries,
        source_candle_ids=(),
        dataset_versions="fixture",
    )
    fv = ad.InMemoryFeatureView(evaluation_time=fake.evaluation_time, vector=vector)
    return replace(fake, market_view=mv, feature_view=fv)


def _synthetic_series(seed: int, days: int, start: datetime) -> dict[str, ad.Series]:
    """A 5m random walk on the gold trading calendar (closed 17:00-18:00 ET and
    Friday 17:00 -> Sunday 18:00 ET), plus 1h candles aggregated from it."""
    rng = random.Random(seed)
    px, rows5 = 1300.0, []
    t = start
    end = start + timedelta(days=days)
    while t < end:
        lt = t.astimezone(ET)
        closed = (
            lt.hour == 17
            or (lt.weekday() == 4 and lt.hour >= 17)
            or lt.weekday() == 5
            or (lt.weekday() == 6 and lt.hour < 18)
        )
        if not closed:
            o = px
            path = [o + rng.gauss(0, 0.6) for _ in range(4)]
            c = path[-1]
            rows5.append(
                {
                    "ts": t.isoformat(),
                    "open": round(o, 2),
                    "high": round(max(o, *path) + abs(rng.gauss(0, 0.2)), 2),
                    "low": round(min(o, *path) - abs(rng.gauss(0, 0.2)), 2),
                    "close": round(c, 2),
                }
            )
            px = c
        t += BAR
    hourly: dict[datetime, list[dict[str, object]]] = {}
    for r in rows5:
        ts = datetime.fromisoformat(str(r["ts"]))
        hourly.setdefault(ts.replace(minute=0), []).append(r)
    rows1h = [
        {
            "ts": h.isoformat(),
            "open": g[0]["open"],
            "high": max(float(str(x["high"])) for x in g),
            "low": min(float(str(x["low"])) for x in g),
            "close": g[-1]["close"],
        }
        for h, g in sorted(hourly.items())
    ]
    return {
        "5m": ad.Series(ad.vendor_candles(rows5, "XAU/USD", "5m")),
        "1h": ad.Series(ad.vendor_candles(rows1h, "XAU/USD", "1h")),
    }


def _bars(
    start: datetime,
    n: int,
    px: float = 100.0,
    gap_after: dict[int, timedelta] | None = None,
) -> list[ex.Bar]:
    out, t = [], start
    for i in range(n):
        out.append(ex.Bar(t, px, px + 0.1, px - 0.1, px))
        t += BAR + (gap_after or {}).get(i, timedelta(0))
    return out


def _sim(
    bars: list[ex.Bar],
    *,
    direction: int = 1,
    entry: float = 100.0,
    stop: float = 99.0,
    target: float = 101.5,
    idx: int = 0,
    variant: str = "INTRADAY_1655",
    cost: str = "gross",
) -> ex.Fill:
    return ex.simulate(
        direction=direction,
        entry=entry,
        stop=stop,
        target=target,
        t=bars[idx].open_time,
        bars=bars,
        start_idx=idx,
        trace_open_times=[],
        variant=variant,
        cost=ex.COSTS[cost],
    )


def _exec_bars(cs: Sequence[ServedCandle]) -> list[Any]:
    def f(p: Price) -> float:
        return float(p.as_decimal_string())

    return [ex.Bar(c.open_time, f(c.open), f(c.high), f(c.low), f(c.close)) for c in cs]


def _et(y: int, mo: int, d: int, h: int, mi: int) -> datetime:
    return datetime(y, mo, d, h, mi, tzinfo=ET).astimezone(UTC)


# ---------------------------------------------------------------- gate 1
@pytest.mark.parametrize(
    ("ohlc", "regime", "atr", "overrides", "expect"),
    [
        (_SHORT_OHLC, "balanced_range", Decimal("5"), {}, "short"),
        (_LONG_OHLC, "compression", Decimal("5"), {}, "long"),
        (_SHORT_OHLC, "bull_trend", Decimal("5"), {}, ("R-01", "REGIME_INCOMPATIBLE")),
        (_SHORT_OHLC, None, Decimal("5"), {}, ("R-01", "REGIME_UNAVAILABLE")),
        (_SHORT_OHLC, "balanced_range", None, {}, ("C-06", "ATR_UNAVAILABLE")),
        (
            _SHORT_OHLC,
            "balanced_range",
            Decimal("5"),
            {"FP-1208": "100"},
            ("C-05", "ATR_BELOW_FLOOR"),
        ),
        (
            [("1900", "1901", "1899", "1900")] * 9,
            "balanced_range",
            Decimal("5"),
            {},
            ("C-02", "NO_ELIGIBLE_REFERENCE_LEVEL"),
        ),
        (
            [*_SHORT_OHLC[:8], ("1899", "1900", "1898", "1899.5")],
            "balanced_range",
            Decimal("5"),
            {},
            ("C-04", "AWAITING_TRIGGER"),
        ),
        (
            [*_SHORT_OHLC[:8], *[("1899", "1900", "1898", "1899.5")] * 7],
            "balanced_range",
            Decimal("5"),
            {"FP-1202": "20"},
            ("I-05", "TRIGGER_EXPIRED"),
        ),
    ],
)
def test_gate1_canonical_fixtures_reproduced_through_in_memory_views(
    ohlc: list[tuple[str, str, str, str]],
    regime: str | None,
    atr: Decimal | None,
    overrides: dict[str, str],
    expect: str | tuple[str, str],
) -> None:
    params = _default_parameters()
    params.update({k: DecimalValue.from_str(v) for k, v in overrides.items()})
    fake = _build_context(
        ohlc=ohlc,
        regime=regime,
        evaluation_time=_evaluation_time_for(ohlc),
        atr_value=atr,
        parameters=params,
    )
    canonical = FailedBreakoutStrategy().evaluate(fake)
    adapted = FailedBreakoutStrategy().evaluate(_in_memory_context(fake))
    assert adapted == canonical
    if isinstance(expect, str):
        assert isinstance(adapted, SetupCandidate) and adapted.direction == expect
    else:
        assert isinstance(adapted, NoTrade) and adapted.reason_codes == expect


def test_gate1_feature_vector_matches_canonical_feature_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`FeatureEngine.evaluate` itself, storage stubbed, on the adapter's view."""
    series = _synthetic_series(
        seed=7, days=40, start=datetime(2018, 1, 7, 23, 0, tzinfo=UTC)
    )
    defaults = {
        fe.ROLLING_LOOKBACK_PARAMETER_ID: fe.DEFAULT_ROLLING_LOOKBACK,
        fe.ATR_PERIOD_PARAMETER_ID: fe.DEFAULT_ATR_PERIOD,
        fe.EMA_PERIOD_PARAMETER_ID: fe.DEFAULT_EMA_PERIOD,
    }

    class _Row:
        id = 0

    class _Session:
        def add(self, row: object) -> None:
            pass

        def flush(self) -> None:
            pass

    @contextlib.contextmanager
    def _scope() -> Iterator[_Session]:
        yield _Session()

    monkeypatch.setattr(fe, "load_feature_vector_by_ref", lambda ref: None)
    monkeypatch.setattr(fe, "bootstrap_feature_registry", lambda: None)
    monkeypatch.setattr(
        fe,
        "get_parameter_value",
        lambda *, parameter_id, version: DecimalValue.from_str(
            str(defaults[parameter_id])
        ),
    )
    monkeypatch.setattr(fe, "session_scope", _scope)
    monkeypatch.setattr(fe, "_to_value_row", lambda *a, **k: _Row())
    times = series["5m"].closes[-300::37]
    for t in times:
        mv_engine = ad.InMemoryMarketView(
            evaluation_time=t, series=series, instrument="XAU/USD"
        )
        monkeypatch.setattr(
            fe, "build_market_view", lambda *, evaluation_time, _mv=mv_engine: _mv
        )
        canonical = fe.FeatureEngine(
            instrument="XAU/USD", timeframe="5m", evaluation_time=t
        ).evaluate(dataset_versions=ad.ADAPTER_VERSION)
        mine = ad.feature_vector(
            ad.InMemoryMarketView(
                evaluation_time=t, series=series, instrument="XAU/USD"
            ),
            "XAU/USD",
            "5m",
        )
        assert mine.entries == canonical.entries
        assert mine.source_candle_ids == canonical.source_candle_ids
        assert any(e.status == "OK" for e in mine.entries)


def test_gate1_existing_canonical_tests_are_untouched() -> None:
    """The adapter imports the canonical modules; it never redefines them."""
    import aurum_core.strategies.failed_breakout.strategy as s

    assert ad.FailedBreakoutStrategy is s.FailedBreakoutStrategy
    assert FailedBreakoutStrategy().strategy_version == "0.1.0-research"


# ---------------------------------------------------------------- gate 2
def test_gate2_adapter_declares_itself_provisional() -> None:
    assert "PROVISIONALLY VERIFIED, NOT PRODUCTION-EQUIVALENT" in (ad.__doc__ or "")


# ---------------------------------------------------------------- gates 3, 4, 7
@pytest.fixture(scope="module")
def synthetic() -> dict[str, ad.Series]:
    return _synthetic_series(
        seed=11, days=45, start=datetime(2018, 2, 4, 23, 0, tzinfo=UTC)
    )


def _decisions(
    series: dict[str, ad.Series], times: list[datetime]
) -> list[tuple[object, ...]]:
    a = ad.Adapter("XAU/USD", series)
    return [(d.t, d.regime, d.status, d.output) for d in a.run(times)]


def _poison_after(series: dict[str, ad.Series], cut: datetime) -> dict[str, ad.Series]:
    out = {}
    for tf, s in series.items():
        cs = []
        for c in s.candles:
            if c.close_time > cut:
                wild = ad.to_price(99999.0)
                c = replace(
                    c,
                    open=wild,
                    high=ad.to_price(199999.0),
                    low=ad.to_price(1.0),
                    close=wild,
                )
            cs.append(c)
        out[tf] = ad.Series(tuple(cs))
    return out


def test_gate3_future_corruption_changes_no_earlier_decision(
    synthetic: dict[str, Any]
) -> None:
    times = synthetic["5m"].closes[-700:]
    cut = times[400]
    clean = _decisions(synthetic, times[:401])
    poisoned = _decisions(_poison_after(synthetic, cut), times[:401])
    assert clean == poisoned
    # and the poison is live: it changes something after the cut
    later = times[401:]
    assert _decisions(synthetic, later) != _decisions(
        _poison_after(synthetic, cut), later
    )


def test_gate3_strategy_layer_poison_with_a_compatible_regime() -> None:
    """The adapter's regime is rarely compatible on noise, so also poison the
    strategy layer directly with a forced balanced_range record."""
    ohlc = [*_SHORT_OHLC, *[("1897", "1898", "1896", "1897")] * 6]
    fake = _build_context(
        ohlc=ohlc, regime="balanced_range", evaluation_time=_evaluation_time_for(ohlc)
    )
    base = _in_memory_context(fake)
    candles = base.market_view._s["5m"].candles  # type: ignore[attr-defined]
    emitted = 0
    for k in range(3, len(ohlc) + 1):
        t = _START + _STEP * k
        clean: list[object] = []
        poisoned: list[object] = []
        for cs, out in (
            (candles, clean),
            (
                tuple(
                    (
                        replace(c, close=ad.to_price(5000.0), high=ad.to_price(6000.0))
                        if c.close_time > t
                        else c
                    )
                    for c in candles
                ),
                poisoned,
            ),
        ):
            mv = ad.InMemoryMarketView(
                evaluation_time=t, series={"5m": ad.Series(cs)}, instrument=_INSTRUMENT
            )
            ctx = replace(
                base,
                evaluation_time=t,
                market_view=mv,
                feature_view=ad.InMemoryFeatureView(
                    evaluation_time=t,
                    vector=FeatureVector(
                        instrument=_INSTRUMENT,
                        evaluation_time=t,
                        vector_schema_version=fe.FEATURE_VECTOR_SCHEMA_VERSION,
                        entries=(
                            FeatureValueEntry(
                                feature_id=FeatureId("atr"),
                                definition_version="v1",
                                value=DecimalValue.from_str("5"),
                                status="OK",
                            ),
                        ),
                        source_candle_ids=(),
                        dataset_versions="fixture",
                    ),
                ),
                regime_record=_regime_record("balanced_range", evaluation_time=t),
            )
            out.append(FailedBreakoutStrategy().evaluate(ctx))
        assert clean == poisoned
        emitted += isinstance(clean[0], SetupCandidate)
    assert emitted >= 1  # the poisoned window included a live setup


def test_gate4_no_input_after_decision_time(synthetic: dict[str, Any]) -> None:
    a = ad.Adapter("XAU/USD", synthetic)
    for d in a.run(synthetic["5m"].closes[-500:]):
        assert d.max_close_served is not None and d.max_close_served <= d.t


def test_gate7_repeated_execution_is_identical(synthetic: dict[str, Any]) -> None:
    times = synthetic["5m"].closes[-300:]
    assert _decisions(synthetic, times) == _decisions(synthetic, times)


# ---------------------------------------------------------------- gate 5
@pytest.mark.parametrize(
    ("label", "london_day", "utc_start"),
    [
        ("winter", (2018, 1, 15), (15, 30)),
        ("US-DST-only week (Mar 12-23 2018)", (2018, 3, 14), (15, 30)),
        ("US switch day Sun 2018-03-11", (2018, 3, 11), (15, 30)),
        ("UK switch day Sun 2018-03-25", (2018, 3, 25), (14, 30)),
        ("summer", (2018, 7, 16), (14, 30)),
        ("UK-back, US-still-DST week (Oct 29-Nov 2 2018)", (2018, 10, 31), (15, 30)),
        ("UK switch day Sun 2018-10-28", (2018, 10, 28), (15, 30)),
        ("US switch day Sun 2018-11-04", (2018, 11, 4), (15, 30)),
    ],
)
def test_gate5_mask_boundaries_across_dst(
    label: str, london_day: tuple[int, int, int], utc_start: tuple[int, int]
) -> None:
    a = datetime(*london_day, tzinfo=UTC).replace(
        hour=utc_start[0], minute=utc_start[1]
    )
    assert not c3_guard.masked(a - BAR), label
    assert c3_guard.masked(a), label
    assert c3_guard.masked(a + timedelta(minutes=55)), label
    assert not c3_guard.masked(a + timedelta(hours=1)), label


@pytest.mark.parametrize(
    ("entry_et", "deadline_utc"),
    [
        ((2018, 3, 9, 15, 0), datetime(2018, 3, 9, 21, 55, tzinfo=UTC)),  # EST
        (
            (2018, 3, 11, 18, 0),
            datetime(2018, 3, 12, 20, 55, tzinfo=UTC),
        ),  # first EDT session
        (
            (2018, 11, 2, 14, 0),
            datetime(2018, 11, 2, 20, 55, tzinfo=UTC),
        ),  # last EDT Friday
        (
            (2018, 11, 4, 18, 0),
            datetime(2018, 11, 5, 21, 55, tzinfo=UTC),
        ),  # first EST session
        ((2018, 3, 14, 18, 30), datetime(2018, 3, 15, 20, 55, tzinfo=UTC)),
    ],
)
def test_gate5_flat_deadline_is_1655_et_across_us_dst(
    entry_et: tuple[int, int, int, int, int], deadline_utc: datetime
) -> None:
    assert ex.flat_deadline(_et(*entry_et)) == deadline_utc


def test_gate5_no_entries_from_1655_to_1800_et() -> None:
    assert ex.in_no_entry_window(_et(2018, 3, 14, 16, 55))
    assert ex.in_no_entry_window(_et(2018, 3, 14, 17, 55))
    assert not ex.in_no_entry_window(_et(2018, 3, 14, 16, 50))
    assert not ex.in_no_entry_window(_et(2018, 3, 14, 18, 0))
    bars = _bars(_et(2018, 3, 14, 16, 50), 3)
    assert _sim(bars, idx=1).status == "TIME_NO_ENTRY"
    assert _sim(bars, idx=0).reason == "TIME_1655"


def test_gate5_time_exit_on_the_last_bar_ending_by_1655_et() -> None:
    bars = _bars(
        _et(2018, 1, 16, 13, 0), 60
    )  # winter: mask 10:30-11:30 ET, already past
    f = _sim(bars)
    assert (f.reason, f.exit_time, f.crossed_1700_et) == (
        "TIME_1655",
        _et(2018, 1, 16, 16, 55),
        False,
    )


@pytest.mark.parametrize(
    ("start_et", "flat_et"),
    [
        ((2018, 1, 16, 9, 0), (2018, 1, 16, 10, 30)),  # winter: mask 10:30 ET
        ((2018, 3, 14, 9, 0), (2018, 3, 14, 11, 30)),  # US-DST-only week: 11:30 ET
        ((2018, 7, 17, 9, 0), (2018, 7, 17, 10, 30)),  # summer: 10:30 ET
        ((2018, 10, 31, 9, 0), (2018, 10, 31, 11, 30)),
    ],  # UK-back week: 11:30 ET
)
def test_gate5_mask_flattens_both_variants_before_the_window(
    start_et: tuple[int, int, int, int, int], flat_et: tuple[int, int, int, int, int]
) -> None:
    bars = _bars(_et(*start_et), 60)
    for variant in ex.VARIANTS:
        f = _sim(bars, variant=variant)
        assert (f.reason, f.exit_time) == ("MASK_FLAT", _et(*flat_et))


def test_gate5_no_entry_into_the_mask_and_masked_signals_dropped() -> None:
    bars = _bars(_et(2018, 1, 16, 10, 30), 3)
    assert _sim(bars).status == "MASK_NO_ENTRY"
    later = _bars(_et(2018, 1, 16, 12, 0), 3)
    f = ex.simulate(
        direction=1,
        entry=100,
        stop=99,
        target=101.5,
        t=later[0].open_time,
        bars=later,
        start_idx=0,
        trace_open_times=[_et(2018, 1, 16, 10, 45)],
        variant="CANONICAL",
        cost=ex.COSTS["gross"],
    )
    assert f.status == "MASK_SIGNAL"


# ---------------------------------------------------------------- gate 6
def test_gate6_gap_through_stop_fills_at_the_worse_open() -> None:
    bars = _bars(_et(2018, 1, 16, 12, 0), 5)
    bars[2] = ex.Bar(bars[2].open_time, 97.0, 97.5, 96.0, 97.2)
    f = _sim(bars)
    assert (f.reason, f.exit) == ("STOP", 97.0)
    short = _bars(_et(2018, 1, 16, 12, 0), 5)
    short[2] = ex.Bar(short[2].open_time, 103.0, 104.0, 102.5, 103.5)
    g = _sim(short, direction=-1, stop=101.0, target=98.5)
    assert (g.reason, g.exit) == ("STOP", 103.0)


def test_gate6_stop_on_touch_target_only_on_strict_exceed() -> None:
    bars = _bars(_et(2018, 1, 16, 12, 0), 6)
    bars[1] = ex.Bar(
        bars[1].open_time, 100.0, 101.5, 99.5, 101.0
    )  # touches target only
    bars[3] = ex.Bar(bars[3].open_time, 100.0, 100.2, 99.0, 99.5)  # touches stop
    f = _sim(bars)
    assert (f.reason, f.exit, f.exit_time) == ("STOP", 99.0, bars[3].open_time + BAR)
    bars[1] = ex.Bar(bars[1].open_time, 100.0, 101.6, 99.5, 101.0)
    g = _sim(bars)
    assert (g.reason, g.exit) == ("TARGET", 101.5)


def test_gate6_ambiguous_bar_resolves_to_the_stop() -> None:
    bars = _bars(_et(2018, 1, 16, 12, 0), 4)
    bars[1] = ex.Bar(bars[1].open_time, 100.0, 102.0, 98.0, 101.0)
    assert _sim(bars).reason == "STOP"


def test_gate6_entry_never_better_than_the_first_open() -> None:
    bars = _bars(_et(2018, 1, 16, 12, 0), 4, px=100.5)
    assert (
        _sim(bars, entry=100.0, stop=98.0, target=104.0).entry == 100.5
    )  # long, worse open
    assert (
        _sim(bars, entry=101.0, stop=98.0, target=104.0).entry == 101.0
    )  # long, entry already worse
    assert _sim(bars, direction=-1, entry=101.0, stop=103.0, target=97.0).entry == 100.5


def test_gate6_costs_only_ever_reduce_r() -> None:
    bars = _bars(_et(2018, 1, 16, 12, 0), 30)
    bars[20] = ex.Bar(bars[20].open_time, 100.0, 101.6, 99.9, 101.0)
    rs = [_sim(bars, cost=c).r for c in ("gross", "base", "conservative", "stress")]
    assert rs == sorted(rs, reverse=True) and rs[0] > rs[-1]


def test_gate6_data_gaps_cannot_carry_a_position_through_the_mask_or_1655() -> None:
    # bars stop at 10:25 ET and resume at 12:00 ET: the mask lies inside the gap
    bars = _bars(_et(2018, 1, 16, 10, 0), 30, gap_after={5: timedelta(minutes=90)})
    f = _sim(bars, variant="CANONICAL")
    assert (f.reason, f.exit_time) == ("MASK_FLAT", _et(2018, 1, 16, 10, 30))
    # bars stop at 16:05 ET and resume at 19:00 ET: 16:55 lies inside the gap
    late = _bars(_et(2018, 1, 16, 15, 0), 30, gap_after={13: timedelta(minutes=170)})
    g = _sim(late)
    assert (g.reason, g.exit_time, g.crossed_1700_et) == (
        "TIME_1655",
        _et(2018, 1, 16, 16, 10),
        False,
    )


def test_gate6_canonical_variant_can_hold_overnight_and_is_flagged() -> None:
    s = _synthetic_series(
        seed=3, days=4, start=datetime(2018, 1, 15, 0, 0, tzinfo=UTC)
    )["5m"].candles
    bars = [ex.Bar(c.open_time, 100.0, 100.1, 99.9, 100.0) for c in s]
    i = next(k for k, b in enumerate(bars) if b.open_time == _et(2018, 1, 16, 13, 0))
    f = _sim(bars, idx=i, variant="CANONICAL", stop=90.0, target=110.0)
    assert f.reason == "MASK_FLAT" and f.crossed_1700_et
    g = _sim(bars, idx=i, variant="INTRADAY_1655", stop=90.0, target=110.0)
    assert g.reason == "TIME_1655" and not g.crossed_1700_et


def test_gate6_property_intraday_never_crosses_1700_et_or_the_mask() -> None:
    rng = random.Random(5)
    series = _synthetic_series(
        seed=5, days=60, start=datetime(2018, 2, 25, 23, 0, tzinfo=UTC)
    )
    cs = list(series["5m"].candles)
    # random extra data gaps
    cs = [c for c in cs if rng.random() > 0.03]
    bars = _exec_bars(cs)
    traded = 0
    for _ in range(600):
        i = rng.randrange(len(bars) - 1)
        d = rng.choice((1, -1))
        e = bars[i].o
        risk = rng.uniform(0.5, 8.0)
        for variant in ex.VARIANTS:
            f = _sim(
                bars,
                idx=i,
                direction=d,
                entry=e,
                stop=e - d * risk,
                target=e + d * 1.5 * risk,
                variant=variant,
                cost="conservative",
            )
            if f.status != "TRADED":
                continue
            traded += 1
            assert f.exit_time is not None and f.entry_time is not None
            assert not ex.mask_between(f.entry_time, f.exit_time - BAR)
            if variant == "INTRADAY_1655":
                assert not f.crossed_1700_et
                assert f.exit_time <= ex.flat_deadline(f.entry_time)
            if f.reason == "STOP":  # never better than the stop price
                assert (f.exit - (e - d * risk)) * d <= 0
                assert f.r <= -1.0
    assert traded > 300


def test_gate7_execution_is_deterministic() -> None:
    series = _synthetic_series(
        seed=9, days=10, start=datetime(2018, 3, 4, 23, 0, tzinfo=UTC)
    )
    bars = _exec_bars(series["5m"].candles)
    runs = [
        [
            _sim(bars, idx=i, stop=bars[i].o - 2, target=bars[i].o + 3, entry=bars[i].o)
            for i in range(0, len(bars) - 1, 97)
        ]
        for _ in range(2)
    ]
    assert runs[0] == runs[1]


def test_gate5_setup_forming_across_the_mask_is_not_traded() -> None:
    lvl = _et(2018, 1, 15, 12, 0)
    # sweep before the mask (10:20 ET), trigger after it (11:40 ET): spans 10:30-11:30
    trace = [
        lvl,
        _et(2018, 1, 16, 10, 20),
        _et(2018, 1, 16, 10, 25),
        _et(2018, 1, 16, 11, 35),
        _et(2018, 1, 16, 11, 40),
    ]
    assert ex.signal_masked(trace)
    assert (
        ex.entry_status(
            t=_et(2018, 1, 16, 11, 45), trace_open_times=trace, variant="CANONICAL"
        )
        == "MASK_SIGNAL"
    )
    clean = [lvl, *(_et(2018, 1, 16, 12, m) for m in (0, 5, 10, 15))]
    assert not ex.signal_masked(clean)
    # a level candle set inside the fix window is refused even if the setup is clean
    assert ex.signal_masked([_et(2018, 1, 15, 10, 45), *clean[1:]])
