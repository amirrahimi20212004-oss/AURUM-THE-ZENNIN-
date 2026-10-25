"""Strategy Lab statistics, verdict rules and metrics."""

from __future__ import annotations

import numpy as np
import pytest

from aurum_core.strategy_lab.engine.simulator import Trade
from aurum_core.strategy_lab.validation import metrics as m
from aurum_core.strategy_lab.validation.statistics import (
    benjamini_hochberg,
    break_even_multiplier,
    circular_block_bootstrap,
    deflated_sharpe,
    holm,
    permutation_p_value,
)
from aurum_core.strategy_lab.validation.verdict import MIN_CONTROLS, Evidence, judge


def _trade(r: float, day: int = 0, direction: int = 1) -> Trade:
    ns = (19_000 + day) * 86_400 * 10**9 + 15 * 3600 * 10**9
    return Trade(
        0,
        0,
        direction,
        "",
        1,
        ns,
        100.0,
        99.0,
        1.0,
        2,
        ns + 600 * 10**9,
        100.0 + r,
        "time",
        r,
        r,
        r,
        False,
        1,
        0.0,
        0.0,
    )


def test_metrics_on_a_known_trade_list() -> None:
    rs = [1.0, -1.0, 2.0, -1.0, -1.0, 3.0]
    s = m.summarise([_trade(r, i) for i, r in enumerate(rs)], timeframe_seconds=300)
    assert s["n_trades"] == 6 and s["win_rate"] == pytest.approx(0.5)
    assert s["avg_r"] == pytest.approx(0.5) and s["total_r"] == pytest.approx(3.0)
    assert s["profit_factor"] == pytest.approx(6.0 / 3.0)
    # Equity 1,0,2,1,0,3: deepest fall is 2 -> 0.
    assert s["max_drawdown_r"] == pytest.approx(2.0) and s[
        "recovery_factor"
    ] == pytest.approx(1.5)
    assert (
        s["sharpe_daily_annualised"] is None
    )  # fewer than 60 active days: not meaningful


def test_bootstrap_is_seeded_and_brackets_the_mean() -> None:
    x = np.random.Generator(np.random.PCG64(1)).normal(0.1, 1.0, 500)
    a = circular_block_bootstrap(x, seed=3)
    b = circular_block_bootstrap(x, seed=3)
    assert a == b and a is not None and a.ci_low < a.mean < a.ci_high
    null = circular_block_bootstrap(
        np.random.Generator(np.random.PCG64(2)).normal(0, 1, 500), seed=3
    )
    strong = circular_block_bootstrap(
        np.random.Generator(np.random.PCG64(2)).normal(0.5, 1, 500), seed=3
    )
    assert (
        null is not None
        and strong is not None
        and strong.p_value_le_zero < 0.01 < null.p_value_le_zero
    )


def test_multiple_testing_adjustments_match_hand_values() -> None:
    p = [0.01, 0.04, 0.03, 0.20]
    assert holm(p) == pytest.approx([0.04, 0.09, 0.09, 0.20])
    assert benjamini_hochberg(p) == pytest.approx(
        [0.04, 0.0533333, 0.0533333, 0.20], rel=1e-4
    )


def test_deflated_sharpe_falls_as_trials_grow() -> None:
    x = np.random.Generator(np.random.PCG64(4)).normal(0.08, 1.0, 400)
    few = deflated_sharpe(x, n_trials=1)
    many = deflated_sharpe(x, n_trials=500)
    assert few is not None and many is not None
    assert many["deflated_sharpe_probability"] < few["deflated_sharpe_probability"]


def test_break_even_and_permutation_helpers() -> None:
    assert break_even_multiplier(
        [(0.0, 0.3), (1.0, 0.1), (2.0, -0.1)]
    ) == pytest.approx(1.5)
    assert break_even_multiplier([(0.0, -0.1), (1.0, -0.3)]) is None
    assert permutation_p_value(1.0, [0.0] * 39) == pytest.approx(1 / 40)


def _ev(**kw: object) -> Evidence:
    base = {
        "stage": "development",
        "n_trades": 200,
        "net_r": 0.2,
        "stress_net_r": 0.1,
        "gross_r": 0.3,
        "bootstrap_p": 0.001,
        "ci_low": 0.05,
        "control_p": 0.01,
        "adjusted_q": 0.01,
        "ambiguous_share": 0.05,
        "n_controls": MIN_CONTROLS,
    }
    base.update(kw)
    return Evidence(**base)  # type: ignore[arg-type]


def test_verdicts_follow_the_pre_registered_rules() -> None:
    assert judge(_ev(frictionless=True)).status == "INCONCLUSIVE"
    assert judge(_ev(n_trades=10)).status == "INCONCLUSIVE"
    failed = judge(_ev(net_r=-0.05, gross_r=0.1))
    assert failed.status == "FAILED" and "cost_sensitive" in failed.diagnosis
    dev = judge(_ev())
    assert (
        dev.status == "INCONCLUSIVE" and dev.eligible_for_next_stage
    )  # development never PROMISING alone
    assert judge(_ev(stage="validation")).status == "PROMISING"
    assert judge(_ev(stage="validation", control_p=0.2)).status == "INCONCLUSIVE"
    assert judge(_ev(stage="validation", net_r=-0.1)).status == "FAILED"
    assert judge(_ev(stage="holdout")).status == "VALIDATED"
    assert judge(_ev(stage="holdout", bootstrap_p=0.3)).status == "FAILED"


def test_too_few_controls_can_never_pass() -> None:
    v = judge(_ev(n_controls=5))
    assert not v.eligible_for_next_stage and "insufficient_controls" in v.diagnosis


def test_ambiguous_bar_data_cannot_carry_a_verdict() -> None:
    v = judge(_ev(ambiguous_share=0.4))
    assert v.status == "INCONCLUSIVE" and v.diagnosis == ["intrabar_ambiguity"]


def test_one_year_wonder_is_flagged() -> None:
    v = judge(_ev(stage="validation", year_concentration=0.9))
    assert v.status == "INCONCLUSIVE" and "structural_instability" in v.diagnosis


def test_economically_tiny_edges_are_not_promoted() -> None:
    v = judge(_ev(stage="validation", net_r=0.01, stress_net_r=0.005))
    assert v.status == "INCONCLUSIVE" and "economically_insignificant" in v.diagnosis
