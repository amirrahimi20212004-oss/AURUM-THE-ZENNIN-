"""Strategy Lab data layer: loading, provenance, quality, sessions,
chronological splits and holdout governance."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest

from aurum_core.strategy_lab.data.bars import DataError, load_csv, resample
from aurum_core.strategy_lab.data.manifest import (
    DatasetManifest,
    NotResearchEligibleError,
    assert_research_eligible,
    fingerprint_bars,
    load_dataset,
    manifest_path,
    write_manifest,
)
from aurum_core.strategy_lab.data.quality import audit
from aurum_core.strategy_lab.data.sessions import calendar_features, in_session
from aurum_core.strategy_lab.data.splits import (
    HoldoutAlreadyUnlockedError,
    HoldoutLedger,
    HoldoutViolationError,
    partition_view,
)
from aurum_core.strategy_lab.synthetic import (
    SyntheticSpec,
    synthetic_bars,
    synthetic_manifest,
    write_csv,
)


def _csv(tmp_path: Path, text: str, name: str = "d.csv") -> Path:
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_prices_are_parsed_exactly_and_precision_recorded(tmp_path: Path) -> None:
    p = _csv(
        tmp_path,
        "open_time,open,high,low,close,volume\n2024-01-08T14:00:00Z,2051.115,2051.2,2051.0,2051.1,5\n",
    )
    bars = load_csv(
        p,
        instrument="XAUUSD",
        contract_type="spot",
        timeframe_seconds=60,
        volume_type="tick_volume",
    )
    assert bars.price_decimals == 3 and bars.open[0] == 2051.115


def test_missing_volume_raises_unless_opted_in_and_then_is_nan(tmp_path: Path) -> None:
    p = _csv(tmp_path, "timestamp,open,high,low,close\n2024-01-08T14:00:00Z,1,1,1,1\n")
    with pytest.raises(DataError, match="no volume"):
        load_csv(
            p,
            instrument="X",
            contract_type="spot",
            timeframe_seconds=60,
            volume_type="real_volume",
        )
    bars = load_csv(
        p,
        instrument="X",
        contract_type="spot",
        timeframe_seconds=60,
        volume_type="none",
        allow_missing_volume=True,
    )
    assert np.isnan(bars.volume).all() and bars.volume_type == "none"


def test_timezone_naive_timestamps_are_refused(tmp_path: Path) -> None:
    p = _csv(
        tmp_path,
        "timestamp,open,high,low,close,volume\n2024-01-08 14:00:00,1,1,1,1,1\n",
    )
    with pytest.raises(DataError, match="no timezone"):
        load_csv(
            p,
            instrument="X",
            contract_type="spot",
            timeframe_seconds=60,
            volume_type="real_volume",
        )


def test_bid_ask_columns_make_the_series_l2(tmp_path: Path) -> None:
    p = _csv(
        tmp_path,
        "timestamp,open,high,low,close,volume,bid_open,ask_open\n"
        "2024-01-08T14:00:00Z,1.1000,1.1002,1.0999,1.1001,3,1.09995,1.10005\n",
    )
    bars = load_csv(
        p,
        instrument="EURUSD",
        contract_type="spot",
        timeframe_seconds=60,
        volume_type="tick_volume",
    )
    assert (
        bars.data_level == "L2"
        and bars.spread is not None
        and bars.spread[0] == pytest.approx(0.0001)
    )


def test_manifest_fingerprint_detects_changed_data(tmp_path: Path) -> None:
    bars = synthetic_bars(SyntheticSpec(days=3))
    p = write_csv(bars, tmp_path / "s.csv")
    loaded = load_csv(
        p,
        instrument=bars.instrument,
        contract_type="spot",
        timeframe_seconds=300,
        volume_type="real_volume",
    )
    write_manifest(p, loaded, synthetic_manifest(loaded, dataset_id="s", file=p.name))
    _, manifest = load_dataset(p)
    assert manifest.fingerprint == fingerprint_bars(loaded)
    lines = p.read_text().splitlines()
    lines[5] = lines[5].replace(lines[5].split(",")[4], "9999.99")
    p.write_text("\n".join(lines) + "\n")
    with pytest.raises(DataError, match="fingerprint mismatch"):
        load_dataset(p)


def test_unprovenanced_data_is_refused(tmp_path: Path) -> None:
    bars = synthetic_bars(SyntheticSpec(days=2))
    p = write_csv(bars, tmp_path / "n.csv")
    assert not manifest_path(p).exists()
    with pytest.raises(DataError, match="no manifest"):
        load_dataset(p)


@pytest.mark.parametrize("origin", ["synthetic", "sample"])
def test_only_real_market_data_can_be_evidence(origin: str) -> None:
    m = DatasetManifest(
        dataset_id="x",
        instrument="X",
        contract_type="spot",
        provider="p",
        source_origin=origin,  # type: ignore[arg-type]
        timeframe_seconds=60,
        data_level="L1",
        volume_type="none",
        file="x.csv",
        file_format="csv",
        source_timezone="UTC",
        roll_method=None,
        licence="l",
        lineage="l",
    )
    with pytest.raises(NotResearchEligibleError):
        assert_research_eligible(m)


def test_quality_audit_fails_broken_ohlc_and_duplicates() -> None:
    bars = synthetic_bars(SyntheticSpec(days=2))
    broken_high = bars.high.copy()
    broken_high[10] = bars.low[10] - 1
    ts = bars.open_ns.copy()
    ts[20] = ts[19]
    from dataclasses import replace

    report = audit(replace(bars, high=broken_high, open_ns=ts))
    names = {c.name for c in report.checks if c.severity == "FAIL"}
    assert (
        report.status == "FAIL"
        and {"ohlc_consistency", "duplicate_timestamps"} <= names
    )


def test_quality_warns_on_cfd_and_unrolled_futures() -> None:
    bars = synthetic_bars(SyntheticSpec(days=2))
    m = synthetic_manifest(bars, dataset_id="x")
    from dataclasses import replace

    futures = audit(bars, replace(m, contract_type="futures"))
    cfd = audit(bars, replace(m, contract_type="cfd"))
    assert any(
        c.name == "futures_roll_method" and c.severity == "WARN" for c in futures.checks
    )
    assert any(c.name == "cfd_not_futures" for c in cfd.checks)


def test_resample_aggregates_without_padding() -> None:
    bars = synthetic_bars(SyntheticSpec(days=1, timeframe_seconds=60))
    five = resample(bars, 300)
    assert len(five) == len(bars) // 5
    assert five.high[0] == bars.high[:5].max() and five.low[0] == bars.low[:5].min()
    assert five.open[0] == bars.open[0] and five.close[0] == bars.close[4]


def _at(iso: str) -> np.ndarray:
    return np.asarray(
        [int(datetime.fromisoformat(iso).astimezone(UTC).timestamp()) * 10**9],
        dtype=np.int64,
    )


def test_sessions_follow_dst_in_both_zones() -> None:
    from dataclasses import replace

    base = synthetic_bars(SyntheticSpec(days=1))
    for iso, session, expected in [
        ("2024-01-08T14:30:00+00:00", "ny_cash", True),  # 09:30 EST
        ("2024-01-08T13:30:00+00:00", "ny_cash", False),
        ("2024-07-08T13:30:00+00:00", "ny_cash", True),  # 09:30 EDT
        ("2024-01-08T08:00:00+00:00", "london", True),  # 08:00 GMT
        ("2024-07-08T07:00:00+00:00", "london", True),  # 08:00 BST
        ("2024-07-08T06:59:00+00:00", "london", False),
    ]:
        one = replace(base.slice(0, 1), open_ns=_at(iso))
        assert bool(in_session(calendar_features(one), session)[0]) is expected, (
            iso,
            session,
        )


def test_trading_day_rolls_at_17_new_york() -> None:
    from dataclasses import replace

    base = synthetic_bars(SyntheticSpec(days=1)).slice(0, 1)
    before = calendar_features(
        replace(base, open_ns=_at("2024-01-08T21:59:00+00:00"))
    ).trading_day[0]
    after = calendar_features(
        replace(base, open_ns=_at("2024-01-08T22:00:00+00:00"))
    ).trading_day[0]
    assert after == before + 1


def test_split_plan_is_fixed_once_and_views_never_reach_past_their_end(
    tmp_path: Path,
) -> None:
    bars = synthetic_bars(SyntheticSpec(days=100))
    ledger = HoldoutLedger(tmp_path / "h.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key="K")
    again = ledger.get_or_create_plan(bars.slice(0, 1000), instrument_key="K")
    assert again == plan
    dev = partition_view(bars, plan, "development")
    val = partition_view(bars, plan, "validation")
    assert int(dev.bars.open_ns[-1]) < plan.dev_end_ns
    assert int(val.bars.open_ns[-1]) < plan.validation_end_ns
    assert int(val.bars.open_ns[val.decision_start_index]) >= plan.dev_end_ns
    with pytest.raises(HoldoutViolationError):
        partition_view(bars, plan, "holdout")


@pytest.mark.parametrize(
    "who", ["", "claude", "AI", "agent", "research_loop", "scheduler"]
)
def test_holdout_unlock_refuses_non_humans(tmp_path: Path, who: str) -> None:
    ledger = HoldoutLedger(tmp_path / "h.jsonl")
    with pytest.raises(HoldoutViolationError):
        ledger.record_unlock(
            family_id="F",
            instrument_key="K",
            reviewer_identity=who,
            reason="a sufficiently long human-written reason",
        )


def test_holdout_opens_once_and_is_consumed_once(tmp_path: Path) -> None:
    bars = synthetic_bars(SyntheticSpec(days=100))
    ledger = HoldoutLedger(tmp_path / "h.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key="K")
    unlock = ledger.record_unlock(
        family_id="F",
        instrument_key="K",
        reviewer_identity="Amir Rahimi",
        reason="validation PROMISING and replicated on a second instrument",
    )
    with pytest.raises(HoldoutAlreadyUnlockedError):
        ledger.record_unlock(
            family_id="F",
            instrument_key="K",
            reviewer_identity="Amir Rahimi",
            reason="trying again with different parameters",
        )
    view = partition_view(bars, plan, "holdout", unlock=unlock)
    assert int(view.bars.open_ns[view.decision_start_index]) >= plan.validation_end_ns
    ledger.record_consumption(unlock, experiment_id="exp-1")
    assert ledger.is_consumed(unlock)
    with pytest.raises(HoldoutAlreadyUnlockedError):
        ledger.record_consumption(unlock, experiment_id="exp-2")
    assert ledger.summary() == {
        "split_plans": 1,
        "holdout_unlocks": 1,
        "holdouts_consumed": 1,
    }
