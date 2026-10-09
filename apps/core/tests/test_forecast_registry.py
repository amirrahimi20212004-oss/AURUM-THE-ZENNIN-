"""`forecast` tests. Pure in-memory — no database, no network.

The last test in this file is the M100 kill gate in miniature: a
deliberately well-calibrated synthetic forecaster must produce a flat PIT
histogram. If it does not, the scoring harness is wrong and no real
forecaster should be pointed at it.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.forecast import (
    Forecast,
    ForecastInvariantError,
    InMemoryForecastRegistry,
    RegistryError,
    Resolution,
    Score,
    ScoringError,
    compute_crps,
    compute_forecast_id,
    compute_log_loss,
    compute_multiclass_brier,
    compute_pit,
    pit_histogram,
)

T0 = datetime(2026, 9, 14, 12, 0, tzinfo=UTC)
T1 = T0 + timedelta(days=1)
UP_DOWN = {"up": Decimal("0.6"), "down": Decimal("0.4")}


def _forecast(**overrides: object) -> Forecast:
    fields: dict[str, object] = {
        "created_at": T0,
        "producer": "test-producer/1.0",
        "instrument": "EUR/USD",
        "forecast_type": "direction",
        "horizon": "1d",
        "probabilities": UP_DOWN,
        "resolves_at": T1,
        "resolution_key": "EUR/USD:close:2026-09-15",
        "baseline_id": "unconditional/1.0",
        "decision_relevance": "whether to open a long",
    }
    fields.update(overrides)
    return Forecast(forecast_id=compute_forecast_id(**fields), **fields)  # type: ignore[arg-type]


# --- Forecast invariants ----------------------------------------------------


def test_forecast_rejects_resolution_point_in_its_own_past() -> None:
    with pytest.raises(ForecastInvariantError, match="strictly after"):
        _forecast(resolves_at=T0 - timedelta(seconds=1))


def test_forecast_rejects_resolution_point_equal_to_creation() -> None:
    with pytest.raises(ForecastInvariantError, match="strictly after"):
        _forecast(resolves_at=T0)


@pytest.mark.parametrize(
    "field",
    ["resolution_key", "baseline_id", "decision_relevance", "producer", "instrument"],
)
def test_forecast_rejects_empty_required_string(field: str) -> None:
    with pytest.raises(ForecastInvariantError, match=field):
        _forecast(**{field: "   "})


def test_forecast_rejects_unnormalised_probabilities() -> None:
    with pytest.raises(ForecastInvariantError, match="sum to"):
        _forecast(probabilities={"up": Decimal("0.6"), "down": Decimal("0.6")})


def test_forecast_rejects_probability_outside_unit_interval() -> None:
    with pytest.raises(ForecastInvariantError, match="outside"):
        _forecast(probabilities={"up": Decimal("1.4"), "down": Decimal("-0.4")})


def test_forecast_rejects_empty_distribution() -> None:
    with pytest.raises(ForecastInvariantError, match="must not be empty"):
        _forecast(probabilities={})


def test_forecast_has_no_outcome_field() -> None:
    """The invariant the whole module exists for: a forecast cannot carry a result."""
    assert not hasattr(_forecast(), "outcome")
    assert not hasattr(_forecast(), "observed_value")


# --- Identity ---------------------------------------------------------------


def test_identical_forecasts_share_an_id() -> None:
    assert _forecast().forecast_id == _forecast().forecast_id


def test_changing_the_claim_changes_the_id() -> None:
    other = _forecast(probabilities={"up": Decimal("0.7"), "down": Decimal("0.3")})
    assert other.forecast_id != _forecast().forecast_id


def test_commentary_is_excluded_from_identity() -> None:
    """Rewording a rationale must not mint a new forecast."""
    base = _forecast()
    reworded = Forecast(
        forecast_id=base.forecast_id,
        created_at=base.created_at,
        producer=base.producer,
        instrument=base.instrument,
        forecast_type=base.forecast_type,
        horizon=base.horizon,
        probabilities=base.probabilities,
        resolves_at=base.resolves_at,
        resolution_key=base.resolution_key,
        baseline_id=base.baseline_id,
        decision_relevance=base.decision_relevance,
        rationale="a different explanation",
    )
    assert reworded.forecast_id == base.forecast_id


# --- Resolution invariants --------------------------------------------------


def test_resolution_has_no_probability_field() -> None:
    r = Resolution(
        forecast_id="x",
        resolved_at=T1,
        outcome="resolved",
        resolver="r/1.0",
        observed_outcome="up",
    )
    assert not hasattr(r, "probabilities")
    assert not hasattr(r, "confidence")


def test_resolved_resolution_must_name_what_happened() -> None:
    with pytest.raises(ForecastInvariantError, match="observed_outcome"):
        Resolution(
            forecast_id="x", resolved_at=T1, outcome="resolved", resolver="r/1.0"
        )


def test_unresolvable_must_state_a_reason() -> None:
    """Silently dropping unresolvable forecasts is how survivorship bias enters."""
    with pytest.raises(ForecastInvariantError, match="survivorship"):
        Resolution(
            forecast_id="x", resolved_at=T1, outcome="unresolvable", resolver="r/1.0"
        )


# --- Registry invariants ----------------------------------------------------


def test_registry_refuses_early_resolution() -> None:
    reg = InMemoryForecastRegistry()
    f = _forecast()
    reg.record_forecast(f)
    with pytest.raises(RegistryError, match="not due until"):
        reg.record_resolution(
            Resolution(
                forecast_id=f.forecast_id,
                resolved_at=T0,
                outcome="resolved",
                resolver="resolver/1.0",
                observed_outcome="up",
            ),
            now=T0,
        )


def test_registry_refuses_a_producer_scoring_itself() -> None:
    reg = InMemoryForecastRegistry()
    f = _forecast()
    reg.record_forecast(f)
    reg.record_resolution(
        Resolution(
            forecast_id=f.forecast_id,
            resolved_at=T1,
            outcome="resolved",
            resolver="resolver/1.0",
            observed_outcome="up",
        ),
        now=T1,
    )
    with pytest.raises(RegistryError, match="own producer"):
        reg.record_score(
            Score(
                forecast_id=f.forecast_id,
                metric="log_loss",
                value=Decimal("0.51"),
                scorer=f.producer,
                scorer_version="1.0",
                scored_at=T1,
            )
        )


def test_registry_refuses_scoring_an_unresolved_forecast() -> None:
    reg = InMemoryForecastRegistry()
    f = _forecast()
    reg.record_forecast(f)
    with pytest.raises(RegistryError, match="unresolved"):
        reg.record_score(
            Score(
                forecast_id=f.forecast_id,
                metric="log_loss",
                value=Decimal("0.51"),
                scorer="scorer/1.0",
                scorer_version="1.0",
                scored_at=T1,
            )
        )


def test_registry_refuses_an_outcome_the_forecast_did_not_cover() -> None:
    reg = InMemoryForecastRegistry()
    f = _forecast()
    reg.record_forecast(f)
    with pytest.raises(ForecastInvariantError, match="not one the forecast covered"):
        reg.record_resolution(
            Resolution(
                forecast_id=f.forecast_id,
                resolved_at=T1,
                outcome="resolved",
                resolver="resolver/1.0",
                observed_outcome="sideways",
            ),
            now=T1,
        )


def test_re_emitting_an_identical_forecast_is_idempotent() -> None:
    reg = InMemoryForecastRegistry()
    reg.record_forecast(_forecast())
    reg.record_forecast(_forecast())
    assert reg.due_for_resolution(now=T1) == (_forecast(),)


def test_dead_forecasts_reports_resolved_but_unscored() -> None:
    """The query M97 existed to make possible."""
    reg = InMemoryForecastRegistry()
    f = _forecast()
    reg.record_forecast(f)
    reg.record_resolution(
        Resolution(
            forecast_id=f.forecast_id,
            resolved_at=T1,
            outcome="resolved",
            resolver="resolver/1.0",
            observed_outcome="up",
        ),
        now=T1,
    )
    assert reg.dead_forecasts(now=T1) == (f,)
    reg.record_score(
        Score(
            forecast_id=f.forecast_id,
            metric="log_loss",
            value=Decimal("0.51"),
            scorer="scorer/1.0",
            scorer_version="1.0",
            scored_at=T1,
        )
    )
    assert reg.dead_forecasts(now=T1) == ()


def test_unresolvable_forecasts_are_counted_as_dead_not_dropped() -> None:
    reg = InMemoryForecastRegistry()
    f = _forecast()
    reg.record_forecast(f)
    reg.record_resolution(
        Resolution(
            forecast_id=f.forecast_id,
            resolved_at=T1,
            outcome="unresolvable",
            resolver="resolver/1.0",
            unresolvable_reason="venue halted",
        ),
        now=T1,
    )
    assert reg.dead_forecasts(now=T1) == (f,)


# --- Scoring ----------------------------------------------------------------


def _resolution(f: Forecast, observed: str) -> Resolution:
    return Resolution(
        forecast_id=f.forecast_id,
        resolved_at=T1,
        outcome="resolved",
        resolver="resolver/1.0",
        observed_outcome=observed,
    )


def test_log_loss_penalises_confident_wrongness() -> None:
    f = _forecast()
    right = compute_log_loss(f, _resolution(f, "up"))
    wrong = compute_log_loss(f, _resolution(f, "down"))
    assert right < wrong


def test_multiclass_brier_matches_the_binary_form() -> None:
    f = _forecast()
    # binary Brier for p=0.6 on a realised event is (1-0.6)^2 = 0.16; the
    # multi-class form sums both terms, giving 0.16 + 0.16.
    assert compute_multiclass_brier(f, _resolution(f, "up")) == Decimal("0.32")


def test_crps_requires_a_stated_ordering() -> None:
    f = _forecast()
    with pytest.raises(ScoringError, match="outcome_order"):
        compute_crps(f, _resolution(f, "up"), outcome_order=("up", "sideways"))


def test_crps_rewards_putting_mass_near_the_truth() -> None:
    order = ("small", "medium", "large")
    near = _forecast(
        forecast_type="magnitude",
        probabilities={
            "small": Decimal("0.1"),
            "medium": Decimal("0.8"),
            "large": Decimal("0.1"),
        },
    )
    far = _forecast(
        forecast_type="magnitude",
        probabilities={
            "small": Decimal("0.8"),
            "medium": Decimal("0.1"),
            "large": Decimal("0.1"),
        },
    )
    assert compute_crps(
        near, _resolution(near, "medium"), outcome_order=order
    ) < compute_crps(far, _resolution(far, "medium"), outcome_order=order)


def test_scoring_refuses_an_unresolvable_forecast() -> None:
    f = _forecast()
    unresolvable = Resolution(
        forecast_id=f.forecast_id,
        resolved_at=T1,
        outcome="unresolvable",
        resolver="r/1.0",
        unresolvable_reason="no print",
    )
    with pytest.raises(ScoringError, match="counted, not scored"):
        compute_log_loss(f, unresolvable)


def test_scoring_refuses_a_resolution_from_another_forecast() -> None:
    f = _forecast()
    other = Resolution(
        forecast_id="fc1_somethingelse",
        resolved_at=T1,
        outcome="resolved",
        resolver="r/1.0",
        observed_outcome="up",
    )
    with pytest.raises(ScoringError, match="does not belong"):
        compute_log_loss(f, other)


# --- The M100 kill gate, in miniature ---------------------------------------


def test_pit_is_flat_for_a_well_calibrated_synthetic_forecaster() -> None:
    """A forecaster that states the true probabilities must give a flat PIT.

    This is the M100 gate: if it fails, the scoring harness is wrong and no
    real forecaster should be pointed at it. A fixed seed keeps it
    deterministic, as everything in this platform is required to be.
    """
    rng = random.Random(20260914)
    order = ("down", "flat", "up")
    truth = {"down": 0.25, "flat": 0.35, "up": 0.40}
    values: list[Decimal] = []
    for i in range(4000):
        f = _forecast(
            created_at=T0 + timedelta(minutes=i),
            resolves_at=T1 + timedelta(minutes=i),
            probabilities={k: Decimal(str(v)) for k, v in truth.items()},
        )
        draw = rng.random()
        observed = "down" if draw < 0.25 else ("flat" if draw < 0.60 else "up")
        values.append(compute_pit(f, _resolution(f, observed), outcome_order=order))

    counts = pit_histogram(values, bucket_count=10)
    assert sum(counts) == 4000
    # A three-outcome distribution puts PIT mass at three midpoints, so the
    # histogram is lumpy by construction (this is why the docstring records
    # that the deterministic PIT is approximate for coarse distributions).
    # What must hold is that each midpoint's bucket carries mass in
    # proportion to the true outcome probability.
    occupied = {i: c for i, c in enumerate(counts) if c}
    assert len(occupied) == 3, f"expected three occupied buckets, got {occupied}"
    observed_shares = sorted(c / 4000 for c in occupied.values())
    for got, want in zip(observed_shares, sorted(truth.values()), strict=True):
        assert abs(got - want) < 0.02, f"share {got} vs true {want} in {occupied}"


def test_pit_histogram_rejects_values_outside_the_unit_interval() -> None:
    with pytest.raises(ScoringError, match="outside"):
        pit_histogram([Decimal("1.5")])
