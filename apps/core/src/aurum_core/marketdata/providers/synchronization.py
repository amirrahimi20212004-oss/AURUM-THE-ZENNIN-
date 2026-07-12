"""Provider clock alignment and cross-provider synchronization
(Milestone 7 Parts B, C).

`measure_clock_alignment` answers one narrow question: does this
provider's own reported "current time" (its response timestamp, or a
server-time field its API exposes) agree with Aurum's own clock (docs/
03 §5.1's `Clock` abstraction) within a stated tolerance? This is
distinct from — and a prerequisite check for — timestamp-*format*
validation (`marketdata.integrity.validate_utc_timestamp`), which
checks that a given timestamp is well-formed UTC, not that the
provider's clock is actually synchronized with reality.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from aurum_core.common.time import require_utc


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderClockAlignment:
    provider_id: str
    reference_time: datetime
    provider_reported_time: datetime
    offset: timedelta
    tolerance: timedelta
    within_tolerance: bool

    def __post_init__(self) -> None:
        require_utc(self.reference_time, field_name="reference_time")
        require_utc(self.provider_reported_time, field_name="provider_reported_time")


def measure_clock_alignment(
    *,
    provider_id: str,
    reference_time: datetime,
    provider_reported_time: datetime,
    tolerance: timedelta,
) -> ProviderClockAlignment:
    offset = provider_reported_time - reference_time
    return ProviderClockAlignment(
        provider_id=provider_id,
        reference_time=reference_time,
        provider_reported_time=provider_reported_time,
        offset=offset,
        tolerance=tolerance,
        within_tolerance=abs(offset) <= tolerance,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderSynchronization:
    alignments: tuple[ProviderClockAlignment, ...]
    providers_out_of_tolerance: tuple[str, ...]
    max_absolute_offset: timedelta

    @property
    def all_synchronized(self) -> bool:
        return len(self.providers_out_of_tolerance) == 0


def synchronize_providers(
    *, alignments: Sequence[ProviderClockAlignment]
) -> ProviderSynchronization:
    """Pure aggregation over already-measured alignments (this function
    performs no clock reads itself) — reports which providers, if any,
    are clock-skewed relative to Aurum's own reference clock, and by how
    much at worst. Never silently drops an out-of-tolerance provider
    from consideration elsewhere; that decision belongs to
    `providers.selection`/`providers.quality`, not here."""
    out_of_tolerance = tuple(
        sorted(a.provider_id for a in alignments if not a.within_tolerance)
    )
    max_offset = max((abs(a.offset) for a in alignments), default=timedelta(0))
    return ProviderSynchronization(
        alignments=tuple(alignments),
        providers_out_of_tolerance=out_of_tolerance,
        max_absolute_offset=max_offset,
    )
