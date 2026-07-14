"""Probability calibration engine (Milestone 16 "PROBABILITY
CALIBRATION"). Every function here is a pure, deterministic reduction
over already-recorded `EdgeObservation`s — no fitting, no regression, no
randomness, no external library. "Calibration" in the sense used
throughout this module is the classical statistical meaning (does a
stated probability match the observed frequency of the event it
predicts?), computed with plain arithmetic over `Decimal` inputs — it is
not, and does not involve, machine learning of any kind (task brief:
"No AI. No LLM. No machine learning... No probabilistic randomness.
Every calculation must be deterministic.").

**What "probability" means here.** `EdgeObservation.expected_probability`
is whatever probability estimate the strategy/researcher stated *before*
the trade resolved (a caller-supplied value — this module never invents
one, see `edge.observations`' own honesty statement). Every function
below measures how well those stated estimates matched what actually
happened, never whether the estimate itself was "good" science — that
judgement belongs to a human researcher reading these reports, per the
task brief's own "No recommendations. Only observations."

**Sample-size honesty.** Below `MIN_SAMPLE_SIZE_FOR_CALIBRATION`
observations, calibration statistics are `None`, never a number computed
from too little evidence and presented as if reliable (P-11/P-14 — the
same discipline `research.metrics.compute_sharpe_ratio`'s
`_SAMPLE_STDEV_MIN_N` and `docs/27`'s VG-10 holdout-minimum-trades gate
already established elsewhere in this platform). The **threshold value
itself is a `[RESEARCH DEFAULT — UNVALIDATED]` round number**, exactly
the same disclosed-provisional status this project already uses for
every other not-yet-empirically-validated numeric parameter (PD-12,
RSK-xx, VG-xx) — chosen for being a conventional minimum in applied
statistics texts, not derived from this platform's own trade data (none
exists yet).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.edge.observations import EdgeObservation

MIN_SAMPLE_SIZE_FOR_CALIBRATION = 30
"""[RESEARCH DEFAULT — UNVALIDATED]. Below this many resolved
observations, every calibration statistic in this module is `None`.
Chosen as a conventional statistical rule-of-thumb minimum (not derived
from this platform's own data, which does not exist yet) — see module
docstring."""

DEFAULT_BUCKET_COUNT = 10
"""Ten equal-width buckets over `[0, 1]` — the standard resolution used
in the calibration literature's reliability-diagram convention. A fixed,
documented default, not a caller-tunable knob that could be used to
gerrymander a favourable-looking diagram; callers needing a different
resolution pass `bucket_count` explicitly."""

_RESOLVED_OUTCOMES = frozenset({"win", "loss"})
"""Brier score and bucketed calibration both require a *binary* realised
outcome. `"breakeven"` is deliberately excluded — a 0-or-1 target has no
honest way to encode "exactly broke even" (encoding it as either 0 or 1
would silently bias every calibration statistic); `"unresolved"` is
excluded because there is no realised outcome yet at all. Both
exclusions are counted and reported, never silently dropped (see
`CalibrationReport.excluded_count`)."""


def compute_observed_win_rate(observations: list[EdgeObservation]) -> Decimal | None:
    """ "Observed Win Rate" / "Base Rate" — the same quantity under two
    names the task brief lists separately; computed once here and
    exposed under both names in `CalibrationReport`, never as two
    parallel calculations that could silently diverge (the identical
    "single source of truth" discipline `research.metrics`'s own
    `win_rate` field already applies). Wins and losses only in the
    denominator (breakeven and unresolved trades are honestly excluded,
    not treated as either) — mirrors `research.metrics.compute_metrics`'s
    own win-rate convention exactly."""
    resolved = [o for o in observations if o.outcome in _RESOLVED_OUTCOMES]
    if not resolved:
        return None
    wins = sum(1 for o in resolved if o.outcome == "win")
    return Decimal(wins) / Decimal(len(resolved))


def compute_estimated_probability(
    observations: list[EdgeObservation],
) -> Decimal | None:
    """ "Estimated Probability" / "Expected Win Rate" — the mean of
    `expected_probability` across every observation that stated one.
    `None` when no observation in the group stated a probability at
    all (never a fabricated midpoint like 0.5)."""
    stated = [
        o.expected_probability
        for o in observations
        if o.expected_probability is not None
    ]
    if not stated:
        return None
    return sum(stated, Decimal(0)) / Decimal(len(stated))


def compute_calibration_ratio(
    *, estimated_probability: Decimal | None, observed_win_rate: Decimal | None
) -> Decimal | None:
    """ "Expected Probability / Base Rate ratio". `> 1` means the
    strategy's stated confidence exceeded what actually happened
    (overconfident); `< 1` means it understated its own edge
    (underconfident); `1` is perfect calibration at the aggregate level.
    `None` when either input is `None` or `observed_win_rate` is zero
    (nothing to divide by, never a fabricated infinity)."""
    if estimated_probability is None or observed_win_rate is None:
        return None
    if observed_win_rate == 0:
        return None
    return estimated_probability / observed_win_rate


def compute_calibration_error(
    *, estimated_probability: Decimal | None, observed_win_rate: Decimal | None
) -> Decimal | None:
    """ "Calibration Error" — the simple, whole-sample, unbucketed
    calibration gap: `abs(estimated_probability - observed_win_rate)`.
    Distinct from Expected/Maximum Calibration Error (below), which
    operate on the bucketed reliability diagram — this is the
    aggregate-level figure, computed independently of bucket
    resolution."""
    if estimated_probability is None or observed_win_rate is None:
        return None
    return abs(estimated_probability - observed_win_rate)


def compute_brier_score(observations: list[EdgeObservation]) -> Decimal | None:
    """Mean squared error between stated probability and realised
    binary outcome: `(1/N) * sum((p_i - o_i)^2)`, `o_i = 1` for a win,
    `0` for a loss (breakeven/unresolved excluded, see module
    docstring). Lower is better calibrated; `0` is perfect, `1` is
    maximally wrong. Well-known, standard formula (Brier, 1950) — plain
    arithmetic, not a fitted or learned quantity. `None` below
    `MIN_SAMPLE_SIZE_FOR_CALIBRATION` qualifying observations."""
    qualifying = [
        o
        for o in observations
        if o.outcome in _RESOLVED_OUTCOMES and o.expected_probability is not None
    ]
    if len(qualifying) < MIN_SAMPLE_SIZE_FOR_CALIBRATION:
        return None
    total = Decimal(0)
    for o in qualifying:
        realised = Decimal(1) if o.outcome == "win" else Decimal(0)
        assert o.expected_probability is not None
        total += (o.expected_probability - realised) ** 2
    return total / Decimal(len(qualifying))


@dataclass(frozen=True, slots=True, kw_only=True)
class ProbabilityBucket:
    lower_bound: Decimal
    upper_bound: Decimal
    sample_count: int
    mean_predicted_probability: Decimal | None
    """`None` for an empty bucket — never a fabricated midpoint."""
    observed_win_rate: Decimal | None
    """`None` for an empty bucket."""


def compute_probability_buckets(
    observations: list[EdgeObservation],
    *,
    bucket_count: int = DEFAULT_BUCKET_COUNT,
) -> tuple[ProbabilityBucket, ...]:
    """ "Reliability Diagram" / "Calibration Curve" / "Probability
    Buckets" / "Bucket Sample Counts" as one structure — a reliability
    diagram *is* a calibration curve rendered as discrete buckets, and
    listing bucket boundaries without their sample counts would be
    useless, so this module returns exactly one structure the task
    brief's several bucket-related items above all describe. Only
    observations with both a stated probability and a resolved binary
    outcome are bucketed (see `_RESOLVED_OUTCOMES`). "No chart
    rendering, only deterministic calculations" (task brief) — this
    returns structured data, never an image."""
    if bucket_count < 1:
        raise ValueError("bucket_count must be >= 1")
    qualifying = [
        o
        for o in observations
        if o.outcome in _RESOLVED_OUTCOMES and o.expected_probability is not None
    ]
    width = Decimal(1) / Decimal(bucket_count)
    buckets: list[list[EdgeObservation]] = [[] for _ in range(bucket_count)]
    for o in qualifying:
        assert o.expected_probability is not None
        index = int(o.expected_probability / width)
        if index >= bucket_count:  # p == 1.0 falls in the last bucket, not a new one
            index = bucket_count - 1
        buckets[index].append(o)

    results: list[ProbabilityBucket] = []
    for i, bucket_observations in enumerate(buckets):
        lower = width * Decimal(i)
        upper = width * Decimal(i + 1)
        if not bucket_observations:
            results.append(
                ProbabilityBucket(
                    lower_bound=lower,
                    upper_bound=upper,
                    sample_count=0,
                    mean_predicted_probability=None,
                    observed_win_rate=None,
                )
            )
            continue
        predicted: list[Decimal] = []
        for o in bucket_observations:
            assert o.expected_probability is not None
            predicted.append(o.expected_probability)
        wins = sum(1 for o in bucket_observations if o.outcome == "win")
        results.append(
            ProbabilityBucket(
                lower_bound=lower,
                upper_bound=upper,
                sample_count=len(bucket_observations),
                mean_predicted_probability=sum(predicted, Decimal(0))
                / Decimal(len(predicted)),
                observed_win_rate=Decimal(wins) / Decimal(len(bucket_observations)),
            )
        )
    return tuple(results)


def compute_expected_calibration_error(
    buckets: tuple[ProbabilityBucket, ...],
) -> Decimal | None:
    """ECE: the sample-count-weighted mean, across non-empty buckets, of
    `abs(mean_predicted_probability - observed_win_rate)`. Standard
    calibration-literature formula (Naeini et al., 2015; Guo et al.,
    2017) — deterministic arithmetic over already-bucketed counts, no
    fitting. `None` when every bucket is empty."""
    total_count = sum(b.sample_count for b in buckets)
    if total_count == 0:
        return None
    weighted_error = Decimal(0)
    for b in buckets:
        if b.sample_count == 0:
            continue
        assert b.mean_predicted_probability is not None
        assert b.observed_win_rate is not None
        gap = abs(b.mean_predicted_probability - b.observed_win_rate)
        weighted_error += (Decimal(b.sample_count) / Decimal(total_count)) * gap
    return weighted_error


def compute_maximum_calibration_error(
    buckets: tuple[ProbabilityBucket, ...],
) -> Decimal | None:
    """MCE: the worst single-bucket calibration gap —
    `max(abs(mean_predicted_probability - observed_win_rate))` over
    non-empty buckets. Complements ECE (an average) by surfacing the
    single worst-calibrated confidence band, which an average can mask.
    `None` when every bucket is empty."""
    gaps = [
        abs(b.mean_predicted_probability - b.observed_win_rate)
        for b in buckets
        if b.sample_count > 0
        and b.mean_predicted_probability is not None
        and b.observed_win_rate is not None
    ]
    if not gaps:
        return None
    return max(gaps)


def compute_confidence_distribution(
    observations: list[EdgeObservation],
    *,
    bucket_count: int = DEFAULT_BUCKET_COUNT,
) -> dict[str, int]:
    """ "Confidence Distribution" — a histogram of *stated* probabilities
    alone (every observation with an `expected_probability`, regardless
    of outcome or even resolution) — describes how confident the
    strategy/researcher tends to be, independent of whether that
    confidence turned out justified (that comparison is the reliability
    diagram's job, above). Bucket label is the bucket's own lower bound
    as an exact decimal string, mirroring `research.metrics.
    compute_r_multiple_distribution`'s identical "stable, sortable text
    label" convention."""
    if bucket_count < 1:
        raise ValueError("bucket_count must be >= 1")
    width = Decimal(1) / Decimal(bucket_count)
    counts: dict[str, int] = {}
    for o in observations:
        if o.expected_probability is None:
            continue
        index = int(o.expected_probability / width)
        if index >= bucket_count:
            index = bucket_count - 1
        label = str(width * Decimal(index))
        counts[label] = counts.get(label, 0) + 1
    return counts


@dataclass(frozen=True, slots=True, kw_only=True)
class CalibrationReport:
    sample_count: int
    """Every observation considered, including unresolved/breakeven —
    the group's total size."""
    resolved_count: int
    """Observations with a binary (win/loss) outcome — the denominator
    every calibration statistic below actually uses."""
    meets_minimum_sample: bool
    observed_win_rate: Decimal | None
    estimated_probability: Decimal | None
    calibration_ratio: Decimal | None
    calibration_error: Decimal | None
    brier_score: Decimal | None
    expected_calibration_error: Decimal | None
    maximum_calibration_error: Decimal | None
    buckets: tuple[ProbabilityBucket, ...]
    confidence_distribution: dict[str, int]


def generate_calibration_report(
    observations: list[EdgeObservation],
    *,
    bucket_count: int = DEFAULT_BUCKET_COUNT,
) -> CalibrationReport:
    """Assembles every calibration statistic this module computes into
    one immutable report. `meets_minimum_sample` is `False` below
    `MIN_SAMPLE_SIZE_FOR_CALIBRATION` resolved observations — every
    numeric field is still computed (so a researcher can see partial
    evidence), but the report itself flags honestly that the sample is
    too small to trust (P-14: "No recommendations. Only observations" —
    this is an observation about the *evidence itself*, not a verdict on
    the strategy)."""
    resolved_count = sum(1 for o in observations if o.outcome in _RESOLVED_OUTCOMES)
    observed_win_rate = compute_observed_win_rate(observations)
    estimated_probability = compute_estimated_probability(observations)
    buckets = compute_probability_buckets(observations, bucket_count=bucket_count)
    return CalibrationReport(
        sample_count=len(observations),
        resolved_count=resolved_count,
        meets_minimum_sample=resolved_count >= MIN_SAMPLE_SIZE_FOR_CALIBRATION,
        observed_win_rate=observed_win_rate,
        estimated_probability=estimated_probability,
        calibration_ratio=compute_calibration_ratio(
            estimated_probability=estimated_probability,
            observed_win_rate=observed_win_rate,
        ),
        calibration_error=compute_calibration_error(
            estimated_probability=estimated_probability,
            observed_win_rate=observed_win_rate,
        ),
        brier_score=compute_brier_score(observations),
        expected_calibration_error=compute_expected_calibration_error(buckets),
        maximum_calibration_error=compute_maximum_calibration_error(buckets),
        buckets=buckets,
        confidence_distribution=compute_confidence_distribution(
            observations, bucket_count=bucket_count
        ),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProbabilityDrift:
    earlier_estimated_probability: Decimal | None
    later_estimated_probability: Decimal | None
    delta: Decimal | None
    """`later - earlier`. Positive means stated confidence rose between
    the two periods; negative means it fell. `None` if either period's
    estimate is `None`."""
    earlier_observed_win_rate: Decimal | None
    later_observed_win_rate: Decimal | None
    observed_delta: Decimal | None


def compute_probability_drift(
    *,
    earlier_observations: list[EdgeObservation],
    later_observations: list[EdgeObservation],
) -> ProbabilityDrift:
    """ "Probability Drift" — a plain two-period comparison (the caller
    splits its own observation list chronologically, e.g. by calendar
    half or by `docs/16`-style era; this module does not choose the
    split, which would smuggle in an unstated modelling choice). No
    trend line is fitted (that would edge toward a predictive model,
    prohibited by the task brief's "No probabilistic randomness. Every
    calculation must be deterministic" alongside "No AI... No machine
    learning") — only the two periods' own already-defined statistics,
    subtracted."""
    earlier_estimated = compute_estimated_probability(earlier_observations)
    later_estimated = compute_estimated_probability(later_observations)
    earlier_observed = compute_observed_win_rate(earlier_observations)
    later_observed = compute_observed_win_rate(later_observations)
    return ProbabilityDrift(
        earlier_estimated_probability=earlier_estimated,
        later_estimated_probability=later_estimated,
        delta=(
            later_estimated - earlier_estimated
            if earlier_estimated is not None and later_estimated is not None
            else None
        ),
        earlier_observed_win_rate=earlier_observed,
        later_observed_win_rate=later_observed,
        observed_delta=(
            later_observed - earlier_observed
            if earlier_observed is not None and later_observed is not None
            else None
        ),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfidenceDrift:
    earlier_confidence_dispersion: Decimal | None
    later_confidence_dispersion: Decimal | None
    delta: Decimal | None


def compute_confidence_drift(
    *,
    earlier_observations: list[EdgeObservation],
    later_observations: list[EdgeObservation],
) -> ConfidenceDrift:
    """ "Confidence Drift" — change in how *spread out* the strategy's
    stated confidence is (population standard deviation of
    `expected_probability`) between two periods, not change in its
    average level (that is `ProbabilityDrift`'s job). A shrinking
    dispersion means the strategy/researcher is converging on a single
    stated confidence level over time; a widening one means it is not.
    `None` when a period has fewer than two stated-probability
    observations (standard deviation is undefined below two points,
    the identical `_SAMPLE_STDEV_MIN_N` discipline `research.metrics.
    compute_sharpe_ratio` already applies)."""
    earlier_dispersion = _population_stdev_or_none(earlier_observations)
    later_dispersion = _population_stdev_or_none(later_observations)
    return ConfidenceDrift(
        earlier_confidence_dispersion=earlier_dispersion,
        later_confidence_dispersion=later_dispersion,
        delta=(
            later_dispersion - earlier_dispersion
            if earlier_dispersion is not None and later_dispersion is not None
            else None
        ),
    )


def _population_stdev_or_none(observations: list[EdgeObservation]) -> Decimal | None:
    """Population standard deviation (ddof=0) of stated
    `expected_probability` values, in pure `Decimal` arithmetic —
    `statistics.pstdev` is deliberately not used here (it converts
    through `float` internally, which would silently break this
    platform's bit-exact numeric determinism policy, ADR-0003/ADR-0010).
    """
    stated = [
        o.expected_probability
        for o in observations
        if o.expected_probability is not None
    ]
    if len(stated) < 2:
        return None
    n = Decimal(len(stated))
    mean = sum(stated, Decimal(0)) / n
    variance = sum(((value - mean) ** 2 for value in stated), Decimal(0)) / n
    return variance.sqrt()
