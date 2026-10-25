"""Strategy Lab ML framework, pairs engine, portfolio/prop-firm analysis
and reporting."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from aurum_core.strategy_lab.engine.orders import CostModel
from aurum_core.strategy_lab.engine.pairs import PairsParams, simulate_pairs
from aurum_core.strategy_lab.engine.simulator import Trade
from aurum_core.strategy_lab.ml.cv import purged_kfold, walk_forward_blocks
from aurum_core.strategy_lab.ml.meta import run_meta
from aurum_core.strategy_lab.ml.models import LogisticRegression
from aurum_core.strategy_lab.ml.selector import walk_forward_select
from aurum_core.strategy_lab.orchestration.experiment import DatasetRef
from aurum_core.strategy_lab.portfolio.analysis import (
    PortfolioGovernanceError,
    StrategyTrades,
    analyse,
    equity_path,
)
from aurum_core.strategy_lab.portfolio.prop_firm import AccountRules, evaluate
from aurum_core.strategy_lab.synthetic import SyntheticSpec, synthetic_bars

H = 3600 * 10**9


def test_purged_kfold_never_trains_on_overlapping_labels() -> None:
    start = np.arange(200, dtype=np.int64) * H
    end = start + 5 * H  # each label spans 5 hours: neighbours overlap
    for fold in purged_kfold(start, end, n_folds=5, embargo_ns=2 * H):
        t0, t1 = start[fold.test].min(), end[fold.test].max()
        tr_s, tr_e = start[fold.train], end[fold.train]
        assert not np.any(
            (tr_s <= t1) & (tr_e >= t0)
        ), "a training label overlaps the test span"
        assert not np.any((tr_s > t1) & (tr_s <= t1 + 2 * H)), "embargo violated"
        assert fold.purged > 0


def test_walk_forward_trains_only_on_completed_past_labels() -> None:
    start = np.arange(300, dtype=np.int64) * H
    end = start + 3 * H
    for fold in walk_forward_blocks(start, end, n_blocks=5, min_train=20):
        assert end[fold.train].max() < start[fold.test].min()


def test_logistic_regression_is_deterministic_and_learns_a_planted_sign() -> None:
    rng = np.random.Generator(np.random.PCG64(0))
    x = rng.normal(size=(2000, 3))
    y = (rng.random(2000) < 1 / (1 + np.exp(-(1.5 * x[:, 0] - 0.5 * x[:, 2])))).astype(
        float
    )
    a = LogisticRegression(l2=1.0).fit(x, y)
    b = LogisticRegression(l2=1.0).fit(x, y)
    assert a.coef is not None and b.coef is not None
    assert np.array_equal(a.coef, b.coef)
    assert a.coef[1] > 0.5 and a.coef[3] < -0.1


def _trades_with_feature(n: int, seed: int) -> tuple[list[Trade], np.ndarray]:
    rng = np.random.Generator(np.random.PCG64(seed))
    feature = rng.normal(size=n)
    win = rng.random(n) < 1 / (1 + np.exp(-2.0 * feature))
    r = np.where(win, 1.0, -1.0) - 0.05
    trades = [
        Trade(
            i,
            i,
            1,
            "",
            i,
            i * H,
            1.0,
            0.9,
            0.1,
            i,
            i * H + H // 2,
            1.0,
            "time",
            float(r[i]),
            float(r[i]),
            float(r[i]) + 0.05,
            False,
            1,
            0.0,
            0.0,
        )
        for i in range(n)
    ]
    noise = rng.normal(size=(n, 2))
    return trades, np.column_stack([feature, noise])


def test_meta_labelling_beats_take_all_only_when_the_feature_is_informative() -> None:
    trades, x = _trades_with_feature(1500, 1)
    results, info = run_meta(
        trades, x, model_names=["logistic"], n_folds=5, embargo_ns=H, seed=7
    )
    by = {r.model: r.metrics for r in results}
    assert by["logistic"]["mean_r_taken"] > by["take_all"]["mean_r_all"] + 0.1
    assert by["logistic"]["random_filter_p"] < 0.05
    assert by["no_trade"]["n_taken"] == 0
    assert "calibration" in by["logistic"] and info["n_folds"] == 5
    noise_x = np.random.Generator(np.random.PCG64(9)).normal(size=x.shape)
    noise_results, _ = run_meta(
        trades, noise_x, model_names=["logistic"], n_folds=5, embargo_ns=H, seed=7
    )
    noisy = {r.model: r.metrics for r in noise_results}["logistic"]
    assert noisy["random_filter_p"] is None or noisy["random_filter_p"] > 0.01


def test_selector_cannot_see_the_day_it_is_choosing_for() -> None:
    rng = np.random.Generator(np.random.PCG64(3))
    days = 400
    x = rng.normal(size=(days, 2))
    # Strategy 0 pays when today's feature is positive; strategy 1 is noise.
    r = np.column_stack([np.where(x[:, 0] > 0, 1.0, -1.0), rng.normal(size=days)])
    sel = walk_forward_select(x, r, ["informative", "noise"], min_train_days=60)
    assert (
        sel.summary["selector_total_r"]
        > sel.summary["standalone_total_r"]["informative"]
    )
    assert (
        sel.summary["hindsight_upper_bound_total_r"] >= sel.summary["selector_total_r"]
    )
    assert (sel.choice[:61] == -1).all()  # no decisions before enough history


def test_pairs_engine_charges_both_legs_and_finds_planted_reversion() -> None:
    a = synthetic_bars(SyntheticSpec(days=40, seed=1))
    b_close = a.close * np.exp(0.002 * np.sin(np.arange(len(a)) / 15.0))
    from dataclasses import replace

    b = replace(
        a,
        instrument="B",
        open=np.r_[b_close[0], b_close[:-1]],
        close=b_close,
        high=np.maximum(b_close, np.r_[b_close[0], b_close[:-1]]),
        low=np.minimum(b_close, np.r_[b_close[0], b_close[:-1]]),
    )
    zero = CostModel(
        name="z", spread=0.0, slippage_per_side=0.0, commission_per_side=0.0
    )
    costly = CostModel(
        name="c", spread=1.0, slippage_per_side=0.2, commission_per_side=0.0
    )
    p = PairsParams(
        lookback=200, entry_z=1.5, exit_z=0.3, stop_z=4.0, max_hold_bars=100
    )
    free, _ = simulate_pairs(
        a,
        b,
        p,
        zero,
        zero,
        decision_start_ns=int(a.open_ns[0]),
        end_ns=int(a.open_ns[-1]) + 1,
    )
    paid, _ = simulate_pairs(
        a,
        b,
        p,
        costly,
        costly,
        decision_start_ns=int(a.open_ns[0]),
        end_ns=int(a.open_ns[-1]) + 1,
    )
    assert free.trades and np.mean([t.r_gross for t in free.trades]) > 0
    assert np.mean([t.r_net for t in paid.trades]) < np.mean(
        [t.r_net for t in free.trades]
    )


def _st(name: str, status: str, r: list[float]) -> StrategyTrades:
    days = np.arange(len(r)) + 19_000
    entry = days * 86_400 * 10**9 + 14 * H
    return StrategyTrades(
        name,
        status,
        entry.astype(np.int64),
        (entry + H).astype(np.int64),
        np.asarray(r),
    )


def test_portfolio_analysis_is_downstream_of_validation() -> None:
    a = _st("A", "INCONCLUSIVE", [1.0, -1.0] * 30)
    with pytest.raises(PortfolioGovernanceError):
        analyse([a])
    out = analyse([a, _st("B", "PROMISING", [0.5] * 60)], exploratory=True)
    assert out["banner"].startswith("EXPLORATORY") and "0.25%" in out["risk_scenarios"]


def test_equity_path_compounds_fixed_fractional_risk() -> None:
    path = equity_path(np.asarray([1.0, -1.0]), 0.01)
    assert path["final_equity_multiple"] == pytest.approx(1.01 * 0.99, abs=1e-4)
    assert path["max_drawdown_pct"] == pytest.approx(1.0, abs=1e-3)


def test_prop_firm_rules_must_be_sourced_and_are_applied() -> None:
    kw = {
        "firm": "F",
        "plan": "P",
        "account_size": 100_000,
        "profit_target_pct": 8.0,
        "max_daily_loss_pct": 5.0,
        "max_total_loss_pct": 10.0,
        "trailing_drawdown": False,
        "min_trading_days": 3,
        "max_days": 60,
        "consistency_max_day_share": None,
        "fee": 100.0,
    }
    with pytest.raises(ValueError, match="source"):
        AccountRules(source="", verified_on="", **kw)  # type: ignore[arg-type]
    rules = AccountRules(source="firm website, section 3", verified_on="2026-10-25", **kw)  # type: ignore[arg-type]
    always_up = evaluate(np.full(100, 1.0), rules, risk_per_trade_pct=1.0, n_paths=200)
    assert always_up["p_pass"] == 1.0 and always_up["median_days_to_pass"] == 8.0
    no_overnight = AccountRules(source="s", verified_on="d", overnight_allowed=False, **kw)  # type: ignore[arg-type]
    assert (
        evaluate(
            np.full(100, 1.0),
            no_overnight,
            risk_per_trade_pct=1.0,
            holds_overnight=True,
        )["compatible"]
        is False
    )


def test_reports_separate_engineering_rows_and_render(tmp_path: Path) -> None:
    from aurum_core.strategy_lab.reporting import (
        collect,
        render_dashboard,
        render_findings,
        write_reports,
    )

    data = collect(tmp_path / "empty-state")
    html = render_dashboard(data)
    assert (
        "Strategies registered" in html
        and "No experiments yet" in html
        and "BLOCKED" in html
    )
    assert "no experiments have run on real-market data" in render_findings(data)
    paths = write_reports(tmp_path / "empty-state")
    assert paths["dashboard"].exists() and paths["findings"].exists()


def _engineering_ref(
    tmp_path: Path, name: str, seed: int, persistence: float = 0.3
) -> DatasetRef:
    from dataclasses import replace as _replace

    from aurum_core.strategy_lab.data.bars import load_csv
    from aurum_core.strategy_lab.data.manifest import write_manifest
    from aurum_core.strategy_lab.synthetic import synthetic_manifest, write_csv

    bars = synthetic_bars(
        SyntheticSpec(days=120, seed=seed, persistence=persistence), instrument=name
    )
    path = write_csv(bars, tmp_path / f"{name}.csv")
    loaded = load_csv(
        path,
        instrument=name,
        contract_type="spot",
        timeframe_seconds=300,
        volume_type="real_volume",
    )
    done = write_manifest(
        path,
        loaded,
        _replace(synthetic_manifest(loaded, dataset_id=name, file=path.name)),
    )
    return DatasetRef(
        path=str(path),
        fingerprint=done.fingerprint,
        dataset_id=name,
        instrument_key=f"{name}|spot|syn",
    )


def test_ml_meta_selector_and_pairs_run_as_governed_experiments(tmp_path: Path) -> None:
    from dataclasses import asdict
    from dataclasses import replace as _replace

    from aurum_core.strategy_lab.orchestration.experiment import (
        ENGINEERING_PREFIX,
        ExperimentSpec,
        run_experiment,
    )

    ref = _engineering_ref(tmp_path, "AAA", 4)
    cost = asdict(
        CostModel(name="c", spread=0.3, slippage_per_side=0.05, commission_per_side=0.0)
    )
    base = {
        "generator_id": "ts_momentum",
        "params": {"lookback": 6, "threshold_atr": 0.5},
        "exit_policy": {"max_hold_bars": 12},
    }
    meta = ExperimentSpec(
        strategy_id="QUANT-05",
        generator_id="ml_meta_filter",
        params={"base": base, "models": ["logistic", "tree"], "n_folds": 4},
        exit_policy={},
        cost=cost,
        dataset=ref,
        partition="development",
        family_id=f"{ENGINEERING_PREFIX}QUANT-05@x",
        engineering_mode=True,
    )
    dev = run_experiment(meta, state_dir=tmp_path / "state")
    chosen = dev["selection"]["selected_model"]
    assert chosen in ("logistic", "tree") and set(dev["ml"]) >= {
        "take_all",
        "no_trade",
        "logistic",
        "tree",
    }
    assert dev["verdict"]["engineering_only"] is True
    # The model chosen on development is rebuilt, by name, for its single validation look.
    val = run_experiment(
        _replace(meta, partition="validation", params={**meta.params, "model": chosen}),
        state_dir=tmp_path / "state",
    )
    assert val["selection"] == {
        "selected_model": chosen,
        "rule": "frozen from development",
    }

    selector = _replace(
        meta,
        strategy_id="LAB-ADAPTIVE-SELECTOR",
        generator_id="adaptive_selector",
        params={
            "candidates": {"mom": base, "rev": {**base, "generator_id": "ts_reversal"}},
            "min_train_days": 20,
        },
    )
    sel = run_experiment(selector, state_dir=tmp_path / "state")
    assert (
        "selector_total_r" in sel["selector"]
        and "hindsight_upper_bound_total_r" in sel["selector"]
    )

    other = _engineering_ref(tmp_path, "BBB", 5)
    pairs = ExperimentSpec(
        strategy_id="QUANT-02",
        generator_id="pairs_spread",
        params={"lookback": 300, "entry_z": 2.0, "max_hold_bars": 48},
        exit_policy={},
        cost=cost,
        aux_cost=cost,
        dataset=ref,
        aux=(("leg_b", other),),
        partition="development",
        family_id=f"{ENGINEERING_PREFIX}QUANT-02@x",
        engineering_mode=True,
        n_controls=10,
    )
    out = run_experiment(pairs, state_dir=tmp_path / "state")
    assert (
        out["generator_id"] == "pairs_spread"
        and out["cost_model"]["leg_b"]["spread"] == 0.3
    )
    assert out["controls"]["n_random_controls"] <= 10
