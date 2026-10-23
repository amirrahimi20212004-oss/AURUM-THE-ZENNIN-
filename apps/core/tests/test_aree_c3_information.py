"""C3 funnel and information-value helpers (pure; no data)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import c3_funnel as fn  # type: ignore[import-not-found]
import c3_information as inf  # type: ignore[import-not-found]


def test_setup_level_counts_distinct_legs_and_regime_admission() -> None:
    trig = [
        {"leg": ["a", "b"], "c5": False, "c15": True},
        {"leg": ["a", "b"], "c5": True, "c15": False},
        {"leg": ["c", "d"], "c5": False, "c15": False},
    ]
    s = fn.setup_level(trig)
    assert s["distinct_structural_setups_legs"] == 2
    assert s["legs_emitted_under_5m_regime"] == 1
    assert s["legs_rejected_by_5m_regime"] == 1
    assert s["legs_admitted_under_15m_regime"] == 1
    assert s["legs_admitted_under_both"] == 1


def test_manifest_hash_ignores_dropped_fields_only() -> None:
    rows = [{"t": "x", "atr": "1"}]
    assert fn.sha(rows, drop=("atr",)) == fn.sha([{"t": "x"}])
    assert fn.sha(rows) != fn.sha([{"t": "x"}])


def test_design_effect_and_power() -> None:
    assert inf.m_star([1, 1, 1]) == 1.0
    assert inf.m_star([2, 1, 1]) == pytest.approx(1.5)
    assert inf.power(0.0, 0.1) == pytest.approx(0.025, abs=1e-3)
    assert inf.power(0.28, 0.1) == pytest.approx(0.80, abs=0.01)
