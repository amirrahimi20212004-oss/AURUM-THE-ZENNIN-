"""Historical Similarity infrastructure (Milestone 5 task: "create
infrastructure for future similarity analysis only... Do NOT fabricate
probabilities or claim predictive edge").

This module answers exactly one question, descriptively: *"of the
historical samples matching this strategy/regime/session/volatility
bucket, how many are there, and how far — in feature space — is each
from the current situation?"* It never turns that into a win rate, an
expected value, a confidence score, or any other predictive claim.
There is no field here an over-eager caller could mistake for "this
means the trade will work" — only counts, distances, and references
back to the exact data the count was drawn from.

Deliberately a **pure, offline** function: it takes an explicit
`pool: Sequence[HistoricalSample]` the caller assembles (e.g., from
`research`'s own persisted `TradeRow`/`ExperimentRecord` history) rather
than querying anything itself, mirroring `pipeline.eligibility`/
`.validation`/`.ranking`'s "engine decides, caller gathers" convention.
This is also *why* it is not wired into live `pipeline.ranking`
(Milestone 5) — `pipeline` cannot import `research` (docs/03 §4's
import matrix is one-directional, research -> pipeline never the
reverse) — `pipeline.ranking`'s `historical_similarity_score` input
stays `None`/neutral until a future milestone builds an offline job
that runs this module and republishes its output somewhere `pipeline`
is allowed to read (e.g. a `registry`-owned reference table). No such
job exists yet; inventing one was out of this milestone's scope.

`volatility_class` is an opaque, caller-supplied label, not something
this module derives from ATR — no approved volatility-bucket
thresholds exist yet (the same open-threshold state as DOC-14's
`atr_floor`, OD-3). Passing `None` means "not conditioning on
volatility," never "unknown treated as a match."
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

SimilarityBasis = Literal["matched", "insufficient_history"]


def _require_nonempty(value: str, *, field_name: str) -> None:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


@dataclass(frozen=True, slots=True, kw_only=True)
class HistoricalSample:
    """One historical, already-resolved reference point (e.g. a prior
    backtest trade) available for similarity comparison."""

    sample_id: str
    strategy_id: str
    regime: str
    session: str
    volatility_class: str | None
    feature_vector: Mapping[str, Decimal]
    dataset_reference: str
    snapshot_reference: str | None

    def __post_init__(self) -> None:
        _require_nonempty(self.sample_id, field_name="sample_id")
        _require_nonempty(self.strategy_id, field_name="strategy_id")
        _require_nonempty(self.regime, field_name="regime")
        _require_nonempty(self.session, field_name="session")
        _require_nonempty(self.dataset_reference, field_name="dataset_reference")


@dataclass(frozen=True, slots=True, kw_only=True)
class SimilarityQuery:
    strategy_id: str
    regime: str
    session: str
    volatility_class: str | None
    feature_vector: Mapping[str, Decimal]
    dataset_references: tuple[str, ...] = ()
    """Restrict the search pool to these dataset references only; empty
    means unrestricted (search every dataset the pool contains)."""

    def __post_init__(self) -> None:
        _require_nonempty(self.strategy_id, field_name="strategy_id")
        _require_nonempty(self.regime, field_name="regime")
        _require_nonempty(self.session, field_name="session")


@dataclass(frozen=True, slots=True, kw_only=True)
class SimilarityMatch:
    sample_id: str
    feature_distance: Decimal
    dataset_reference: str
    snapshot_reference: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class SimilarityResult:
    strategy_id: str
    regime: str
    session: str
    volatility_class: str | None
    historical_sample_count: int
    matches: tuple[SimilarityMatch, ...]
    dataset_references: tuple[str, ...]
    snapshot_references: tuple[str, ...]
    basis: SimilarityBasis

    def __post_init__(self) -> None:
        if self.historical_sample_count < 0:
            raise ValueError("historical_sample_count must be >= 0")
        if (self.historical_sample_count == 0) != (
            self.basis == "insufficient_history"
        ):
            raise ValueError(
                "basis must be 'insufficient_history' if and only if historical_sample_count is 0"
            )


def compute_feature_distance(
    query_vector: Mapping[str, Decimal], sample_vector: Mapping[str, Decimal]
) -> Decimal:
    """Euclidean distance over the feature keys the two vectors share.
    Deterministic and order-independent (`shared_keys` is sorted before
    reduction). Keys present in only one vector are ignored rather than
    treated as a zero difference — a partially-populated sample should
    never look artificially close just because it is missing data."""
    shared_keys = sorted(set(query_vector) & set(sample_vector))
    if not shared_keys:
        raise ValueError("query_vector and sample_vector share no feature keys")
    total = sum(
        ((query_vector[key] - sample_vector[key]) ** 2 for key in shared_keys),
        start=Decimal(0),
    )
    return total.sqrt()


def find_similar_samples(
    *, query: SimilarityQuery, pool: Sequence[HistoricalSample], max_matches: int = 20
) -> SimilarityResult:
    """Filter `pool` to samples matching `query`'s strategy/regime/
    session (and volatility_class/dataset_references when supplied),
    rank the matches by feature distance (closest first), and report
    only counts, distances, and references — never a probability."""
    if max_matches < 1:
        raise ValueError("max_matches must be >= 1")

    candidates = [
        sample
        for sample in pool
        if sample.strategy_id == query.strategy_id
        and sample.regime == query.regime
        and sample.session == query.session
        and (
            query.volatility_class is None
            or sample.volatility_class == query.volatility_class
        )
        and (
            not query.dataset_references
            or sample.dataset_reference in query.dataset_references
        )
    ]

    if not candidates:
        return SimilarityResult(
            strategy_id=query.strategy_id,
            regime=query.regime,
            session=query.session,
            volatility_class=query.volatility_class,
            historical_sample_count=0,
            matches=(),
            dataset_references=(),
            snapshot_references=(),
            basis="insufficient_history",
        )

    scored = sorted(
        (
            SimilarityMatch(
                sample_id=sample.sample_id,
                feature_distance=compute_feature_distance(
                    query.feature_vector, sample.feature_vector
                ),
                dataset_reference=sample.dataset_reference,
                snapshot_reference=sample.snapshot_reference,
            )
            for sample in candidates
        ),
        key=lambda match: (match.feature_distance, match.sample_id),
    )

    return SimilarityResult(
        strategy_id=query.strategy_id,
        regime=query.regime,
        session=query.session,
        volatility_class=query.volatility_class,
        historical_sample_count=len(candidates),
        matches=tuple(scored[:max_matches]),
        dataset_references=tuple(
            sorted({sample.dataset_reference for sample in candidates})
        ),
        snapshot_references=tuple(
            sorted(
                {
                    sample.snapshot_reference
                    for sample in candidates
                    if sample.snapshot_reference
                }
            )
        ),
        basis="matched",
    )
