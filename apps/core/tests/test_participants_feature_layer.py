"""Participant Feature Layer (M92 Part 6).

The layer's contract is that no feature uses information that was not public at
the state's evaluation time. These tests attack that contract directly: the COT
tests are built around the snapshot/release gap that M89 measured as leaking
60.84% of rows under a naive join.

Pure — no database, no network.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from aurum_core.participants import (
    ActivityRegime,
    CotAttacher,
    CrossMarketAttacher,
    SourceTiming,
    TickActivityAttacher,
    trailing_percentile,
    trailing_zscore,
    validate_no_leakage,
)
from aurum_core.participants.normalisation import trailing_diff

# --- SourceTiming ----------------------------------------------------------


def test_source_timing_effective_is_public_availability_not_observation() -> None:
    t = SourceTiming(
        source="cot",
        observation=datetime(2024, 1, 2, tzinfo=UTC),  # Tuesday snapshot
        public_availability=datetime(2024, 1, 5, tzinfo=UTC),  # Friday release
    )
    assert t.effective == t.public_availability
    assert t.publication_lag == 3 * 86400


def test_source_timing_visibility_is_gated_on_release_not_snapshot() -> None:
    t = SourceTiming(
        source="cot",
        observation=datetime(2024, 1, 2, tzinfo=UTC),
        public_availability=datetime(2024, 1, 5, tzinfo=UTC),
    )
    # Wednesday: the position was already held, but nobody could know it.
    assert not t.visible_at(datetime(2024, 1, 3, tzinfo=UTC))
    assert t.visible_at(datetime(2024, 1, 5, tzinfo=UTC))
    assert t.visible_at(datetime(2024, 1, 9, tzinfo=UTC))


def test_source_timing_rejects_release_before_observation() -> None:
    with pytest.raises(ValueError, match="cannot be knowable before"):
        SourceTiming(
            source="broken",
            observation=datetime(2024, 1, 5, tzinfo=UTC),
            public_availability=datetime(2024, 1, 2, tzinfo=UTC),
        )


# --- normalisation ---------------------------------------------------------


def test_trailing_percentile_never_sees_its_own_value_or_later_ones() -> None:
    # A strictly rising series: every value is the largest seen so far, so each
    # trailing percentile must be 1.0 — never less, which would mean the value
    # was ranked against something after it.
    vals = list(range(100))
    out = trailing_percentile(vals, window=50, min_obs=5)
    assert out[:5] == [None] * 5
    assert all(p == 1.0 for p in out[5:])


def test_trailing_percentile_is_none_until_min_obs() -> None:
    out = trailing_percentile([1.0] * 20, window=10, min_obs=7)
    assert out[:7] == [None] * 7
    assert all(p is not None for p in out[7:])


def test_trailing_percentile_window_drops_old_observations() -> None:
    # 10 large values then 10 small ones. With a window of 5, by the end the
    # reference set contains only small values, so a small value ranks high.
    vals = [100.0] * 10 + [1.0] * 10
    out = trailing_percentile(vals, window=5, min_obs=3)
    assert out[10] == 0.0  # first small value, ranked against all-large
    assert out[-1] == 0.0  # ties do not count as "less than"


def test_trailing_zscore_matches_a_hand_computed_window() -> None:
    vals = [1.0, 2.0, 3.0, 4.0]
    out = trailing_zscore(vals, window=10, min_obs=3)
    assert out[:3] == [None] * 3
    # window is [1,2,3]: mean 2, population sd sqrt(2/3)
    expected = (4.0 - 2.0) / (2 / 3) ** 0.5
    assert out[3] == pytest.approx(expected)


def test_trailing_zscore_is_none_against_a_constant_window() -> None:
    out = trailing_zscore([5.0] * 10, window=5, min_obs=3)
    assert all(z is None for z in out)


def test_trailing_diff_propagates_none_rather_than_treating_it_as_zero() -> None:
    assert trailing_diff([None, 1.0, 3.0, None, 9.0]) == [None, None, 2.0, None, None]


def test_normalisation_rejects_nonsense_windows() -> None:
    with pytest.raises(ValueError, match="window"):
        trailing_percentile([1.0], window=0)
    with pytest.raises(ValueError, match="window"):
        trailing_zscore([1.0], window=0)
    with pytest.raises(ValueError, match="lag"):
        trailing_diff([1.0], lag=0)


# --- COT: the leakage-critical path ----------------------------------------


_FIRST_SNAPSHOT = date(2024, 1, 2)  # a Tuesday


def _cot_rows(n: int = 10) -> list[dict]:
    """Weekly reports: Tuesday snapshot, Friday release, rising net position."""
    rows = []
    for i in range(n):
        snapshot = _FIRST_SNAPSHOT + timedelta(weeks=i)
        rows.append(
            {
                "date": snapshot.isoformat(),
                "release_date": (snapshot + timedelta(days=3)).isoformat(),
                "noncomm_long": 100_000 + 1_000 * i,
                "noncomm_short": 50_000,
                "open_interest": 400_000,
            }
        )
    return rows


def test_cot_attaches_nothing_before_the_first_release() -> None:
    a = CotAttacher(_cot_rows(3), trailing_weeks=2, min_obs=2)
    assert not a.at("2024-01-04").available  # snapshot was 01-02, release 01-05
    assert a.at("2024-01-05").available


def test_cot_never_attaches_a_report_released_after_the_state() -> None:
    a = CotAttacher(_cot_rows(8), trailing_weeks=3, min_obs=3)
    for offset in range(120):
        d = (_FIRST_SNAPSHOT + timedelta(days=offset)).isoformat()
        f = a.at(d)
        if f.available:
            assert f.release_date is not None
            assert (
                f.release_date <= d
            ), f"state {d} carries a report released {f.release_date}"


def test_cot_attaches_the_snapshot_but_gates_on_the_release() -> None:
    a = CotAttacher(_cot_rows(5), trailing_weeks=2, min_obs=2)
    f = a.at("2024-01-12")
    # Released 01-12 (snapshot 01-09) is the newest public report that day.
    assert f.release_date == "2024-01-12"
    assert f.snapshot_date == "2024-01-09"
    # The snapshot is three days older than the release — that gap is the leak
    # a naive join would take, and it is visible in the attached features.
    assert f.staleness_days == 0


def test_cot_velocity_and_acceleration_are_differences_across_reports() -> None:
    a = CotAttacher(_cot_rows(6), trailing_weeks=2, min_obs=2)
    f = a.at("2024-03-01")  # after every one of the six reports is released
    assert f.net_raw == pytest.approx(100_000 + 1_000 * 5 - 50_000)
    assert f.velocity == pytest.approx(1_000)  # net rises 1,000 per report
    assert f.acceleration == pytest.approx(0)  # at a constant rate


def test_cot_drops_rows_without_a_release_date_and_counts_them() -> None:
    rows = _cot_rows(4)
    rows.append({"date": "2024-03-01", "noncomm_long": 1, "noncomm_short": 0})
    a = CotAttacher(rows, trailing_weeks=2, min_obs=2)
    assert a.dropped_no_release == 1
    assert len(a) == 4


def test_cot_rejects_a_source_whose_release_precedes_its_snapshot() -> None:
    with pytest.raises(ValueError, match="released before its own snapshot"):
        CotAttacher(
            [
                {
                    "date": "2024-01-10",
                    "release_date": "2024-01-05",
                    "noncomm_long": 1,
                    "noncomm_short": 0,
                }
            ]
        )


# --- leakage validator -----------------------------------------------------


def test_validator_passes_a_corpus_built_on_release_dates() -> None:
    a = CotAttacher(_cot_rows(6), trailing_weeks=2, min_obs=2)
    rows = []
    for day in range(5, 32):
        t = f"2024-01-{day:02d}T12:00:00+00:00"
        rows.append({"t": t, **a.at(t).as_dict()})
    report = validate_no_leakage(rows)
    assert report.clean
    assert report.violations == 0
    assert report.rows_with_cot > 0


def test_validator_catches_a_naive_snapshot_date_join() -> None:
    # Deliberately wrong: attach by snapshot date, the mistake M89 measured.
    rows = [
        {
            "t": "2024-01-03T12:00:00+00:00",  # Wednesday
            "cot_snapshot_date": "2024-01-02",  # Tuesday — already held
            "cot_release_date": "2024-01-05",  # Friday — not yet public
        }
    ]
    report = validate_no_leakage(rows)
    assert not report.clean
    assert report.violations == 1
    assert report.violating_examples[0]["days_early"] == 2


def test_validator_quantifies_what_the_naive_join_would_have_cost() -> None:
    # Three states inside the snapshot->release window, two outside it.
    rows = [
        {
            "t": "2024-01-02T00:00:00+00:00",
            "cot_snapshot_date": "2024-01-02",
            "cot_release_date": "2024-01-05",
        },
        {
            "t": "2024-01-03T00:00:00+00:00",
            "cot_snapshot_date": "2024-01-02",
            "cot_release_date": "2024-01-05",
        },
        {
            "t": "2024-01-04T00:00:00+00:00",
            "cot_snapshot_date": "2024-01-02",
            "cot_release_date": "2024-01-05",
        },
        {
            "t": "2024-01-05T00:00:00+00:00",
            "cot_snapshot_date": "2024-01-02",
            "cot_release_date": "2024-01-05",
        },
        {
            "t": "2024-01-06T00:00:00+00:00",
            "cot_snapshot_date": "2024-01-02",
            "cot_release_date": "2024-01-05",
        },
    ]
    report = validate_no_leakage(rows)
    assert report.naive_join_would_leak == 3
    assert report.naive_leak_rate == pytest.approx(0.6)


# --- tick activity ---------------------------------------------------------


def test_activity_regime_cuts_at_the_terciles() -> None:
    assert ActivityRegime.from_percentile(None) is ActivityRegime.UNKNOWN
    assert ActivityRegime.from_percentile(0.0) is ActivityRegime.LOW
    assert ActivityRegime.from_percentile(0.32) is ActivityRegime.LOW
    assert ActivityRegime.from_percentile(0.5) is ActivityRegime.NORMAL
    assert ActivityRegime.from_percentile(0.99) is ActivityRegime.HIGH


def test_activity_attacher_is_cold_until_the_window_is_warm() -> None:
    a = TickActivityAttacher([float(i) for i in range(50)], window=20, min_obs=10)
    assert a.warm_from == 10
    assert a.at(0).regime is ActivityRegime.UNKNOWN
    assert a.at(0).percentile is None
    assert a.at(49).percentile is not None


def test_activity_attacher_rejects_an_out_of_range_index() -> None:
    a = TickActivityAttacher([1.0, 2.0, 3.0], window=2, min_obs=1)
    with pytest.raises(IndexError, match="outside the attached series"):
        a.at(3)


def test_activity_raw_is_preserved_alongside_the_normalised_forms() -> None:
    a = TickActivityAttacher([float(i) for i in range(300)], window=100, min_obs=50)
    f = a.at(299)
    assert f.raw == 299.0
    assert f.as_dict()["activity_raw"] == 299.0
    assert f.as_dict()["activity_regime"] == "high"


# --- cross-market ----------------------------------------------------------


def test_cross_market_returns_none_for_a_missing_peer_bar() -> None:
    xm = CrossMarketAttacher()
    xm.add(
        "eurusd", {"2024-01-01T00:00:00+00:00": 1.10, "2024-01-01T00:05:00+00:00": 1.11}
    )
    assert xm.at("2024-01-01T00:05:00+00:00")["xm_eurusd_ret"] == pytest.approx(
        (1.11 - 1.10) / 1.10
    )
    # A bar the peer does not have yields None, never the nearest available.
    assert xm.at("2024-01-01T00:10:00+00:00")["xm_eurusd_ret"] is None


def test_cross_market_step_check_refuses_to_span_a_gap() -> None:
    closes = {
        "2024-01-01T00:00:00+00:00": 100.0,
        "2024-01-01T00:05:00+00:00": 101.0,
        "2024-01-01T02:00:00+00:00": 105.0,  # after a gap
    }
    loose = CrossMarketAttacher()
    loose.add("nas100", closes)
    assert loose.at("2024-01-01T02:00:00+00:00")["xm_nas100_ret"] is not None

    strict = CrossMarketAttacher()
    strict.add("nas100", closes, step_seconds=300)
    # The post-gap bar gets no return: a 115-minute move is not a 5-minute one.
    assert strict.at("2024-01-01T02:00:00+00:00")["xm_nas100_ret"] is None
    assert strict.at("2024-01-01T00:05:00+00:00")["xm_nas100_ret"] is not None


def test_cross_market_reports_coverage_rather_than_assuming_it() -> None:
    xm = CrossMarketAttacher()
    xm.add(
        "eurusd", {"2024-01-01T00:00:00+00:00": 1.10, "2024-01-01T00:05:00+00:00": 1.11}
    )
    for ts in (
        "2024-01-01T00:05:00+00:00",
        "2024-01-01T00:10:00+00:00",
        "2024-01-01T00:15:00+00:00",
        "2024-01-01T00:20:00+00:00",
    ):
        xm.at(ts)
    cov = xm.coverage_as_dict()["eurusd"]
    assert cov["queries"] == 4
    assert cov["hits"] == 1
    assert cov["coverage"] == pytest.approx(0.25)
