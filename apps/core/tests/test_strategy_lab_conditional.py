"""P836 conditional edge discovery and recency study (docs/85 §4-§5).

Pure tests on hand-built trade tables (the analysis never sees bars), plus
end-to-end governed runs on clearly labelled synthetic engineering data.
None of these numbers is market evidence.
"""

from __future__ import annotations

from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pytest

from aurum_core.strategy_lab.conditional import analysis as ca
from aurum_core.strategy_lab.conditional import recency as rc
from aurum_core.strategy_lab.conditional.features import (
    PREV_DAY_DIRECTION_NAMES,
    SESSION_NAMES,
    ConditionTable,
)

DAY = 86_400 * 1_000_000_000


def _table(
    n: int,
    seed: int,
    *,
    effect: float = 0.0,
    flip_after: int | None = None,
    base: float = -0.1,
    per_day: float = 4.0,
) -> ConditionTable:
    """`n` trades, ~4 per trading day. With `effect`, trades whose
    `signal` feature is in its top third earn +effect R on average; with
    `flip_after`, the effect has the opposite sign before that trade."""
    rng = np.random.Generator(np.random.PCG64(seed))
    start = (
        (np.arange(n) * DAY / per_day).astype(np.int64) + 1_640_995_200 * 1_000_000_000
    ).astype(np.int64)
    end = start + DAY // 8
    signal = rng.normal(size=n)
    top = signal > np.quantile(signal, 2 / 3)
    sign = np.ones(n)
    if flip_after is not None:
        sign[:flip_after] = -1.0
    mean = base + np.where(top, effect * sign, 0.0)
    r_net = mean + rng.normal(scale=1.0, size=n)
    cost = np.full(n, 0.08)
    numeric = {"signal": signal}
    for k in range(4):
        numeric[f"noise_{k}"] = rng.normal(size=n)
    categorical = {
        "session": rng.integers(0, len(SESSION_NAMES), size=n),
        "ny_hour": rng.integers(0, 24, size=n),
        "prev_day_direction_aligned": rng.integers(1, 4, size=n),
    }
    keys = tuple(rng.choice(["trend_up|vol_high", "no_trend|vol_low"], size=n).tolist())
    return ConditionTable(
        start_ns=start,
        end_ns=end,
        r_net=r_net,
        r_gross=r_net + cost,
        direction=np.ones(n, dtype=np.int64),
        decision_index=np.arange(n, dtype=np.int64),
        numeric=numeric,
        categorical={k: v.astype(np.int64) for k, v in categorical.items()},
        category_names={
            "session": SESSION_NAMES,
            "ny_hour": tuple(f"{h:02d}" for h in range(24)),
            "prev_day_direction_aligned": PREV_DAY_DIRECTION_NAMES,
        },
        regime_key=keys,
    )


def _by_name(result: dict) -> dict:
    return {f["name"]: f for f in result["filters"]}


def test_planted_condition_is_found_out_of_sample_and_noise_is_not() -> None:
    result = ca.analyse(_table(2400, 1, effect=0.8), seed=3)
    filters = _by_name(result)
    planted = filters["signal"]
    assert planted["status"] == "PROMISING", planted["reasons"]
    assert planted["improvement_r"] > 0.3
    assert planted["random_filter_p"] < 0.01
    assert all(c.startswith("T3") for c in planted["fold_choices"])
    for k in range(4):
        assert filters[f"noise_{k}"]["status"] != "PROMISING"
    assert result["best"] in ("signal", "model:ridge_expectancy")
    # Unconditionally the strategy loses: the edge exists only conditionally.
    assert result["unconditional"]["mean_r"] < 0.2


@pytest.mark.parametrize("seed", [11, 12, 13])
def test_pure_noise_produces_no_promising_filter(seed: int) -> None:
    result = ca.analyse(_table(1500, seed, effect=0.0, base=0.0), seed=seed)
    assert result["best"] is None
    assert not [f for f in result["filters"] if f["status"] == "PROMISING"]


def test_no_trade_is_honoured_when_nothing_clears_the_floor() -> None:
    result = ca.analyse(_table(1200, 5, effect=0.0, base=-0.6), seed=5)
    filters = _by_name(result)
    assert filters["signal"]["no_trade_everywhere"] is True
    assert set(filters["signal"]["fold_choices"]) == {ca.NO_TRADE}
    assert filters["signal"]["status"] == "FAILED"
    assert filters["model:ridge_expectancy"]["n_taken"] == 0


def test_fold_rules_never_see_their_own_test_trades() -> None:
    """Rewriting the last fold's feature values changes which of its trades
    are taken, but not the rule (edges, chosen bucket) fitted for it."""
    table = _table(1800, 2, effect=0.8)
    folds = ca.folds_for(table)
    last = folds[-1].test
    before = ca.run_condition(table, "signal", folds)
    poisoned = dict(table.numeric)
    values = poisoned["signal"].copy()
    values[last] = -values[last] * 10
    poisoned["signal"] = values
    after = ca.run_condition(replace(table, numeric=poisoned), "signal", folds)
    assert before.choices == after.choices
    assert not np.array_equal(before.taken[last], after.taken[last])


