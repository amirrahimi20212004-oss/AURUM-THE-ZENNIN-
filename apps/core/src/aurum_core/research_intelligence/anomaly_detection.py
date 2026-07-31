"""Anomaly Detection (`docs/76` §10, ADR-0060) -- statistical outliers
in a caller-supplied series.

**The one genuinely new discovery engine in this milestone.** No prior
module in this platform detects anomalies under this or any other name
(surveyed directly before writing this file -- ADR-0060 Context); every
other engine in this package adapts an existing computation, this one
does not. It stays inside the platform's existing statistical toolkit
rather than inventing a new one: every point's z-score is computed via
`feature_mining.statistics.zscore`/`rolling_mean`/`rolling_stdev`,
reused unmodified.

Severity is a **fixed, ordered threshold cascade**, never a weighted
score -- the same "first matching rule is the whole explanation"
discipline `edge_intelligence.health` and `validation_intelligence
.sensitivity` already established: `|z| >= 3` is `extreme`, `|z| >= 2`
is `moderate`, anything else is not an anomaly at all and is not
returned.

One series shape covers every example the milestone names (unusual
volatility, volume anomalies, order-flow anomalies) -- `AnomalySeries
.series_kind` is what distinguishes them, not separate code paths that
would otherwise triplicate this one rule.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.feature_mining.statistics import rolling_mean, rolling_stdev, zscore
from aurum_core.research_intelligence.identifiers import derive_anomaly_signal_id
from aurum_core.research_intelligence.market_inputs import (
    AnomalySeries,
    validate_anomaly_series,
)

AnomalySeverity = Literal["moderate", "extreme"]
ALL_ANOMALY_SEVERITIES: frozenset[str] = frozenset(get_args(AnomalySeverity))

ANOMALY_SEVERITY_ORDER: tuple[AnomalySeverity, ...] = ("moderate", "extreme")

_EXTREME_FLOOR = Decimal("3")
_MODERATE_FLOOR = Decimal("2")
"""[DEFAULTS -- CONFIGURABLE]. Every function accepts both floors
explicitly; these are only the values callers get if they do not
override them. `_EXTREME_FLOOR > _MODERATE_FLOOR` is checked at import
time (module-level assertion) so the cascade can never be misconfigured
into an unreachable severity."""

assert _EXTREME_FLOOR > _MODERATE_FLOOR

_MIN_SERIES_LENGTH = 3
"""A z-score needs at least two clean points to define a stdev; three
total (leaving at least two once the point under test is excluded)
keeps every classified point's own baseline free of itself."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class AnomalySignal:
    """One discovered outlier point. `order=True` sorts by
    `(subject, series_kind, observed_at)`."""

    subject: str
    series_kind: str
    severity: AnomalySeverity
    value: Decimal
    z_score: Decimal
    observed_at: datetime
    signal_id: str
    statement: str


def classify_severity(
    z_score: Decimal,
    *,
    extreme_floor: Decimal = _EXTREME_FLOOR,
    moderate_floor: Decimal = _MODERATE_FLOOR,
) -> AnomalySeverity | None:
    """`docs/76` §10. `None` means "not anomalous" -- a legitimate,
    common outcome, never coerced into a lowest severity tier."""
    magnitude = abs(z_score)
    if magnitude >= extreme_floor:
        return "extreme"
    if magnitude >= moderate_floor:
        return "moderate"
    return None


def detect_anomalies(
    raw_series: AnomalySeries,
    *,
    extreme_floor: Decimal = _EXTREME_FLOOR,
    moderate_floor: Decimal = _MODERATE_FLOOR,
) -> tuple[AnomalySignal, ...]:
    """`docs/76` §10. Each point's z-score is computed against the mean
    and sample standard deviation of the **whole series**, including
    itself -- a single, disclosed choice (a leave-one-out baseline would
    make every classification's own denominator depend on which point is
    under test, a subtler and harder-to-reproduce rule for no
    accuracy benefit at this scale)."""
    series = validate_anomaly_series(raw_series)
    if len(series.values) < _MIN_SERIES_LENGTH:
        return ()
    mean = rolling_mean(series.values)
    stdev = rolling_stdev(series.values)
    if mean is None or stdev is None or stdev == 0:
        return ()
    signals: list[AnomalySignal] = []
    for value, observed_at in zip(series.values, series.timestamps, strict=True):
        score = zscore(value, mean=mean, stdev=stdev)
        if score is None:
            continue
        severity = classify_severity(
            score, extreme_floor=extreme_floor, moderate_floor=moderate_floor
        )
        if severity is None:
            continue
        signals.append(
            AnomalySignal(
                subject=series.subject,
                series_kind=series.series_kind,
                severity=severity,
                value=value,
                z_score=score,
                observed_at=observed_at,
                signal_id=derive_anomaly_signal_id(
                    subject=series.subject,
                    series_kind=series.series_kind,
                    observed_at=observed_at.isoformat(),
                    severity=severity,
                ),
                statement=(
                    f"{series.subject} was observed with a {severity} {series.series_kind} "
                    f"anomaly (z-score {score}) at {observed_at.isoformat()}."
                ),
            )
        )
    return tuple(sorted(signals))


def anomalies_of_severity(
    signals: tuple[AnomalySignal, ...], *, severity: AnomalySeverity
) -> tuple[AnomalySignal, ...]:
    """`docs/76` §10."""
    return tuple(s for s in signals if s.severity == severity)
