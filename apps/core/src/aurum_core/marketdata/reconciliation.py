"""Data reconciliation (Milestone 6 Part A item 3): compares two
independently-sourced `HistoricalBar` sequences for the same
`(instrument, resolution)` and reports every discrepancy — duplicate
timestamps (within either source), price mismatches, precision
mismatches (same numeric value, different decimal-string
representation — an ADR-0003 hygiene concern, not just a data-quality
one), and bars present in one source but missing from the other. It
**never merges or silently repairs** a conflicting record (docs/02
P-11): this module only reports; resolving a genuine conflict between
two real sources is a human/process decision, not something a
reconciliation pass may decide unilaterally.

Deliberately does not duplicate `marketdata.integrity`'s job: gap/
interval classification *within* a single already-ingested source
(`verified`/`suspect`/`bad`, `MISSING_INTERVAL`/`EXPECTED_CLOSURE`) is
that module's responsibility and is unchanged here. This module answers
a different question — "do two sources, compared directly against each
other, actually agree?" — the capability Milestone 6 Part A explicitly
asks for ahead of any real second source existing. It is intentionally
adapter-agnostic (works over the same `HistoricalBar` shape every
adapter already yields, docs/04 §2) so it needs no changes once a real
vendor source exists to reconcile against the fixture adapter or a
broker feed.

Spread reconciliation (Part A item 3's "spread differences") is
deliberately **not implemented**: `HistoricalBar` carries no bid/ask
fields today (B-03, bid/ask availability, remains open) — there is
nothing to reconcile yet, and adding a bid/ask field here without a
real vendor confirmed to supply one would be exactly the kind of
fabricated data-shape this project's own conventions prohibit.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from aurum_core.marketdata.adapters.base import HistoricalBar

DiscrepancyKind = Literal[
    "duplicate_timestamp",
    "price_mismatch",
    "precision_mismatch",
    "missing_in_primary",
    "missing_in_secondary",
]

_COMPARED_FIELDS: tuple[str, ...] = ("open", "high", "low", "close")


@dataclass(frozen=True, slots=True)
class Discrepancy:
    kind: DiscrepancyKind
    open_time: datetime
    detail: str


@dataclass(frozen=True, slots=True)
class ReconciliationReport:
    instrument: str
    resolution: str
    primary_vendor: str
    secondary_vendor: str
    primary_bar_count: int
    secondary_bar_count: int
    discrepancies: tuple[Discrepancy, ...]

    @property
    def clean(self) -> bool:
        """`True` iff the two sources agreed on every bar they both
        cover, with no duplicates in either — never implies the two
        sources actually cover the *same range* (bar counts are
        reported separately; a source that supplied zero bars is
        trivially "clean" against anything, which is why this property
        must never be read in isolation from `primary_bar_count`/
        `secondary_bar_count`)."""
        return len(self.discrepancies) == 0


def _duplicate_timestamps(
    bars: Sequence[HistoricalBar], *, vendor: str
) -> list[Discrepancy]:
    counts: dict[datetime, int] = {}
    for bar in bars:
        counts[bar.open_time] = counts.get(bar.open_time, 0) + 1
    return [
        Discrepancy(
            kind="duplicate_timestamp",
            open_time=open_time,
            detail=f"{vendor} supplied {count} bars at open_time={open_time.isoformat()}",
        )
        for open_time, count in sorted(counts.items())
        if count > 1
    ]


def reconcile(
    *,
    instrument: str,
    resolution: str,
    primary: Sequence[HistoricalBar],
    primary_vendor: str,
    secondary: Sequence[HistoricalBar],
    secondary_vendor: str,
) -> ReconciliationReport:
    """Pure, offline comparison — the caller supplies both bar
    sequences (e.g. already fetched via two adapters' own
    `fetch_historical_bars`); this function performs no I/O itself,
    mirroring `pipeline.eligibility`/`.validation`/`.ranking`'s "engine
    decides, caller gathers" convention."""
    discrepancies: list[Discrepancy] = []
    discrepancies.extend(_duplicate_timestamps(primary, vendor=primary_vendor))
    discrepancies.extend(_duplicate_timestamps(secondary, vendor=secondary_vendor))

    primary_by_time = {bar.open_time: bar for bar in primary}
    secondary_by_time = {bar.open_time: bar for bar in secondary}

    for open_time, primary_bar in sorted(primary_by_time.items()):
        secondary_bar = secondary_by_time.get(open_time)
        if secondary_bar is None:
            discrepancies.append(
                Discrepancy(
                    kind="missing_in_secondary",
                    open_time=open_time,
                    detail=f"{secondary_vendor} has no bar at {open_time.isoformat()} "
                    f"({primary_vendor} does)",
                )
            )
            continue
        for field in _COMPARED_FIELDS:
            primary_value = getattr(primary_bar, field)
            secondary_value = getattr(secondary_bar, field)
            if Decimal(primary_value) != Decimal(secondary_value):
                discrepancies.append(
                    Discrepancy(
                        kind="price_mismatch",
                        open_time=open_time,
                        detail=(
                            f"{field}: {primary_vendor}={primary_value} vs "
                            f"{secondary_vendor}={secondary_value}"
                        ),
                    )
                )
            elif primary_value != secondary_value:
                discrepancies.append(
                    Discrepancy(
                        kind="precision_mismatch",
                        open_time=open_time,
                        detail=(
                            f"{field}: {primary_vendor}={primary_value!r} vs "
                            f"{secondary_vendor}={secondary_value!r} "
                            "(equal value, different decimal representation)"
                        ),
                    )
                )

    for open_time in sorted(secondary_by_time):
        if open_time not in primary_by_time:
            discrepancies.append(
                Discrepancy(
                    kind="missing_in_primary",
                    open_time=open_time,
                    detail=f"{primary_vendor} has no bar at {open_time.isoformat()} "
                    f"({secondary_vendor} does)",
                )
            )

    discrepancies.sort(key=lambda d: (d.open_time, d.kind))
    return ReconciliationReport(
        instrument=instrument,
        resolution=resolution,
        primary_vendor=primary_vendor,
        secondary_vendor=secondary_vendor,
        primary_bar_count=len(primary),
        secondary_bar_count=len(secondary),
        discrepancies=tuple(discrepancies),
    )
