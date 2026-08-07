"""Multi-provider data-quality checks (Milestone 7 Part C) and a
provider's derived confidence (Part B).

Extends, rather than duplicates, `marketdata.reconciliation` (Milestone
6): that module's exact-timestamp duplicate/price/precision/missing
comparison between two `HistoricalBar` sequences is reused as-is for
`ProviderPrecisionValidation`. This module adds the checks Part C asks
for that `reconciliation.py` does not cover: tolerance-based price
*divergence* (not just exact mismatch), timestamp *drift* (near-miss
timing disagreement, not just exact-key duplication), per-provider
out-of-order delivery, weekend-closure mismatch, holiday mismatch
(caller-supplied windows only — no fabricated calendar, the same
honest-absence convention `intelligence.news` established — since
Milestone 69 expressed as its explicit `calendar_status="unavailable"`
state, `docs/12` §7), and bid/ask/spread disagreement (structurally present,
reports "not applicable" rather than guessing when a source carries no
bid/ask at all — B-03 remains open).

**Weekend-closure boundary, disclosed duplication**: `docs/07-sessions-
and-time.md` §2's fixed-UTC weekly closure window
(`[Friday 22:00 UTC, Sunday 22:00 UTC)`) is already implemented as
`intelligence.sessions.is_weekend_closure`. `marketdata` may not import
`intelligence` (the import-linter contract forbids it) — this module
duplicates the same fixed, already-approved boundary rather than
inventing a new one, the identical "structural duplication forced by an
import boundary" pattern `strategies.trend_pullback.parameters.
ATR_PERIOD_FOR_LEG_QUALIFICATION` already establishes elsewhere in this
codebase.

Never merges or silently repairs a conflict (docs/02 P-11, mirrored
from `reconciliation.py`) — every finding here is reported, none
resolved automatically.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from decimal import Decimal
from typing import Literal

from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.marketdata.candles import TIMEFRAME_SECONDS
from aurum_core.marketdata.providers.health import ProviderHealth
from aurum_core.marketdata.reconciliation import ReconciliationReport, reconcile

_WEEKLY_CLOSE_WEEKDAY = 4  # Friday (Monday=0)
_WEEKLY_CLOSE_TIME = time(22, 0)
_WEEKLY_REOPEN_WEEKDAY = 6  # Sunday
_WEEKLY_REOPEN_TIME = time(22, 0)


def _is_weekend_closure(instant: datetime) -> bool:
    """Duplicated from `intelligence.sessions.is_weekend_closure` —
    see module docstring for why. `[Friday 22:00 UTC, Sunday 22:00
    UTC)` is not DST-sensitive by design (docs/07 §2)."""
    weekday, clock = instant.weekday(), instant.time()
    if weekday == _WEEKLY_CLOSE_WEEKDAY and clock >= _WEEKLY_CLOSE_TIME:
        return True
    if _WEEKLY_CLOSE_WEEKDAY < weekday < _WEEKLY_REOPEN_WEEKDAY:
        return True
    return weekday == _WEEKLY_REOPEN_WEEKDAY and clock < _WEEKLY_REOPEN_TIME


@dataclass(frozen=True, slots=True)
class QuotedBar:
    """A `HistoricalBar` plus optional bid/ask — kept separate from
    `HistoricalBar` itself (which has no bid/ask fields, B-03 open)
    rather than adding unconfirmed fields to the Milestone 2 contract
    every existing adapter already implements."""

    bar: HistoricalBar
    bid: str | None = None
    ask: str | None = None


@dataclass(frozen=True, slots=True)
class Finding:
    kind: str
    detail: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderPrecisionValidation:
    provider_a: str
    provider_b: str
    reconciliation: ReconciliationReport

    @property
    def precision_mismatches(self) -> tuple[str, ...]:
        return tuple(
            d.detail
            for d in self.reconciliation.discrepancies
            if d.kind == "precision_mismatch"
        )

    @property
    def clean(self) -> bool:
        return len(self.precision_mismatches) == 0


def validate_precision(
    *,
    provider_a: str,
    bars_a: Sequence[HistoricalBar],
    provider_b: str,
    bars_b: Sequence[HistoricalBar],
) -> ProviderPrecisionValidation:
    report = reconcile(
        instrument=(
            bars_a[0].instrument if bars_a else (bars_b[0].instrument if bars_b else "")
        ),
        resolution=(
            bars_a[0].resolution if bars_a else (bars_b[0].resolution if bars_b else "")
        ),
        primary=bars_a,
        primary_vendor=provider_a,
        secondary=bars_b,
        secondary_vendor=provider_b,
    )
    return ProviderPrecisionValidation(
        provider_a=provider_a, provider_b=provider_b, reconciliation=report
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderGapDetection:
    provider_id: str
    expected_count: int
    present_count: int
    missing_open_times: tuple[datetime, ...]

    @property
    def clean(self) -> bool:
        return len(self.missing_open_times) == 0


def detect_gaps(
    *,
    provider_id: str,
    bars: Sequence[HistoricalBar],
    resolution: str,
    start: datetime,
    end: datetime,
) -> ProviderGapDetection:
    """Pure, in-memory equivalent of `marketdata.integrity.check_missing_
    intervals` — deliberately not DB-backed, since provider comparison
    happens *before* any candidate source is ingested."""
    step = timedelta(seconds=TIMEFRAME_SECONDS[resolution])
    expected_open_times = set()
    cursor = start
    while cursor < end:
        expected_open_times.add(cursor)
        cursor += step
    present = {bar.open_time for bar in bars if start <= bar.open_time < end}
    missing = tuple(sorted(expected_open_times - present))
    return ProviderGapDetection(
        provider_id=provider_id,
        expected_count=len(expected_open_times),
        present_count=len(present),
        missing_open_times=missing,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderDriftDetection:
    provider_a: str
    provider_b: str
    findings: tuple[Finding, ...]

    @property
    def clean(self) -> bool:
        return len(self.findings) == 0


def detect_drift(
    *,
    provider_a: str,
    bars_a: Sequence[QuotedBar],
    provider_b: str,
    bars_b: Sequence[QuotedBar],
    price_divergence_tolerance: Decimal = Decimal("0"),
    timestamp_drift_tolerance: timedelta = timedelta(0),
    holiday_windows: Sequence[tuple[datetime, datetime]] = (),
) -> ProviderDriftDetection:
    """Tolerance-based checks `reconciliation.reconcile` does not
    perform (that module requires an exact `open_time` match to compare
    two bars at all). `price_divergence_tolerance`/`timestamp_drift_
    tolerance` default to zero — a caller must explicitly choose to
    tolerate any disagreement; the default behavior reports every
    disagreement, however small.
    """
    findings: list[Finding] = []
    by_time_a = {q.bar.open_time: q for q in bars_a}
    by_time_b = {q.bar.open_time: q for q in bars_b}

    # Out-of-order delivery, per provider (arrival order vs open_time
    # order — `bars_a`/`bars_b` are assumed supplied in arrival order).
    for label, quoted in (("provider_a", bars_a), ("provider_b", bars_b)):
        last_open_time: datetime | None = None
        for q in quoted:
            if last_open_time is not None and q.bar.open_time < last_open_time:
                findings.append(
                    Finding(
                        kind="out_of_order_delivery",
                        detail=(
                            f"{label}={provider_a if label == 'provider_a' else provider_b}: "
                            f"bar at open_time={q.bar.open_time.isoformat()} arrived after "
                            f"a bar with later open_time={last_open_time.isoformat()}"
                        ),
                    )
                )
            last_open_time = q.bar.open_time

    # Timestamp drift and price divergence for near-matching bars: pair
    # each `bars_a` entry with the closest `bars_b` entry within
    # `timestamp_drift_tolerance` (if any), rather than requiring an
    # exact key match.
    unmatched_b = dict(by_time_b)
    for open_time_a, q_a in by_time_a.items():
        closest_b_time = min(
            (
                t
                for t in unmatched_b
                if abs(t - open_time_a) <= max(timestamp_drift_tolerance, timedelta(0))
            ),
            key=lambda t: abs(t - open_time_a),
            default=None,
        )
        if closest_b_time is None:
            continue
        q_b = unmatched_b.pop(closest_b_time)
        drift = closest_b_time - open_time_a
        if drift != timedelta(0):
            findings.append(
                Finding(
                    kind="timestamp_drift",
                    detail=(
                        f"{provider_a} open_time={open_time_a.isoformat()} vs "
                        f"{provider_b} open_time={closest_b_time.isoformat()} "
                        f"(drift={drift})"
                    ),
                )
            )
        close_a, close_b = Decimal(q_a.bar.close), Decimal(q_b.bar.close)
        divergence = abs(close_a - close_b)
        if divergence > price_divergence_tolerance:
            findings.append(
                Finding(
                    kind="price_divergence",
                    detail=(
                        f"close at ~{open_time_a.isoformat()}: {provider_a}={close_a} vs "
                        f"{provider_b}={close_b} (divergence={divergence} > "
                        f"tolerance={price_divergence_tolerance})"
                    ),
                )
            )
        if (
            q_a.bid is not None
            and q_a.ask is not None
            and Decimal(q_a.bid) > Decimal(q_a.ask)
        ):
            findings.append(
                Finding(
                    kind="bid_ask_inversion",
                    detail=f"{provider_a} at {open_time_a.isoformat()}: bid={q_a.bid} > ask={q_a.ask}",
                )
            )
        if (
            q_b.bid is not None
            and q_b.ask is not None
            and Decimal(q_b.bid) > Decimal(q_b.ask)
        ):
            findings.append(
                Finding(
                    kind="bid_ask_inversion",
                    detail=f"{provider_b} at {closest_b_time.isoformat()}: bid={q_b.bid} > ask={q_b.ask}",
                )
            )
        if (
            q_a.bid is not None
            and q_a.ask is not None
            and q_b.bid is not None
            and q_b.ask is not None
        ):
            spread_a = Decimal(q_a.ask) - Decimal(q_a.bid)
            spread_b = Decimal(q_b.ask) - Decimal(q_b.bid)
            if spread_a != spread_b:
                findings.append(
                    Finding(
                        kind="spread_disagreement",
                        detail=(
                            f"~{open_time_a.isoformat()}: {provider_a} spread={spread_a} vs "
                            f"{provider_b} spread={spread_b}"
                        ),
                    )
                )

    # Weekend-closure mismatch: a bar reported inside the fixed weekly
    # closure window by either provider.
    for label, quoted in ((provider_a, bars_a), (provider_b, bars_b)):
        for q in quoted:
            if _is_weekend_closure(q.bar.open_time):
                findings.append(
                    Finding(
                        kind="weekend_mismatch",
                        detail=(
                            f"{label}: bar at open_time={q.bar.open_time.isoformat()} "
                            "falls inside the docs/07 §2 weekly closure window"
                        ),
                    )
                )

    # Holiday mismatch: caller-supplied windows only (no fabricated
    # calendar — B-10-style honest absence).
    for label, quoted in ((provider_a, bars_a), (provider_b, bars_b)):
        for q in quoted:
            for holiday_start, holiday_end in holiday_windows:
                if holiday_start <= q.bar.open_time < holiday_end:
                    findings.append(
                        Finding(
                            kind="holiday_mismatch",
                            detail=(
                                f"{label}: bar at open_time={q.bar.open_time.isoformat()} "
                                f"falls inside a caller-declared holiday window "
                                f"[{holiday_start.isoformat()}, {holiday_end.isoformat()})"
                            ),
                        )
                    )

    return ProviderDriftDetection(
        provider_a=provider_a, provider_b=provider_b, findings=tuple(findings)
    )


ConfidenceLabel = Literal["high", "medium", "low", "unknown"]


@dataclass(frozen=True, slots=True, kw_only=True)
class ProviderConfidence:
    provider_id: str
    label: ConfidenceLabel
    reason_codes: tuple[str, ...]


def compute_confidence(
    *,
    provider_id: str,
    health: ProviderHealth,
    precision_clean: bool | None = None,
    gap_detection: ProviderGapDetection | None = None,
    drift_findings: int = 0,
) -> ProviderConfidence:
    """A deliberately simple, fully transparent rule — never a fabricated
    weighted score (the same "no invented composite" discipline
    `pipeline.ranking` and `providers.selection` already apply):

    - `"low"` if the provider is not `"connected"`, or any precision
      check failed, or any drift finding exists.
    - `"high"` only if connected, precision is confirmed clean, gaps
      (if checked) are clean, and there are zero drift findings.
    - `"medium"` otherwise (e.g., connected but an input wasn't checked
      at all — `None` — so nothing can be confirmed clean).
    - `"unknown"` if health itself is `"unknown"` (no heartbeat yet).
    """
    reasons: list[str] = [f"health={health.state}"]
    if health.state == "unknown":
        return ProviderConfidence(
            provider_id=provider_id, label="unknown", reason_codes=tuple(reasons)
        )
    if health.state != "connected":
        reasons.append("provider not connected")
        return ProviderConfidence(
            provider_id=provider_id, label="low", reason_codes=tuple(reasons)
        )
    if precision_clean is False:
        reasons.append("precision validation found a mismatch")
        return ProviderConfidence(
            provider_id=provider_id, label="low", reason_codes=tuple(reasons)
        )
    if gap_detection is not None and not gap_detection.clean:
        reasons.append(f"{len(gap_detection.missing_open_times)} missing interval(s)")
        return ProviderConfidence(
            provider_id=provider_id, label="low", reason_codes=tuple(reasons)
        )
    if drift_findings > 0:
        reasons.append(f"{drift_findings} drift finding(s)")
        return ProviderConfidence(
            provider_id=provider_id, label="low", reason_codes=tuple(reasons)
        )
    if precision_clean is None or gap_detection is None:
        reasons.append("not all quality checks were run")
        return ProviderConfidence(
            provider_id=provider_id, label="medium", reason_codes=tuple(reasons)
        )
    reasons.append("connected, precision clean, no gaps, no drift findings")
    return ProviderConfidence(
        provider_id=provider_id, label="high", reason_codes=tuple(reasons)
    )
