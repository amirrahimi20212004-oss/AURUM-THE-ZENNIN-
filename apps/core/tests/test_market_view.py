"""T-LOOKAHEAD for `MarketView` (docs/03 §6; docs/02 P-02). Requires a
real Postgres with migrations applied.

`MarketView` refuses non-`verified` data by construction (docs/04 §4),
and fixture-ingested data is always `synthetic` (P-11) and therefore can
never legitimately reach `verified` (proven in
`test_marketdata_integrity.py`). To exercise MarketView's own filtering
logic in isolation, these tests seed `data_quality_states` rows directly
— simulating what a confirmed, non-synthetic vendor's data would look
like once B-01 is resolved. This is test-only: no production code path
can produce a `verified` row today (see the Milestone 2 completion
report's "what's blocked" section).
"""

import dataclasses
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from aurum_core.marketdata import (
    build_candles,
    ingest_historical_bars,
    normalise_raw_bars,
)
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.identity import compute_data_region_ref
from aurum_core.marketdata.market_view import (
    MarketView,
    ServedCandle,
    build_market_view,
)
from aurum_core.marketdata.models import DataQualityState
from support.marketdata_fake_adapter import (
    FakeAdapter,
    generate_1h_bars_with_closures,
    generate_1m_bars,
)
from support.marketdata_window import IngestWindow


def _prepare_verified(instrument: str, start: datetime, end: datetime) -> None:
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    adapter = FakeAdapter(generate_1m_bars(instrument, start, end), is_synthetic=False)
    ingest_historical_bars(adapter, **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=end,
    )
    _seed_state(instrument, "L2", "5m", start, end, "verified")


def _seed_state(
    instrument: str,
    layer: str,
    tf: str,
    start: datetime,
    end: datetime,
    state: str,
    *,
    occurred_at: datetime | None = None,
) -> None:
    """`occurred_at` is explicit where a test's meaning depends on the
    relative order of two states covering the same candle — the
    newest-wins rule must not rest on two `datetime.now()` calls
    happening to differ."""
    with session_scope() as session:
        session.add(
            DataQualityState(
                data_region=compute_data_region_ref(
                    instrument=instrument,
                    layer=layer,
                    timeframe_or_resolution=tf,
                    region_start=start,
                    region_end=end,
                ),
                instrument=instrument,
                layer=layer,
                timeframe_or_resolution=tf,
                region_start=start,
                region_end=end,
                previous_state="unknown",
                new_state=state,
                reasons=["TEST_SEEDED"],
                check_name="test_seed",
                occurred_at=(
                    occurred_at if occurred_at is not None else datetime.now(UTC)
                ),
            )
        )


def _prepare_candles_only(instrument: str, start: datetime, end: datetime) -> None:
    """Ingest/normalise/build L2 candles WITHOUT seeding any quality
    state, so a test can supply the `data_quality_states` rows itself."""
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    adapter = FakeAdapter(generate_1m_bars(instrument, start, end), is_synthetic=False)
    ingest_historical_bars(adapter, **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=end,
    )


def test_market_view_never_returns_candles_after_evaluation_time() -> None:
    instrument = "XAU/USD-MV-LOOKAHEAD-TEST"
    start = datetime(2024, 1, 2, 0, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 0, 20, tzinfo=UTC)  # 4 x 5m candles
    _prepare_verified(instrument, start, end)

    evaluation_time = datetime(2024, 1, 2, 0, 10, tzinfo=UTC)  # 2nd candle's close
    view = build_market_view(evaluation_time=evaluation_time)

    served = view.candles(instrument=instrument, timeframe="5m", start=start)

    assert len(served) == 2  # only the two candles closing at or before 00:10
    assert all(candle.close_time <= evaluation_time for candle in served)
    # The two later candles (00:15, 00:20) genuinely exist in storage —
    # this proves exclusion is a query-level fact, not "there was nothing
    # to find."
    with session_scope() as session:
        from sqlalchemy import select

        from aurum_core.marketdata.models import Candle

        all_rows = (
            session.execute(select(Candle).where(Candle.instrument == instrument))
            .scalars()
            .all()
        )
    assert len(all_rows) == 4


def test_market_view_includes_candle_at_exact_evaluation_time_boundary() -> None:
    instrument = "XAU/USD-MV-BOUNDARY-TEST"
    start = datetime(2024, 1, 2, 0, 20, tzinfo=UTC)
    end = datetime(2024, 1, 2, 0, 25, tzinfo=UTC)
    _prepare_verified(instrument, start, end)

    view = build_market_view(evaluation_time=end)
    served = view.candles(instrument=instrument, timeframe="5m", start=start)

    assert len(served) == 1
    assert served[0].close_time == end


