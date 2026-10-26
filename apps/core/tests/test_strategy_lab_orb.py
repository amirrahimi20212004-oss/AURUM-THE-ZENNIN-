"""P836-ORB: conditional opening-range breakout (docs/85 §6).

Mechanics are checked on synthetic bars *labelled* NQ (engineering only:
no number here is a NASDAQ result). The guard tests prove the branch
refuses gold rather than relabelling it.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from aurum_core.strategy_lab.data.sessions import SESSIONS
from aurum_core.strategy_lab.orchestration.plans import PLANS
from aurum_core.strategy_lab.registry.catalog import CATALOG_BY_ID
from aurum_core.strategy_lab.strategies import GENERATORS, StrategyContext
from aurum_core.strategy_lab.strategies.base import InstrumentMismatchError
from aurum_core.strategy_lab.synthetic import SyntheticSpec, synthetic_bars

GEN = GENERATORS["orb_conditional"]
BARS = replace(
    synthetic_bars(SyntheticSpec(days=40, timeframe_seconds=60, seed=17)),
    instrument="NQ",
)
CTX = StrategyContext(BARS)
OPEN = SESSIONS["ny_cash"].start_minute


def _run(**params: object):  # type: ignore[no-untyped-def]
    return GEN.fn(CTX, GEN.resolve(params)).signals


def _session_start(i: int) -> int:
    """Index of the 09:30 bar of the session containing bar i."""
    j = i
    while int(CTX.cal.ny_minute[j]) != OPEN or CTX.cal.ny_date[j] != CTX.cal.ny_date[i]:
        j -= 1
    return j


def test_refuses_gold_instead_of_relabelling_it() -> None:
    gold = StrategyContext(replace(BARS, instrument="XAU/USD"))
    with pytest.raises(InstrumentMismatchError, match="P836-ORB"):
        GEN.fn(gold, GEN.resolve({}))
    assert CATALOG_BY_ID["P836-ORB"].required_instruments == ("NQ",)


@pytest.mark.parametrize("minutes", [5, 15, 30])
def test_immediate_mode_brackets_the_true_opening_range(minutes: int) -> None:
    signals = _run(range_minutes=minutes, entry_mode="immediate")
    assert signals
    tick = CTX.tick()
    for s in signals:
        start = _session_start(s.decision_index)
        assert (
            s.decision_index == start + minutes - 1
        )  # decided when the range completes
        hi = float(BARS.high[start : start + minutes].max())
        lo = float(BARS.low[start : start + minutes].min())
        assert s.entry_type == "stop" and s.oco_group is not None
        if s.direction == 1:
            assert s.entry_price == pytest.approx(hi + tick)
            assert s.stop_price == pytest.approx(lo - tick)
        else:
            assert s.entry_price == pytest.approx(lo - tick)
            assert s.stop_price == pytest.approx(hi + tick)
        notes = dict(s.annotations)
        assert notes["orb.breakout_minute"] == minutes
        assert notes["orb.range_atr"] > 0


def test_close_confirmation_takes_the_first_close_outside_the_range() -> None:
    signals = _run(range_minutes=15, entry_mode="close_confirm")
    assert signals
    for s in signals:
        start = _session_start(s.decision_index)
        hi = float(BARS.high[start : start + 15].max())
        lo = float(BARS.low[start : start + 15].min())
        c = BARS.close
        assert s.entry_type == "market"
        assert (
            (c[s.decision_index] > hi)
            if s.direction == 1
            else (c[s.decision_index] < lo)
        )
        between = c[start + 15 : s.decision_index]
        assert (
            (between <= hi) & (between >= lo)
        ).all()  # nothing closed outside earlier
    days = [int(CTX.cal.ny_date[s.decision_index]) for s in signals]
    assert len(days) == len(set(days))  # one trade per day


def test_retest_rests_a_limit_at_the_broken_level() -> None:
    confirm = {
        (s.decision_index, s.direction) for s in _run(entry_mode="close_confirm")
    }
    for s in _run(entry_mode="retest"):
        assert (s.decision_index, s.direction) in confirm
        start = _session_start(s.decision_index)
        level = (
            float(BARS.high[start : start + 15].max()) + CTX.tick()
            if s.direction == 1
            else float(BARS.low[start : start + 15].min()) - CTX.tick()
        )
        assert s.entry_type == "limit" and s.entry_price == pytest.approx(level)
        assert s.valid_bars <= GEN.defaults["retest_bars"]


def test_momentum_mode_is_a_strict_subset_of_close_confirmation() -> None:
    confirm = {
        (s.decision_index, s.direction) for s in _run(entry_mode="close_confirm")
    }
    loose = {
        (s.decision_index, s.direction)
        for s in _run(
            entry_mode="momentum", momentum_body_atr=0.0, momentum_close_frac=1.0
        )
    }
    strict = {
        (s.decision_index, s.direction)
        for s in _run(
            entry_mode="momentum", momentum_body_atr=0.3, momentum_close_frac=0.2
        )
    }
    assert loose == confirm
    assert strict < confirm


def test_midpoint_stop_option() -> None:
    for s in _run(entry_mode="immediate", stop="mid"):
        start = _session_start(s.decision_index)
        mid = (
            float(BARS.high[start : start + 15].max())
            + float(BARS.low[start : start + 15].min())
        ) / 2
        assert s.stop_price == pytest.approx(mid - s.direction * CTX.tick())


def test_es_alignment_is_attached_only_when_an_es_series_exists() -> None:
    assert all("orb.aux_momentum_aligned" not in dict(s.annotations) for s in _run())
    es = replace(
        synthetic_bars(SyntheticSpec(days=40, timeframe_seconds=60, seed=18)),
        instrument="ES",
    )
    ctx = StrategyContext(BARS, aux={"es": es})
    signals = GEN.fn(ctx, GEN.resolve({"entry_mode": "close_confirm"})).signals
    values = [dict(s.annotations)["orb.aux_momentum_aligned"] for s in signals]
    assert values and all(np.isfinite(values))


def test_plan_covers_the_required_exits_and_variants() -> None:
    plan = PLANS["P836-ORB"]
    targets = sorted(e.target_r for e in plan.exit_grid if e.target_r is not None)
    holds = sorted(e.hold_minutes for e in plan.exit_grid if e.hold_minutes is not None)
    assert targets == [1.0, 1.5, 2.0, 3.0]
    assert holds == [15, 30, 60, 120]
    variants = plan.stage1_variants()
    assert {(v["range_minutes"], v["entry_mode"]) for v in variants} == {
        (m, e)
        for m in (5, 15, 30)
        for e in ("immediate", "close_confirm", "retest", "momentum")
    }


def test_run_experiment_blocks_orb_on_non_nasdaq_data(tmp_path: Path) -> None:
    from dataclasses import asdict

    from aurum_core.strategy_lab.data.bars import load_csv
    from aurum_core.strategy_lab.data.manifest import write_manifest
    from aurum_core.strategy_lab.engine.orders import CostModel
    from aurum_core.strategy_lab.orchestration.experiment import (
        DatasetRef,
        ExperimentBlockedError,
        ExperimentSpec,
        run_experiment,
    )
    from aurum_core.strategy_lab.synthetic import synthetic_manifest, write_csv

    bars = synthetic_bars(
        SyntheticSpec(days=20, timeframe_seconds=300, seed=3), instrument="XAU/USD"
    )
    path = write_csv(bars, tmp_path / "x.csv")
    loaded = load_csv(
        path,
        instrument="XAU/USD",
        contract_type="spot",
        timeframe_seconds=300,
        volume_type="real_volume",
    )
    m = write_manifest(
        path, loaded, synthetic_manifest(loaded, dataset_id="x", file=path.name)
    )
    spec = ExperimentSpec(
        strategy_id="P836-ORB",
        generator_id="orb_conditional",
        params={},
        exit_policy={"target_r": 2.0},
        cost=asdict(
            CostModel(
                name="c", spread=0.3, slippage_per_side=0.05, commission_per_side=0.0
            )
        ),
        dataset=DatasetRef(
            path=str(path),
            fingerprint=m.fingerprint,
            dataset_id="x",
            instrument_key="x",
        ),
        partition="development",
        family_id="ENGINEERING::P836-ORB@x",
        engineering_mode=True,
    )
    with pytest.raises(ExperimentBlockedError, match="refusing 'XAU/USD'"):
        run_experiment(spec, state_dir=tmp_path / "state")
