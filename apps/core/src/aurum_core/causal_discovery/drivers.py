"""Accumulating evidence for a driver, and judging it against the family.

Rule 5: drivers survive or die through evidence. The part that makes that
true rather than aspirational is the family — a driver is judged against
how many drivers were tried, not on its own.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.causal_discovery.models import (
    CausalDiscoveryError,
    DriverReliability,
    DriverStatus,
)
from aurum_core.causal_discovery.significance import (
    DEFAULT_ALPHA,
    assess_family,
    stouffer_z,
    two_sided_p,
)

MIN_OCCURRENCES = 100
"""[RESEARCH DEFAULT — UNVALIDATED] Below this many occurrences a driver is
`INSUFFICIENT` whatever its z. Higher than `knowledge.MIN_SAMPLE_FOR_STATUS`
(30) on purpose: that threshold governs one cell, this one governs a claim
about a driver in general, which is a larger claim on thinner evidence per
unit of history."""


class CellEvidence:
    """One (driver, instrument, horizon) cell's contribution, carried from
    `forecast.knowledge` rather than recomputed here."""

    __slots__ = (
        "brier",
        "cell_id",
        "instrument",
        "lift",
        "log_loss",
        "sample_count",
        "win_rate",
        "z_score",
    )

    def __init__(
        self,
        *,
        cell_id: str,
        instrument: str,
        sample_count: int,
        win_rate: Decimal,
        lift: Decimal,
        brier: Decimal,
        log_loss: Decimal,
        z_score: Decimal,
    ) -> None:
        self.cell_id = cell_id
        self.instrument = instrument
        self.sample_count = sample_count
        self.win_rate = win_rate
        self.lift = lift
        self.brier = brier
        self.log_loss = log_loss
        self.z_score = z_score


def _weighted(values: list[tuple[Decimal, int]]) -> Decimal:
    total = sum(n for _v, n in values)
    if total == 0:
        return Decimal(0)
    return sum((v * Decimal(n) for v, n in values), Decimal(0)) / Decimal(total)


def assess_drivers(
    evidence: dict[str, list[CellEvidence]],
    *,
    alpha: Decimal = DEFAULT_ALPHA,
    extra_family: dict[str, Decimal] | None = None,
) -> tuple[DriverReliability, ...]:
    """Judge every driver against the family of all drivers tested.

    **`evidence` must contain every driver the search evaluated**, including
    the ones that obviously failed. Dropping the failures shrinks the family
    and loosens every surviving driver's threshold, which is the single
    easiest way to fabricate a discovery and is undetectable from the
    output. The family size travels on each returned record for that reason.

    Cells sharing an instrument are treated as **one** independent group.
    Three horizons on EUR/USD are three views of one price series, and
    counting them as three experiments would inflate the combined z by
    roughly `sqrt(3)`.

    `extra_family` carries p-values from tests that belong to the same
    search but are not drivers — in practice the driver **pairs**, of which
    there are `d(d-1)/2`. They widen the family and therefore tighten every
    driver's threshold, which is correct: a search that tested 11 drivers
    and 55 pairs ran 66 tests, and judging the drivers as though it ran 11
    is the arithmetic that turns a search into a discovery.
    """
    if not evidence:
        raise CausalDiscoveryError("cannot assess an empty set of drivers")

    combined: dict[str, tuple[Decimal, Decimal, list[CellEvidence], int]] = {}
    for driver_id, cells in evidence.items():
        if not cells:
            raise CausalDiscoveryError(
                f"driver {driver_id!r} has no cells; a driver with no evidence "
                "must not be silently dropped from the family"
            )
        by_instrument: dict[str, list[Decimal]] = {}
        for cell in cells:
            by_instrument.setdefault(cell.instrument, []).append(cell.z_score)
        groups = len(by_instrument)
        z = stouffer_z(by_instrument)
        combined[driver_id] = (z, two_sided_p(z), cells, groups)

    family = {driver_id: p for driver_id, (_z, p, _c, _g) in combined.items()}
    for name, p in (extra_family or {}).items():
        if name in family:
            raise CausalDiscoveryError(
                f"{name!r} appears in both the driver set and extra_family; "
                "counting one test twice distorts the correction in both directions"
            )
        family[name] = p
    verdict = assess_family(family, alpha=alpha)

    out: list[DriverReliability] = []
    for driver_id, (z, p, cells, groups) in combined.items():
        occurrences = sum(c.sample_count for c in cells)
        bonf = driver_id in verdict.survives_bonferroni
        bh = driver_id in verdict.survives_bh
        status: DriverStatus
        if occurrences < MIN_OCCURRENCES:
            status = "INSUFFICIENT"
        elif bonf:
            status = "SUPPORTED"
        elif bh:
            status = "CANDIDATE"
        else:
            status = "REJECTED"
        out.append(
            DriverReliability(
                driver_id=driver_id,
                sample_count=occurrences,
                cell_count=len(cells),
                independent_groups=groups,
                win_rate=_weighted([(c.win_rate, c.sample_count) for c in cells]),
                lift=_weighted([(c.lift, c.sample_count) for c in cells]),
                brier=_weighted([(c.brier, c.sample_count) for c in cells]),
                log_loss=_weighted([(c.log_loss, c.sample_count) for c in cells]),
                z_score=z,
                p_value=p,
                family_size=verdict.family_size,
                survives_bonferroni=bonf,
                survives_bh=bh,
                status=status,
                cells=tuple(sorted(c.cell_id for c in cells)),
            )
        )
    return tuple(sorted(out, key=lambda r: (r.p_value, r.driver_id)))


def top_positive(
    drivers: tuple[DriverReliability, ...], *, limit: int = 5
) -> tuple[DriverReliability, ...]:
    """Drivers that precede gains, best evidence first. Rule 6."""
    return tuple(
        sorted(
            (d for d in drivers if d.direction == "positive"),
            key=lambda d: (d.p_value, -d.sample_count),
        )
    )[:limit]


def top_negative(
    drivers: tuple[DriverReliability, ...], *, limit: int = 5
) -> tuple[DriverReliability, ...]:
    """Drivers that precede losses, best evidence first.

    Reported with the same prominence as the positives. A driver that
    reliably precedes losses is the same discovery with the sign flipped,
    and a search that only looks one way has halved its own power while
    doubling its selection bias.
    """
    return tuple(
        sorted(
            (d for d in drivers if d.direction == "negative"),
            key=lambda d: (d.p_value, -d.sample_count),
        )
    )[:limit]