def test_market_view_excludes_candle_one_second_after_evaluation_time() -> None:
    instrument = "XAU/USD-MV-BOUNDARY-EXCL-TEST"
    start = datetime(2024, 1, 2, 0, 25, tzinfo=UTC)
    end = datetime(2024, 1, 2, 0, 30, tzinfo=UTC)
    _prepare_verified(instrument, start, end)

    view = build_market_view(evaluation_time=end - timedelta(seconds=1))
    served = view.candles(instrument=instrument, timeframe="5m", start=start)

    assert served == ()


def test_market_view_excludes_non_verified_data() -> None:
    instrument = "XAU/USD-MV-SUSPECT-TEST"
    start = datetime(2024, 1, 2, 0, 30, tzinfo=UTC)
    end = datetime(2024, 1, 2, 0, 35, tzinfo=UTC)
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1m",
        "start": start,
        "end": end,
    }
    adapter = FakeAdapter(generate_1m_bars(instrument, start, end), is_synthetic=False)
    ingest_historical_bars(adapter, **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1m",
        target_timeframe="5m",
        start=start,
        end=end,
    )
    _seed_state(instrument, "L2", "5m", start, end, "suspect")

    view = build_market_view(evaluation_time=end)
    served = view.candles(instrument=instrument, timeframe="5m", start=start)

    assert served == ()  # exists in storage, but never verified -> never served


def test_market_view_source_candle_ids_captures_every_served_candle() -> None:
    instrument = "XAU/USD-MV-LINEAGE-CAPTURE-TEST"
    start = datetime(2024, 1, 2, 0, 35, tzinfo=UTC)
    end = datetime(2024, 1, 2, 0, 45, tzinfo=UTC)
    _prepare_verified(instrument, start, end)

    view = build_market_view(evaluation_time=end)
    served = view.candles(instrument=instrument, timeframe="5m", start=start)

    assert view.source_candle_ids() == tuple(candle.candle_id for candle in served)


def test_market_view_rejects_naive_evaluation_time() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        MarketView(evaluation_time=datetime(2024, 1, 2, 0, 0))


def test_market_view_evaluation_time_is_read_only() -> None:
    view = build_market_view(evaluation_time=datetime(2024, 1, 2, 0, 0, tzinfo=UTC))
    with pytest.raises(AttributeError):
        view.evaluation_time = datetime(2025, 1, 1, tzinfo=UTC)  # type: ignore[misc]


def test_served_candle_exposes_no_vendor_or_mode_field() -> None:
    field_names = {f.name for f in dataclasses.fields(ServedCandle)}
    assert "vendor" not in field_names
    assert "mode" not in field_names
    assert "clock_mode" not in field_names


def _prepare_verified_1h_with_closures(
    instrument: str, start: datetime, end: datetime
) -> None:
    """Ingest 1h candles that skip weekends and a daily maintenance hour,
    then mark the region verified — the shape a real CME-family
    instrument has, unlike `_prepare_verified`'s continuous minute data."""
    window: IngestWindow = {
        "instrument": instrument,
        "resolution": "1h",
        "start": start,
        "end": end,
    }
    adapter = FakeAdapter(
        generate_1h_bars_with_closures(instrument, start, end), is_synthetic=False
    )
    ingest_historical_bars(adapter, **window)
    normalise_raw_bars(**window)
    build_candles(
        instrument=instrument,
        source_resolution="1h",
        target_timeframe="1h",
        start=start,
        end=end,
    )
    _seed_state(instrument, "L2", "1h", start, end, "verified")


def test_latest_candles_rejects_non_positive_count() -> None:
    view = MarketView(evaluation_time=datetime(2024, 1, 8, tzinfo=UTC))
    for bad in (0, -1):
        with pytest.raises(ValueError, match="count must be positive"):
            view.latest_candles(instrument="X", timeframe="1h", count=bad)


def test_latest_candles_returns_exactly_count_ascending() -> None:
    instrument = f"XAU/USD-LATEST-N-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 8, tzinfo=UTC)
    end = datetime(2024, 1, 20, tzinfo=UTC)
    _prepare_verified_1h_with_closures(instrument, start, end)
    view = MarketView(evaluation_time=end)
    served = view.latest_candles(instrument=instrument, timeframe="1h", count=10)
    assert len(served) == 10
    assert [c.close_time for c in served] == sorted(c.close_time for c in served)
    assert all(c.close_time <= end for c in served)


def test_latest_candles_returns_fewer_when_corpus_is_short() -> None:
    """Honest short return, never padded (DOC-18 FE-P12)."""
    instrument = f"XAU/USD-LATEST-SHORT-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 8, tzinfo=UTC)
    end = datetime(2024, 1, 10, tzinfo=UTC)
    _prepare_verified_1h_with_closures(instrument, start, end)
    view = MarketView(evaluation_time=end)
    served = view.latest_candles(instrument=instrument, timeframe="1h", count=5000)
    assert 0 < len(served) < 5000


