"""N1/N2 power-design audit: calendar logic, formulas, sequential design, no data access."""

from __future__ import annotations

import datetime as dt
import math
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree")
)

import power_design_audit as pda  # type: ignore[import-not-found]

AREE = Path(__file__).resolve().parents[1] / "scripts" / "research" / "aree"


def test_gotobi_weekend_shift_and_month_end() -> None:
    days = sorted(d.day for d in pda.gotobi_dates(2011, "B") if d.month == 1)
    # 2011-01-15 is a Saturday (-> 14th); 2011-01-30 a Sunday (-> 28th); the 31st a Monday
    assert days == [5, 10, 14, 20, 25, 28, 31]


def test_definitions_differ_only_at_month_end() -> None:
    feb_a = {d for d in pda.gotobi_dates(2013, "A") if d.month == 2}
    feb_c = {d for d in pda.gotobi_dates(2013, "C") if d.month == 2}
    assert max(feb_a).day == 25  # no 30th in February under "divisible by five"
    assert dt.date(2013, 2, 28) in feb_c
    assert pda.gotobi_dates(2013, "A") <= pda.gotobi_dates(2013, "B")


def test_counts_partition_weekdays() -> None:
    c = pda.counts(range(2008, 2016), "B")
    assert c["n_g"] + c["n_c_weekend_only"] == sum(
        len(pda.weekdays(y)) for y in range(2008, 2016)
    )


def test_contrast_reduces_to_one_sample_with_infinite_control() -> None:
    assert math.isclose(pda.se_contrast(12, 12, 300, 1e12), pda.se_one_sample(12, 300))
    assert pda.se_contrast(12, 12, 300, 700) > pda.se_one_sample(12, 300)


def test_year_variation_does_not_shrink_with_events() -> None:
    a = pda.se_contrast(12, 12, 1e9, 1e9, tau_year=1.0, years=4)
    assert math.isclose(a, 0.5, abs_tol=1e-5)


def test_doc29_figure_reproduced() -> None:
    z = pda.CONVENTIONS["one_sided_0.025 (doc 29, feasibility.Z)"]
    t = pda.years_to_detect(z, 2.0, 144 * (1 / 73 + 1 / 188))
    assert round(t, 1) == 5.4


def test_vif_identity_without_autocorrelation() -> None:
    assert pda.vif_ar1([0.3, -0.2], 0.0) == 1.0


def test_obrien_fleming_single_look_is_fixed_sample() -> None:
    r = pda.obf_design(1)
    assert math.isclose(r["z_boundaries"][0], 1.6449, abs_tol=1e-3)
    assert math.isclose(r["inflation"], 1.0, abs_tol=1e-3)


def test_obrien_fleming_two_looks_published_boundaries() -> None:
    r = pda.obf_design(2)
    b1, b2 = r["z_boundaries"]
    assert abs(b1 - 2.538) < 0.01 and abs(b2 - 1.662) < 0.01
    assert abs(r["size_check"] - 0.05) < 1e-3
    assert 1.0 < r["inflation"] < 1.02


def test_no_data_loader_imported() -> None:
    src = (AREE / "power_design_audit.py").read_text()
    for mod in (
        "lse",
        "aree_data",
        "s02_data",
        "c3_adapter",
        "guard2",
        "urllib",
        "requests",
    ):
        assert f"import {mod}" not in src and f"from {mod}" not in src