def test_walk_forward_trains_only_on_trades_closed_before_the_fold() -> None:
    table = _table(1200, 4)
    for fold in ca.folds_for(table):
        assert (
            table.end_ns[fold.train].max()
            < table.start_ns[fold.test].min() - ca.DEFAULT_EMBARGO_NS
        )


def test_cost_scaling_is_anchored_at_net_and_gross() -> None:
    table = _table(300, 6)
    assert np.allclose(ca.cost_scaled(table, 1.0), table.r_net)
    assert np.allclose(ca.cost_scaled(table, 0.0), table.r_gross)
    assert np.allclose(ca.cost_scaled(table, 2.0), table.r_net - 0.08)


def test_frozen_filter_round_trip() -> None:
    dev = _table(1500, 7, effect=0.8)
    val = _table(600, 8, effect=0.8)
    frozen = ca.fit_frozen(dev, "signal")
    keep = ca.apply_frozen(frozen, val)
    assert 0.2 < keep.mean() < 0.45
    assert val.r_net[keep].mean() > val.r_net.mean()
    ridge = ca.fit_frozen(dev, "model:ridge_expectancy")
    assert ca.describe_frozen(ridge)["coefficients"]["signal"] > 0


def test_descriptive_section_is_labelled_in_sample() -> None:
    desc = ca.describe(_table(600, 9))
    assert desc["label"].startswith("DESCRIPTIVE, IN-SAMPLE")


def test_spearman_handles_ties_and_constant_input() -> None:
    x = np.asarray([1.0, 1.0, 2.0, 3.0] * 5)
    assert ca.spearman(x, x) == pytest.approx(1.0)
    assert ca.spearman(np.ones(20), x) is None


# --------------------------------------------------------------- recency
def test_recency_study_shape_and_nested_selection_uses_only_the_past() -> None:
    table = _table(2400, 21, effect=0.6)
    study = rc.recency_study(table, seed=1)
    assert set(study["schemes"]) == {*rc.schemes(), "nested_selected"}
    assert (
        study["nested_choices"][: rc.MIN_INNER_BLOCKS] == ["long"] * rc.MIN_INNER_BLOCKS
    )
    # Changing outcomes in the final month cannot change any earlier choice.
    last_month = rc.month_blocks(table)[-1].test
    r = table.r_net.copy()
    r[last_month] = r[last_month] + 50.0
    altered = rc.recency_study(replace(table, r_net=r, r_gross=r + 0.08), seed=1)
    assert altered["nested_choices"][:-1] == study["nested_choices"][:-1]
    for name, row in study["schemes"].items():
        if name != "long":
            assert "vs_long_p_holm" in row


def test_short_windows_take_no_trade_without_enough_history() -> None:
    table = _table(400, 22, effect=0.6)  # ~3.3 months of trades
    study = rc.recency_study(table, seed=1)
    assert "blocked" in study