def test_latest_candles_skips_unverified_without_counting_them() -> None:
    instrument = f"XAU/USD-LATEST-UNVERIFIED-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 8, tzinfo=UTC)
    end = datetime(2024, 1, 20, tzinfo=UTC)
    _prepare_verified_1h_with_closures(instrument, start, end)
    view = MarketView(evaluation_time=end)
    baseline = len(
        view.latest_candles(instrument=instrument, timeframe="1h", count=5000)
    )
    # Supersede the tail with a newer `bad` state: newest-state-wins, so
    # those candles must stop being served and must not occupy the quota.
    _seed_state(instrument, "L2", "1h", datetime(2024, 1, 17, tzinfo=UTC), end, "bad")
    after = MarketView(evaluation_time=end).latest_candles(
        instrument=instrument, timeframe="1h", count=5000
    )
    assert len(after) < baseline
    assert all(c.close_time <= datetime(2024, 1, 17, tzinfo=UTC) for c in after)


def test_latest_candles_records_source_candle_ids() -> None:
    instrument = f"XAU/USD-LATEST-IDS-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 8, tzinfo=UTC)
    end = datetime(2024, 1, 20, tzinfo=UTC)
    _prepare_verified_1h_with_closures(instrument, start, end)
    view = MarketView(evaluation_time=end)
    served = view.latest_candles(instrument=instrument, timeframe="1h", count=8)
    assert view.source_candle_ids() == tuple(c.candle_id for c in served)


def test_latest_candles_obtains_600_where_span_fetch_cannot() -> None:
    """Regression for the Milestone 73 warm-up defect.

    `ema_close_1h` needs 600 *candles*. The engine used to convert that
    into a 600-clock-hour span, which for a non-24/7 instrument yields
    far fewer — measured at a maximum of 438 across the real XAU/USD
    corpus, making the warm-up permanently unreachable. This asserts the
    two fetches genuinely disagree on closure-containing data, and that
    the count-based one satisfies the requirement.
    """
    instrument = f"XAU/USD-WARMUP-600-{uuid4().hex[:8]}"
    start = datetime(2024, 1, 1, tzinfo=UTC)
    end = datetime(2024, 3, 1, tzinfo=UTC)  # ~60 days -> ~1,000 open hours
    _prepare_verified_1h_with_closures(instrument, start, end)
    view = MarketView(evaluation_time=end)

    by_span = view.candles(
        instrument=instrument,
        timeframe="1h",
        start=end - timedelta(hours=600),
    )
    by_count = MarketView(evaluation_time=end).latest_candles(
        instrument=instrument, timeframe="1h", count=600
    )

    assert len(by_span) < 600, "fixture must actually contain closures"
    assert len(by_count) == 600
    assert [c.close_time for c in by_count] == sorted(c.close_time for c in by_count)


def test_market_view_newest_quality_state_wins_over_older_broader_region() -> None:
    """A narrow `verified` region recorded *after* a broad `bad` one
    serves its candles: the covering state with the newest `occurred_at`
    decides, not the widest or the first.

    This is the rule a real multi-year corpus depends on — `docs/07` §10
    leaves market-holiday gaps deliberately unresolved, so a month-wide
    integrity check over real data reports `bad`, and only a re-check of
    the holiday-free spans inside it can verify them.
    """
    instrument = "XAU/USD-MV-NEWEST-STATE-WINS-TEST"
    start = datetime(2024, 1, 2, 2, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 2, 20, tzinfo=UTC)  # 4 x 5m candles
    _prepare_candles_only(instrument, start, end)

    base = datetime(2024, 6, 1, 12, 0, tzinfo=UTC)
    _seed_state(instrument, "L2", "5m", start, end, "bad", occurred_at=base)
    _seed_state(
        instrument,
        "L2",
        "5m",
        start,
        start + timedelta(minutes=10),
        "verified",
        occurred_at=base + timedelta(seconds=1),
    )

    view = build_market_view(evaluation_time=end)
    served = view.candles(instrument=instrument, timeframe="5m", start=start)

    # Only the two candles inside the newer `verified` region are served.
    assert [c.close_time for c in served] == [
        start + timedelta(minutes=5),
        start + timedelta(minutes=10),
    ]


def test_market_view_newest_quality_state_can_revoke_verification() -> None:
    """The same newest-wins rule in the other direction: a later `bad`
    over an earlier `verified` withdraws the candles."""
    instrument = "XAU/USD-MV-STATE-REVOKED-TEST"
    start = datetime(2024, 1, 2, 2, 30, tzinfo=UTC)
    end = datetime(2024, 1, 2, 2, 40, tzinfo=UTC)
    _prepare_candles_only(instrument, start, end)

    base = datetime(2024, 6, 1, 12, 0, tzinfo=UTC)
    _seed_state(instrument, "L2", "5m", start, end, "verified", occurred_at=base)
    _seed_state(
        instrument,
        "L2",
        "5m",
        start,
        end,
        "bad",
        occurred_at=base + timedelta(seconds=1),
    )

    view = build_market_view(evaluation_time=end)
    assert view.candles(instrument=instrument, timeframe="5m", start=start) == ()
