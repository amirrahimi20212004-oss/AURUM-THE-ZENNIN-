"""Conditioning dimensions (Milestone 18 "CONDITIONAL PROBABILITIES").
Every function here partitions a flat `EdgeObservation` list into
labelled groups — the raw-membership counterpart to `edge.reports`'
own `compute_*_dependency_report` functions, which group observations
but only ever return the already-*reduced* `EdgeMetrics` per group
(never the member observations themselves, which `probability.engine.
estimate_probability` needs per group to compute a Bayesian posterior
and confidence interval). The grouping *keys* mirror `edge.reports`
exactly (same "unknown"/"not_orb" fallbacks, same equal-width
confidence-bucket boundaries) for six of the eight dimensions, so a
`probability` conditional report and the equivalent `edge` dependency
report always agree on how observations are grouped, even though this
module cannot reuse `edge.reports`' own grouping helper (`_grouped_metrics`
immediately reduces to `EdgeMetrics` and is private besides).

**Two dimensions are new to this module**: Time Window (bucketed from
`EdgeObservation.time_of_day_seconds`, a field `edge` already records
but never groups by) and Risk Profile (see `group_by_risk_profile`'s
own docstring for why it is fundamentally different from the other
seven — no field for it exists anywhere on `EdgeObservation` today).
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal

from aurum_core.edge import DEFAULT_BUCKET_COUNT, EdgeObservation

DEFAULT_TIME_WINDOW_COUNT = 24
"""One bucket per UTC hour of day — `time_of_day_seconds` ranges over
`[0, 86400)`, so 24 equal-width buckets is the natural, disclosed
default (mirroring `edge.calibration.DEFAULT_BUCKET_COUNT`'s own "a
fixed, documented default, not a caller-tunable knob that could be
used to gerrymander a favourable result" rationale, applied to a
different natural quantity)."""

_SECONDS_PER_DAY = 86400


def _group(
    observations: list[EdgeObservation], key_fn: Callable[[EdgeObservation], str]
) -> dict[str, list[EdgeObservation]]:
    groups: dict[str, list[EdgeObservation]] = {}
    for o in observations:
        groups.setdefault(key_fn(o), []).append(o)
    return groups


def group_by_strategy(
    observations: list[EdgeObservation],
) -> dict[str, list[EdgeObservation]]:
    """Groups by `strategy_id` (always present)."""
    return _group(observations, lambda o: o.strategy_id)


def group_by_setup_type(
    observations: list[EdgeObservation],
) -> dict[str, list[EdgeObservation]]:
    """Groups by `setup_type` (always present) — not one of the task
    brief's eight named CONDITIONAL PROBABILITIES dimensions, kept as
    an available primitive for the same reason `edge.reports.
    compute_setup_dependency_report` exists: `probability.reports`'
    "setups" ranking questions (highest/lowest probability setups) use
    `strategy_id` as the grouping unit by convention (see `probability.
    reports.generate_probability_report`'s own docstring for why), but
    a caller wanting a `setup_type`-scoped ranking has this to build on
    without re-deriving the grouping key."""
    return _group(observations, lambda o: o.setup_type)


def group_by_regime(
    observations: list[EdgeObservation],
) -> dict[str, list[EdgeObservation]]:
    """Groups by `market_regime`; `"unknown"` when absent — never
    dropped, mirroring `edge.reports.compute_regime_dependency_report`."""
    return _group(observations, lambda o: o.market_regime or "unknown")


def group_by_session(
    observations: list[EdgeObservation],
) -> dict[str, list[EdgeObservation]]:
    """Groups by `session` (always present)."""
    return _group(observations, lambda o: o.session)


def group_by_weekday(
    observations: list[EdgeObservation],
) -> dict[str, list[EdgeObservation]]:
    """Groups by ISO weekday as a string label (`"1"`=Monday ...
    `"7"`=Sunday, UTC), mirroring `edge.reports.
    compute_weekday_dependency_report`."""
    return _group(observations, lambda o: str(o.day_of_week))


def group_by_orb_variant(
    observations: list[EdgeObservation],
) -> dict[str, list[EdgeObservation]]:
    """Groups by `orb_variant`; `"not_orb"` when absent (the
    overwhelming majority — `orb_variant` has no detector anywhere in
    this codebase, `edge.orb`'s own honesty note), mirroring `edge.
    reports.compute_orb_type_dependency_report`."""
    return _group(observations, lambda o: o.orb_variant or "not_orb")


def group_by_confidence_bucket(
    observations: list[EdgeObservation],
    *,
    bucket_count: int = DEFAULT_BUCKET_COUNT,
) -> dict[str, list[EdgeObservation]]:
    """Groups by equal-width `expected_probability` bucket, identical
    boundaries to `edge.calibration.compute_probability_buckets` /
    `edge.reports.compute_confidence_bucket_dependency_report`
    (`width = 1 / bucket_count`; `p == 1.0` falls in the final bucket).
    `"unknown"` when no probability was stated."""
    if bucket_count < 1:
        raise ValueError("bucket_count must be >= 1")
    width = Decimal(1) / Decimal(bucket_count)

    def _label(o: EdgeObservation) -> str:
        if o.expected_probability is None:
            return "unknown"
        index = int(o.expected_probability / width)
        if index >= bucket_count:
            index = bucket_count - 1
        return str(width * Decimal(index))

    return _group(observations, _label)


def group_by_time_window(
    observations: list[EdgeObservation],
    *,
    window_count: int = DEFAULT_TIME_WINDOW_COUNT,
) -> dict[str, list[EdgeObservation]]:
    """ "Time Window" (Milestone 18, new — no equivalent in `edge.
    reports`). Groups by equal-width bucket of `time_of_day_seconds`
    (always present, derived by `edge.observations` from `entry_time`)
    — `width = 86400 // window_count` seconds, plain integer floor
    division (never `float`, ADR-0003/ADR-0010's no-float discipline
    applies to this module exactly as it does to `edge`'s own bucket
    arithmetic); label is the bucket's own starting hour-of-day as a
    zero-padded two-digit string when `window_count == 24` (the
    default), or the bucket index otherwise. Real, always-derivable
    data — never `"unknown"`."""
    if window_count < 1:
        raise ValueError("window_count must be >= 1")
    width = _SECONDS_PER_DAY // window_count

    def _label(o: EdgeObservation) -> str:
        index = o.time_of_day_seconds // width
        if index >= window_count:
            index = window_count - 1
        if window_count == DEFAULT_TIME_WINDOW_COUNT:
            return f"{index:02d}"
        return str(index)

    return _group(observations, _label)


def group_by_risk_profile(
    observations: list[EdgeObservation],
    *,
    risk_profile_of: Callable[[EdgeObservation], str | None] | None = None,
) -> dict[str, list[EdgeObservation]]:
    """ "Risk Profile" (Milestone 18). **Honesty note, read before
    using this function**: `EdgeObservation` carries no `risk_profile`
    or `risk_profile_version` field anywhere — `risk.profile.
    RiskProfile` is a `risk`-module concept `edge` never recorded a
    reference to (Milestone 16/17 did not ask for one, and `edge` has
    no import path to `risk`). This function therefore has **no real
    data to group by** unless a caller supplies `risk_profile_of`, an
    explicit resolver function — the identical "explicit input, never
    autonomously fetched" discipline `edge.observations` already
    applies to its own caller-supplied Smart-Money-Concept/ORB fields
    (P-11: never fabricated by this module). With no resolver (the
    default), every observation falls into one `"unknown"` group —
    an honest statement that this dimension is currently unavailable,
    never a fabricated split."""
    resolver = risk_profile_of or (lambda _o: None)
    return _group(observations, lambda o: resolver(o) or "unknown")