def test_recent_window_adapts_to_a_regime_flip() -> None:
    """The condition's effect reverses two-thirds of the way through.
    Long history averages the two regimes; a 6-month window follows the
    new one. Planted, so the comparison has a known right answer."""
    n = 3600
    table = _table(n, 23, effect=0.9, flip_after=n // 3)
    study = rc.recency_study(table, seed=2)
    rows = study["schemes"]
    assert rows["rolling_6m"]["total_r_filtered"] > rows["long"]["total_r_filtered"]


@pytest.mark.parametrize("seed", [31, 32, 33])
def test_abstaining_from_a_losing_strategy_is_not_beating_long_history(
    seed: int,
) -> None:
    """E4: against a strategy that loses on costs, a scheme that mostly
    takes NO TRADE "wins" on total R. That is not predictive skill, so it
    never counts as beating long history."""
    study = rc.recency_study(_table(2400, seed, effect=0.0, base=-0.15), seed=seed)
    assert study["comparison_allowed"] is True
    for name, row in study["schemes"].items():
        assert not row.get("beats_long"), (name, row)
        assert 0.0 <= row["abstention_share"] <= 1.0


@pytest.mark.parametrize(("per_day", "seed"), [(0.4, 45), (0.5, 49)])
def test_a_scheme_that_never_trades_does_not_beat_long(
    per_day: float, seed: int
) -> None:
    """E4 reproduced: sparse trades leave a 3-month window below the
    training minimum in every block, so it always abstains; against a losing
    strategy the v1 rule called that "beating long history" (Holm p < 0.05)."""
    study = rc.recency_study(
        _table(int(per_day * 900), seed, effect=0.0, base=-0.3, per_day=per_day),
        seed=seed,
    )
    row = study["schemes"]["rolling_3m"]
    assert row["abstention_share"] == 1.0 and row["n_taken"] == 0
    assert row["vs_long_p_holm"] < 0.05 and row["vs_long_mean_block_diff_r"] > 0
    assert row["beats_long"] is False


def test_comparison_refused_with_too_few_blocks() -> None:
    study = rc.recency_study(_table(1400, 34, effect=0.8), seed=1)
    assert "blocked" not in study and study["n_blocks"] < rc.MIN_BLOCKS_FOR_COMPARISON
    assert study["comparison_allowed"] is False
    assert not any(r.get("beats_long") for r in study["schemes"].values())


# ------------------------------------------------- governed end-to-end runs
def _engineering_ref(tmp_path: Path, seed: int):  # type: ignore[no-untyped-def]
    from aurum_core.strategy_lab.data.bars import load_csv
    from aurum_core.strategy_lab.data.manifest import write_manifest
    from aurum_core.strategy_lab.orchestration.experiment import DatasetRef
    from aurum_core.strategy_lab.synthetic import (
        SyntheticSpec,
        synthetic_bars,
        synthetic_manifest,
        write_csv,
    )

    bars = synthetic_bars(SyntheticSpec(days=200, seed=seed), instrument="SYN")
    path = write_csv(bars, tmp_path / "syn.csv")
    loaded = load_csv(
        path,
        instrument="SYN",
        contract_type="spot",
        timeframe_seconds=300,
        volume_type="real_volume",
    )
    done = write_manifest(
        path, loaded, synthetic_manifest(loaded, dataset_id="SYN", file=path.name)
    )
    return DatasetRef(
        path=str(path),
        fingerprint=done.fingerprint,
        dataset_id="SYN",
        instrument_key="SYN|spot|syn",
    )


def _cost() -> dict:
    from aurum_core.strategy_lab.engine.orders import CostModel

    return asdict(
        CostModel(name="c", spread=0.3, slippage_per_side=0.05, commission_per_side=0.0)
    )


def test_conditional_and_recency_run_as_governed_experiments(tmp_path: Path) -> None:
    from aurum_core.strategy_lab.orchestration.experiment import (
        ENGINEERING_PREFIX,
        ExperimentBlockedError,
        ExperimentSpec,
        run_experiment,
    )

    ref = _engineering_ref(tmp_path, 31)
    base = {
        "generator_id": "ts_momentum",
        "params": {"lookback": 6, "threshold_atr": 0.5},
        "exit_policy": {"max_hold_bars": 12},
    }
    spec = ExperimentSpec(
        strategy_id="QUANT-03",
        generator_id="conditional_edge",
        params={"base": base, "n_folds": 5},
        exit_policy={},
        cost=_cost(),
        dataset=ref,
        partition="development",
        family_id=f"{ENGINEERING_PREFIX}COND::QUANT-03@SYN",
        engineering_mode=True,
    )
    dev = run_experiment(spec, state_dir=tmp_path / "state")
    assert dev["verdict"]["engineering_only"] is True
    assert dev["conditional"]["n_trades"] >= 100
    assert "vwap_distance_aligned" not in dev["conditional"]["unavailable_conditions"]
    names = {f["name"] for f in dev["conditional"]["filters"]}
    assert {"momentum_12_aligned", "session", "model:ridge_expectancy"} <= names
    # On a random walk nothing should be PROMISING; whatever the result, the
    # single validation look is a frozen filter, never a re-fit.
    val = run_experiment(
        replace(
            spec, partition="validation", params={**spec.params, "filter": "session"}
        ),
        state_dir=tmp_path / "state",
    )
    assert val["conditional_validation"]["frozen_on"] == "entire development partition"
    assert val["conditional_validation"]["filter"]["name"] == "session"

    rec = run_experiment(
        replace(
            spec,
            generator_id="recency_study",
            family_id=f"{ENGINEERING_PREFIX}RECENCY::QUANT-03@SYN",
        ),
        state_dir=tmp_path / "state",
    )
    assert rec["verdict"]["eligible_for_next_stage"] is False
    assert "never promotes" in rec["verdict"]["reasons"][0]

    with pytest.raises(ExperimentBlockedError):
        run_experiment(replace(spec, partition="holdout"), state_dir=tmp_path / "state")
    with pytest.raises(ExperimentBlockedError, match="development-only"):
        run_experiment(
            replace(spec, generator_id="recency_study", partition="validation"),
            state_dir=tmp_path / "state",
        )


def test_p836_identity_tracks_analysis_versions(tmp_path: Path) -> None:
    from aurum_core.strategy_lab.orchestration.experiment import ExperimentSpec

    ref = _engineering_ref(tmp_path, 32)
    spec = ExperimentSpec(
        strategy_id="QUANT-03",
        generator_id="conditional_edge",
        params={"base": {}},
        exit_policy={},
        cost=_cost(),
        dataset=ref,
        partition="development",
        family_id="ENGINEERING::COND::x",
        engineering_mode=True,
    )
    assert spec.identity()["p836_versions"] == [
        "conditions-v1",
        ca.ANALYSIS_VERSION,
        rc.RECENCY_VERSION,
    ]
    assert (
        spec.experiment_id != replace(spec, generator_id="recency_study").experiment_id
    )
