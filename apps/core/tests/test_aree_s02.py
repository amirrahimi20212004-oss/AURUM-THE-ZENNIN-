"""AREE S02: structural tests. No network, no market data, no outcomes.

Calendar rules, total-return arithmetic, event placement, causality
(poison the future), estimator algebra, falsifier thresholds, the approval
gate, and an end-to-end smoke run of the analysis on SYNTHETIC prices.
"""

from __future__ import annotations

import math
import random
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import s02_core as C  # type: ignore[import-not-found] # noqa: N812
import s02_data as D  # type: ignore[import-not-found] # noqa: N812
import s02_month_end as M  # type: ignore[import-not-found] # noqa: N812


@pytest.mark.parametrize(
    "d",
    [
        date(2008, 3, 21),
        date(2012, 10, 29),
        date(2012, 10, 30),
        date(2012, 11, 22),
        date(2018, 12, 5),
        date(2021, 12, 24),
        date(2022, 6, 20),
    ],
)
def test_known_nyse_closures(d: date) -> None:
    assert d not in D.sessions(date(d.year, 1, 1), date(d.year, 12, 31))


@pytest.mark.parametrize("d", [date(2010, 12, 31), date(2021, 12, 31)])
def test_new_years_eve_friday_is_open_when_jan1_is_saturday(d: date) -> None:
    assert d in D.sessions(date(d.year, 12, 1), date(d.year, 12, 31))


def test_calendar_size_2008_2022() -> None:
    assert (
        len(D.sessions(D.FIRST, D.LAST)) == 3777
    )  # equals vendor coverage (09 report)


def test_total_return_adds_distribution_on_ex_date_and_never_fills() -> None:
    days = [date(2010, 1, 4), date(2010, 1, 5), date(2010, 1, 6)]
    tr = C.total_return_index(
        days, {days[0]: 100.0, days[1]: 99.0, days[2]: 99.0}, {days[1]: 1.0}
    )
    assert tr[1] == pytest.approx(1.0) and tr[2] == pytest.approx(1.0)
    with pytest.raises(KeyError):
        C.total_return_index(days, {days[0]: 100.0, days[2]: 99.0}, {})


def _days() -> Any:
    return D.sessions(date(2008, 1, 2), date(2010, 12, 31))


def test_events_place_d_five_sessions_before_month_end() -> None:
    days = _days()
    for e in C.events(days):
        assert days[e.e].month != days[e.e + 1].month if e.e + 1 < len(days) else True
        assert e.e - e.d == 5 and days[e.e_prev].month != days[e.e].month
        assert e.quarter_end == (days[e.e].month in (3, 6, 9, 12))


def test_placebo_window_never_overlaps_month_end_window() -> None:
    days = _days()
    me = {e.month: e for e in C.events(days)}
    for p in C.events(days, anchor="mid"):
        assert p.e <= me[p.month].d - 1


def _synthetic_tr(days: list[date], seed: int = 7) -> dict[str, list[float]]:
    rng = random.Random(seed)
    tr: dict[str, list[float]] = {}
    for s in ("SPY", "TLT", "QQQ", "GLD"):
        v = [1.0]
        for _ in days[1:]:
            v.append(v[-1] * math.exp(rng.gauss(0, 0.01)))
        tr[s] = v
    return tr


def test_signal_ignores_everything_after_d_minus_1() -> None:
    days = _days()
    tr = _synthetic_tr(days)
    for e in C.events(days) + C.events(days, anchor="mid"):
        x = M.signals(tr, [e])[0]
        poisoned = {s: v[: e.d] + [1e9] * (len(v) - e.d) for s, v in tr.items()}
        assert M.signals(poisoned, [e])[0] == x


def test_view_refuses_the_decision_session() -> None:
    with pytest.raises(IndexError):
        C.View([1.0, 2.0, 3.0], 1)[2]


def test_hac_slope_equals_influence_slope_and_lag0_variance() -> None:
    rng = random.Random(1)
    x = [rng.gauss(0, 1) for _ in range(120)]
    y = [0.3 * a + rng.gauss(0, 1) for a in x]
    b, psi = C.slope_influence(x, y)
    r = C.ols_hac([[1.0, a] for a in x], y, 0)
    assert r["beta"][1] == pytest.approx(b)
    assert r["se"][1] ** 2 == pytest.approx(C.nw_var(psi, 0), rel=0.02)


def test_falsifiers_fire_only_on_significant_contrary_evidence() -> None:
    calm = {
        "lag_t": 1.9,
        "placebo_t": -2.4,
        "beta_excl": -0.1,
        "variants_negative": 5,
        "t_pos_side": 2.4,
        "t_neg_side": -3.0,
        "extreme_contrast_t": 2.4,
        "equity_leg_t": 2.4,
        "bond_leg_t": -2.4,
        "gamma_t": 2.4,
    }
    assert not any(C.falsifier_verdicts(calm).values())
    for k, v in (
        ("lag_t", -2.5),
        ("placebo_t", -2.5),
        ("beta_excl", 0.0),
        ("variants_negative", 4),
        ("t_pos_side", 2.5),
        ("extreme_contrast_t", 2.5),
        ("equity_leg_t", 2.5),
        ("bond_leg_t", -2.5),
        ("gamma_t", 2.5),
    ):
        assert any(C.falsifier_verdicts({**calm, k: v}).values()), k


def test_run_refuses_without_owner_approval(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(M, "load", lambda: pytest.fail("data loaded before approval"))
    monkeypatch.delenv("AREE_S02_APPROVED", raising=False)
    monkeypatch.setattr(sys, "argv", ["s02_month_end.py", "run"])
    with pytest.raises(SystemExit):
        M.main()


def test_end_to_end_on_synthetic_prices_produces_every_section() -> None:
    days = D.sessions(date(2008, 1, 2), date(2012, 12, 31))
    tr = _synthetic_tr(days, seed=11)
    a = M.audit(days, tr)
    assert a["violations"] == 0
    r = M.run(days, tr)
    for k in (
        "A1",
        "B1",
        "falsifiers",
        "R1_gld_own_drift",
        "R3_post_window_next5",
        "C_economics",
        "status",
    ):
        assert k in r
    assert set(r["falsifiers"]["verdicts_fired"]) == set(
        C.falsifier_verdicts(r["falsifiers"]["statistics"])
    )
