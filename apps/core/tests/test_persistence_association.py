"""Tests for the cross-cell association engine and the governance ladder.

This engine carries M109's confirmatory budget, so its failure mode matters
more than its success mode. The specific danger is stratification: cells
from one instrument share that instrument's microstructure and hours, so an
unstratified permutation would test "do higher-volatility *markets* absorb
faster" — an n-of-four comparison dressed up as an n-of-forty one — while
appearing to test the within-market question actually being asked.

So the test that carries the most weight builds data where the
between-group pattern is strong and the within-group pattern is absent, and
requires the engine to return nothing.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from aurum_core.persistence import (
    MIN_CELLS,
    NULL_LADDER,
    PERSISTENCE_GATES,
    MeasuredHorizon,
    NullOutcome,
    PersistenceError,
    build_persistence_curve,
    build_record,
    evaluate,
    measure_association,
    measure_transitions,
    spearman,
)
from aurum_core.persistence.association import distinct_configurations

GROUPS = ["EUR/USD", "USD/JPY", "XAU/USD", "BTC/USD"]


def _d(values):  # type: ignore[no-untyped-def]
    return [Decimal(str(v)) for v in values]


def test_spearman_is_exact_on_a_perfect_ordering() -> None:
    assert spearman(_d([1, 2, 3, 4, 5]), _d([10, 20, 30, 40, 50])) == Decimal(1)
    assert spearman(_d([1, 2, 3, 4, 5]), _d([50, 40, 30, 20, 10])) == Decimal(-1)


def test_spearman_ranks_ties_without_ordering_them() -> None:
    """Tied cells must not be silently ordered by their position."""
    assert spearman(_d([1, 1, 1, 1]), _d([4, 3, 2, 1])) == Decimal(0)


def test_a_real_within_group_relationship_is_found() -> None:
    xs, ys, groups = [], [], []
    for group_index, group in enumerate(GROUPS):
        for cell in range(5):
            xs.append(Decimal(cell))
            # Within every group, higher x goes with lower y.
            ys.append(Decimal(100 - cell * 10 + group_index))
            groups.append(group)
    result = measure_association(
        xs,
        ys,
        groups,
        name="probe",
        hypothesis="higher x, lower y",
        direction_expected="negative",
        permutations=500,
    )
    assert result.spearman < Decimal("-0.8")
    assert result.empirical_p <= Decimal("0.05")
    assert result.consistent_with_hypothesis
    assert result.n_cells == 20
    assert result.groups == 4


def test_a_between_group_pattern_alone_is_not_reported() -> None:
    """**The test the stratification exists for.**

    Each group has its own constant volatility and its own constant
    half-life, ordered so that across groups the relationship is perfect.
    Within every group there is no relationship at all. An unstratified
    permutation would call this a strong finding on an effective n of four.
    """
    xs, ys, groups = [], [], []
    for group_index, group in enumerate(GROUPS):
        for _cell in range(5):
            xs.append(Decimal(group_index))
            ys.append(Decimal(100 - group_index * 10))
            groups.append(group)
    result = measure_association(
        xs,
        ys,
        groups,
        name="probe",
        hypothesis="between-group only",
        direction_expected="negative",
        permutations=500,
    )
    # Within a group every value is tied, so a within-group rotation cannot
    # change anything and the null equals the observation exactly.
    assert result.empirical_p == Decimal(1)


def _noise(seed: int):
    """Deterministic within-group noise: no relationship in any stratum."""
    state = seed
    xs, ys, groups = [], [], []
    for group in GROUPS:
        values = []
        for _ in range(5):
            state = (1103515245 * state + 12345) % (2**31)
            values.append(state % 1000)
        for cell in range(5):
            xs.append(Decimal(cell))
            ys.append(Decimal(values[cell]))
            groups.append(group)
    return xs, ys, groups


@pytest.mark.parametrize("seed", [11, 23, 37, 41, 59, 71, 83])
def test_noise_is_not_significant(seed: int) -> None:
    """Seven independent noise draws, none of which may be a finding.

    Seed 37 is here on purpose. Under the first null it returned p = 0.0020
    for a rank correlation of 0.245 — a false positive produced entirely by
    the null having only four distinct arrangements to try.
    """
    xs, ys, groups = _noise(seed)
    result = measure_association(
        xs,
        ys,
        groups,
        name="probe",
        hypothesis="none",
        direction_expected="negative",
        permutations=2000,
    )
    assert result.empirical_p > Decimal("0.05")


def test_the_null_cannot_claim_more_resolution_than_it_has() -> None:
    """Asking for 2,000 permutations when 624 arrangements exist must not
    report a p-floor of 1/2001."""
    xs, ys, groups = _noise(11)
    result = measure_association(
        xs,
        ys,
        groups,
        name="probe",
        hypothesis="none",
        direction_expected="negative",
        permutations=2000,
    )
    assert distinct_configurations(groups) == 624
    assert result.permutations == 624
    assert result.p_floor == Decimal(1) / Decimal(625)
    assert "624 distinct within-group arrangements" in result.notes


def test_strata_too_small_to_build_a_null_are_refused() -> None:
    """Two groups of two give three arrangements — a floor of 0.25."""
    # Twelve cells all on one instrument: a rotation can only produce
    # eleven distinct arrangements, flooring p at 1/12 = 0.083.
    xs = _d(range(12))
    ys = _d([4, 9, 1, 7, 2, 11, 3, 8, 0, 10, 5, 6])
    groups = ["EUR/USD"] * 12
    assert distinct_configurations(groups) == 11
    with pytest.raises(PersistenceError, match="distinct within-group"):
        measure_association(
            xs,
            ys,
            groups,
            name="p",
            hypothesis="h",
            direction_expected="negative",
            permutations=2000,
        )


def test_a_hypothesis_without_a_declared_sign_is_refused() -> None:
    """A hypothesis with no direction stated in advance is confirmed by any
    outcome."""
    xs = _d(range(MIN_CELLS))
    with pytest.raises(PersistenceError, match="before the measurement"):
        measure_association(
            xs,
            xs,
            ["g"] * MIN_CELLS,
            name="p",
            hypothesis="h",
            direction_expected="whatever",
        )


def test_too_few_cells_is_refused() -> None:
    xs = _d(range(MIN_CELLS - 1))
    with pytest.raises(PersistenceError, match=f"MIN_CELLS={MIN_CELLS}"):
        measure_association(
            xs,
            xs,
            ["g"] * (MIN_CELLS - 1),
            name="p",
            hypothesis="h",
            direction_expected="positive",
        )


def test_singleton_strata_are_refused() -> None:
    """Every stratum holding one cell means the permutation moves nothing."""
    xs = _d(range(MIN_CELLS))
    groups = [f"g{i}" for i in range(MIN_CELLS)]
    with pytest.raises(PersistenceError, match="cannot move anything"):
        measure_association(
            xs,
            xs,
            groups,
            name="p",
            hypothesis="h",
            direction_expected="positive",
        )


def test_transitions_are_judged_against_the_base_rate_not_chance() -> None:
    """A cell that is ABSORBED every period is trivially predictable.

    Perfect persistence of a single state must not read as a finding, and
    that is what comparing against the base rate rather than 0.5 buys.
    """
    always = [["ABSORBED"] * 5 for _ in range(4)]
    result = measure_transitions(always, permutations=200)
    assert result.accuracy == Decimal(1)
    assert result.base_rate == Decimal(1)
    assert result.lift == Decimal(0)
    assert result.empirical_p > Decimal("0.05")


def test_stickiness_is_measured_against_the_base_rate_not_the_run_length() -> None:
    """A three-state sticky sequence, where the two quantities differ.

    A two-state run like P,P,D,D is a degenerate fixture: its stickiness and
    its most-common-next-state rate are equal by construction, so it cannot
    show whether the comparison is being made at all.
    """
    sticky = [["A", "A", "B", "B", "C", "C"] for _ in range(4)]
    result = measure_transitions(sticky, permutations=500)
    assert result.transitions == 20
    assert result.accuracy == Decimal("0.6")
    assert result.base_rate == Decimal("0.4")
    assert result.lift == Decimal("0.2")
    # A real lift that twenty transitions cannot resolve. Reporting the lift
    # and the p together is the point: the pattern is there and the sample
    # is too small to establish it.
    assert result.empirical_p > Decimal("0.05")


def test_too_few_transitions_is_refused() -> None:
    with pytest.raises(PersistenceError, match="too few to test"):
        measure_transitions([["A", "B"], ["A", "B"]])


# --------------------------------------------------------------- gates ---


def _curve(p_first: str = "0.01", controls: int = 66):
    horizons = [
        MeasuredHorizon(
            horizon_minutes=m,
            excess_ratio=Decimal(r),
            empirical_p=Decimal(p),
            n=80,
        )
        for m, r, p in zip(
            [1, 5, 15, 30, 60, 240, 1440],
            ["4.0", "2.5", "1.8", "1.4", "1.2", "1.02", "0.99"],
            [p_first, "0.01", "0.02", "0.04", "0.30", "0.60", "0.80"],
            strict=True,
        )
    ]
    return build_persistence_curve(
        horizons, cell="c", source="s", instrument="EUR/USD", control_days=controls
    )


def _nulls(*survived: bool):
    return [
        NullOutcome(
            name=name,
            description=description,
            empirical_p=Decimal("0.01"),
            placements=100,
            survived=ok,
        )
        for (name, _gate, description), ok in zip(NULL_LADDER, survived, strict=True)
    ]


def test_all_three_nulls_must_fail_for_a_finding_to_stand() -> None:
    passed = evaluate(_curve(), _nulls(True, True, True), family_alpha=Decimal("0.05"))
    assert passed.is_supported
    assert set(passed.passed) == set(PERSISTENCE_GATES)

    partial = evaluate(
        _curve(), _nulls(True, True, False), family_alpha=Decimal("0.05")
    )
    assert not partial.is_supported
    assert "survives_regime_shift_null" in partial.failed


def test_a_null_that_was_never_run_fails_its_gate() -> None:
    """An unrun test must not count as evidence."""
    result = evaluate(_curve(), [], family_alpha=Decimal("0.05"))
    assert "survives_shuffled_null" in result.failed
    assert "survives_day_shift_null" in result.failed
    assert "survives_regime_shift_null" in result.failed


def test_an_unreachable_gate_is_recorded_as_such_not_as_a_negative() -> None:
    """66 control days floor p at 0.0149, which cannot clear 0.0125.

    This is M109's central constraint. A cell in this state could not have
    produced a significant result however real the effect, so its record
    must say so rather than read as evidence of absence.
    """
    record = build_record(
        _curve(controls=66),
        _nulls(True, True, True),
        family_alpha=Decimal("0.0125"),
    )
    assert not record.gate_reachable
    assert "THE GATE IS UNREACHABLE" in record.evidence
    assert "not evidence of absence" in record.evidence
    assert "gate_reachable" in record.failures


def test_a_reachable_gate_with_all_nulls_beaten_is_supported() -> None:
    record = build_record(
        _curve(controls=180),
        _nulls(True, True, True),
        family_alpha=Decimal("0.05"),
    )
    assert record.gate_reachable
    assert record.survives_all_nulls
    assert record.failures == ()
    assert record.asset_class == "FX"


def test_a_dead_reaction_fails_the_first_gate() -> None:
    record = build_record(
        _curve(p_first="0.40"),
        _nulls(True, True, True),
        family_alpha=Decimal("0.05"),
    )
    assert record.status == "DEAD"
    assert "reaction_established" in record.failures
