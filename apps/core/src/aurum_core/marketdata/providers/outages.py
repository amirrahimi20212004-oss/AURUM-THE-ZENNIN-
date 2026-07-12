"""Provider outage classification (Milestone 7 Part E): full outage is
already `providers.health.ProviderHealth.state == "disconnected"` — this
module adds the two Part E conditions that are not a simple connection
state: **partial outages** (the provider is reachable but not serving
everything it is expected to) and **late bars** (a bar arrives, but
materially after it should have).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from aurum_core.common.time import require_utc


@dataclass(frozen=True, slots=True, kw_only=True)
class PartialOutage:
    provider_id: str
    expected_instruments: tuple[str, ...]
    missing_instruments: tuple[str, ...]

    @property
    def is_partial_outage(self) -> bool:
        return len(self.missing_instruments) > 0


def detect_partial_outage(
    *,
    provider_id: str,
    expected_instruments: Sequence[str],
    observed_instruments: Sequence[str],
) -> PartialOutage:
    """A provider that is `"connected"` (per `providers.health`) but is
    missing one or more instruments it is expected to serve — reachable,
    not fully functional. Purely set-comparison; the caller supplies
    both sets already gathered (this function performs no I/O)."""
    expected = tuple(sorted(set(expected_instruments)))
    missing = tuple(sorted(set(expected_instruments) - set(observed_instruments)))
    return PartialOutage(
        provider_id=provider_id,
        expected_instruments=expected,
        missing_instruments=missing,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class LateBar:
    provider_id: str
    expected_arrival_by: datetime
    received_at: datetime
    delay: timedelta

    @property
    def is_late(self) -> bool:
        return self.delay > timedelta(0)


def detect_late_bar(
    *,
    provider_id: str,
    close_time: datetime,
    received_at: datetime,
    max_acceptable_delay: timedelta,
) -> LateBar:
    """A bar is "late" once `received_at` exceeds `close_time +
    max_acceptable_delay` — the same closed-candle convention every
    other Aurum module uses (a bar is only ever expected once its
    window has actually closed, docs/04 §5), plus an explicit grace
    period the caller must choose (never a hard-coded default — network/
    vendor-processing delay varies too much between providers to assume
    one universal value)."""
    require_utc(close_time, field_name="close_time")
    require_utc(received_at, field_name="received_at")
    expected_arrival_by = close_time + max_acceptable_delay
    delay = received_at - expected_arrival_by
    return LateBar(
        provider_id=provider_id,
        expected_arrival_by=expected_arrival_by,
        received_at=received_at,
        delay=delay if delay > timedelta(0) else timedelta(0),
    )
