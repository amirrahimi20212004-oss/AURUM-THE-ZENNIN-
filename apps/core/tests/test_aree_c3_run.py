"""C3 frozen run script: gating, statistics and an end-to-end on SYNTHETIC data."""

from __future__ import annotations

import random
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import c3_exec as ex  # type: ignore[import-not-found]
import c3_run as run  # type: ignore[import-not-found]
import c3_signals as sg  # type: ignore[import-not-found]

from test_aree_c3_adapter import _exec_bars, _synthetic_series


def test_run_refuses_before_loading_any_data(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        sg, "load", lambda *a, **k: pytest.fail("data loaded before approval")
    )
    monkeypatch.setattr(sys, "argv", ["c3_run.py", "run"])
    monkeypatch.delenv("AREE_C3_APPROVED", raising=False)
    with pytest.raises(SystemExit):
        run.main()
    monkeypatch.setenv("AREE_C3_APPROVED", "0" * 64)
    with pytest.raises(SystemExit):
        run.main()


def test_prereg_sha_is_pinned_and_matches_the_document() -> None:
    import hashlib

    assert hashlib.sha256(run.PREREG.read_bytes()).hexdigest() == run.PREREG_SHA


def test_holm_and_clustered_t() -> None:
    assert run.holm({"a": 0.01, "b": 0.04}) == {"a": 0.02, "b": 0.04}
    assert run.holm({"a": 0.03, "b": 0.02}) == {"b": 0.04, "a": 0.04}
    c = run.clustered([1.0, 1.0, -1.0, 3.0], ["d1", "d1", "d2", "d3"])
    assert c["n"] == 4 and c["clusters"] == 3 and c["mean"] == 1.0 and c["t"] > 0


def test_nights_counts_1700_et_crossings() -> None:
    et = run.ET
    e = datetime(2018, 1, 16, 13, 0, tzinfo=et).astimezone(UTC)
    assert run.nights(e, datetime(2018, 1, 16, 16, 55, tzinfo=et).astimezone(UTC)) == 0
    assert run.nights(e, datetime(2018, 1, 17, 10, 0, tzinfo=et).astimezone(UTC)) == 1
    assert run.nights(e, datetime(2018, 1, 18, 10, 0, tzinfo=et).astimezone(UTC)) == 2


def _candidates(bars: list[ex.Bar], n: int, rng: random.Random) -> list[dict[str, Any]]:
    out = []
    for _ in range(n):
        i = rng.randrange(200, len(bars) - 300)
        t = bars[i].open_time
        d = rng.choice((1, -1))
        e = bars[i].o
        risk = rng.uniform(1.0, 4.0)
        trace = [
            f"XAU/USD:5m:{(t - timedelta(minutes=5 * k)).isoformat()}"
            for k in (40, 6, 4, 2, 1)
        ]
        out.append(
            {
                "t": t.isoformat(),
                "direction": d,
                "entry": str(e),
                "stop": str(e - d * risk),
                "target": str(e + d * 1.5 * risk),
                "trace": trace,
                "regime": "balanced_range",
                "atr": str(round(risk, 4)),
            }
        )
    return out


def test_end_to_end_on_synthetic_candidates_produces_every_section() -> None:
    rng = random.Random(1)
    series = _synthetic_series(
        seed=2, days=40, start=datetime(2018, 1, 7, 23, 0, tzinfo=UTC)
    )
    bars = _exec_bars(series["5m"].candles)
    idx = {b.open_time: i for i, b in enumerate(bars)}
    cands = _candidates(bars, 150, rng)
    res = run.evaluate(cands, bars, idx, random.Random(run.SEED))
    for h, v in run.HYPOTHESES.items():
        r = res[h]
        assert r["variant"] == v
        assert {
            "gross",
            "base",
            "conservative",
            "stress",
            "control_random_direction",
            "control_random_time",
            "breakdowns",
            "break_even_round_trip_bp",
        } <= set(r)
        assert r["gross"]["mean"] >= r["base"]["mean"] >= r["stress"]["mean"]
        assert sum(r["status_counts"].values()) == len(cands)
        p = run.holm({k: res[k]["base"]["p_one"] for k in run.HYPOTHESES})
        r["p_holm"] = p[h]
        verdict = run.verdict(r, p[h])
        assert set(verdict) == {
            "1_predictability",
            "2_implementation",
            "3_cost_viability",
            "4_independent_validation",
            "5_prop_compatibility",
        }
        assert not verdict["1_predictability"].startswith("SUPPORTED")  # noise
    assert res["H-C3-2"]["share_held_across_1700_et"] == 0.0
