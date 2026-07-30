"""The Validation Engine (`docs/75` §4, ADR-0059) -- one deterministic
pass from a hypothesis to published evidence, and the batch helpers."""

from datetime import timedelta
from decimal import Decimal

import pytest

from aurum_core.validation_intelligence.engine import (
    ValidationInputs,
    average_score,
    summarise,
    validate_hypotheses,
    validate_hypothesis,
)
from support.validation_intelligence_fixtures import (
    NOW,
    D,
    make_hypothesis,
    make_series,
)

_ALTERNATING: list[str | None] = [str(v) for v in ([1, -1] * 20)]

_STAGES = [
    "evidence",
    "statistical",
    "walk_forward",
    "robustness",
    "sensitivity",
    "decision",
    "explanation",
    "report",
    "publication",
]


def _inputs(**overrides: object) -> ValidationInputs:
    hyp = overrides.pop("hypothesis", None) or make_hypothesis()
    observations = overrides.pop("in_sample_observations", None)
    defaults: dict[str, object] = {
        "hypothesis": hyp,
        "in_sample_observations": (
            observations if observations is not None else make_series(_ALTERNATING)
        ),
        "walk_forward_start": NOW,
        "walk_forward_end": NOW + timedelta(days=365),
        "seed": 7,
    }
    defaults.update(overrides)
    return ValidationInputs(**defaults)  # type: ignore[arg-type]


# --- every stage retained ------------------------------------------------------


@pytest.mark.parametrize("stage", _STAGES)
def test_result_retains_stage(stage: str) -> None:
    """Intermediate results are kept so the chain from raw evidence to
    published outcome is inspectable end to end."""
    result = validate_hypothesis(_inputs())
    assert getattr(result, stage) is not None


def test_result_is_frozen() -> None:
    result = validate_hypothesis(_inputs())
    with pytest.raises(AttributeError):
        result.validation_id = "other"  # type: ignore[misc]


# --- wiring: each stage matches its own direct call ---------------------------------


def test_evidence_matches_the_direct_builder() -> None:
    from aurum_core.validation_intelligence.evidence import build_validation_evidence

    inputs = _inputs()
    result = validate_hypothesis(inputs)
    expected = build_validation_evidence(
        inputs.hypothesis,
        in_sample_observations=inputs.in_sample_observations,
        out_of_sample_observations=inputs.out_of_sample_observations,
        parameter_values=inputs.parameter_values,
        trial_count=inputs.trial_count,
        edge_age_days=inputs.edge_age_days,
        baseline_health_score=inputs.baseline_health_score,
        current_health_score=inputs.current_health_score,
        walk_forward_start=inputs.walk_forward_start,
        walk_forward_end=inputs.walk_forward_end,
        walk_forward_train_span_days=inputs.walk_forward_train_span.days,
        walk_forward_test_span_days=inputs.walk_forward_test_span.days,
    )
    assert result.evidence == expected


def test_publication_hypothesis_id_matches_the_input_hypothesis() -> None:
    inputs = _inputs()
    result = validate_hypothesis(inputs)
    assert result.publication.hypothesis_id == inputs.hypothesis.hypothesis_id


def test_publication_validation_id_matches_the_result() -> None:
    result = validate_hypothesis(_inputs())
    assert result.publication.validation_id == result.validation_id


def test_report_validation_id_matches_the_result() -> None:
    result = validate_hypothesis(_inputs())
    assert result.report.validation_id == result.validation_id


def test_explanation_outcome_matches_the_decision() -> None:
    result = validate_hypothesis(_inputs())
    assert result.explanation.outcome == result.decision.outcome


# --- walk-forward window resolution ---------------------------------------------


def test_explicit_walk_forward_bounds_are_used() -> None:
    inputs = _inputs(walk_forward_start=NOW, walk_forward_end=NOW + timedelta(days=10))
    result = validate_hypothesis(inputs)
    assert result.evidence.evidence.walk_forward_start == NOW
    assert result.evidence.evidence.walk_forward_end == NOW + timedelta(days=10)


def test_walk_forward_bounds_derive_from_observations_when_absent() -> None:
    observations = make_series(_ALTERNATING)
    inputs = _inputs(
        in_sample_observations=observations,
        walk_forward_start=None,
        walk_forward_end=None,
    )
    result = validate_hypothesis(inputs)
    instants = tuple(o.observed_at for o in observations)
    assert result.evidence.evidence.walk_forward_start == min(instants)
    assert result.evidence.evidence.walk_forward_end == max(instants)


def test_missing_bounds_and_no_observations_raises() -> None:
    """Never guessed -- a clear error instead of a meaningless
    default."""
    inputs = _inputs(
        in_sample_observations=(),
        out_of_sample_observations=(),
        walk_forward_start=None,
        walk_forward_end=None,
    )
    with pytest.raises(ValueError, match="never guessed"):
        validate_hypothesis(inputs)


def test_walk_forward_bounds_reach_both_evidence_and_the_walk_forward_stage() -> None:
    """The bug this milestone found and fixed: the same window bounds
    must appear in both the evidence and the walk-forward run, never
    two independently-resolved pairs."""
    inputs = _inputs(walk_forward_start=NOW, walk_forward_end=NOW + timedelta(days=200))
    result = validate_hypothesis(inputs)
    assert result.evidence.evidence.walk_forward_start == NOW
    assert (
        result.walk_forward.walk_forward.windows == ()
        or result.walk_forward.walk_forward.windows[0].train_start >= NOW
    )


def test_no_false_data_leakage_when_walk_forward_bounds_are_supplied() -> None:
    """Regression test for the real bug found during verification: a
    supplied walk-forward window must clear the `data_leakage` bias
    finding, not just be silently ignored."""
    result = validate_hypothesis(_inputs())
    leakage = next(
        f for f in result.statistical.bias_findings if f.bias_type == "data_leakage"
    )
    assert not leakage.detected


# --- outcome behaviour -----------------------------------------------------------


def test_healthy_hypothesis_is_not_automatically_rejected() -> None:
    result = validate_hypothesis(
        _inputs(
            in_sample_observations=make_series([str(v) for v in [2, 1, 3, 2, 1] * 10])
        )
    )
    assert result.decision.outcome in {"validated", "conditionally_validated"}


def test_empty_evidence_is_rejected() -> None:
    result = validate_hypothesis(
        _inputs(in_sample_observations=(), walk_forward_start=NOW, walk_forward_end=NOW)
    )
    assert result.decision.outcome == "rejected"


# --- determinism -------------------------------------------------------------------


def test_validate_hypothesis_is_deterministic() -> None:
    inputs = _inputs()
    assert validate_hypothesis(inputs) == validate_hypothesis(inputs)


def test_validate_hypothesis_never_mutates_its_inputs() -> None:
    inputs = _inputs()
    before = (inputs.hypothesis, inputs.in_sample_observations)
    validate_hypothesis(inputs)
    assert (inputs.hypothesis, inputs.in_sample_observations) == before


def test_identifiers_are_reproducible() -> None:
    inputs = _inputs()
    first, second = validate_hypothesis(inputs), validate_hypothesis(inputs)
    assert first.validation_id == second.validation_id
    assert first.report.report_id == second.report.report_id
    assert first.publication.publication_id == second.publication.publication_id


def test_different_seeds_change_seeded_results_but_not_the_decision_shape() -> None:
    first = validate_hypothesis(_inputs(seed=1))
    second = validate_hypothesis(_inputs(seed=2))
    assert first.robustness.monte_carlo != second.robustness.monte_carlo
    assert first.decision.outcome in {
        "validated",
        "conditionally_validated",
        "rejected",
    }
    assert second.decision.outcome in {
        "validated",
        "conditionally_validated",
        "rejected",
    }


@pytest.mark.parametrize("seed", [0, 1, 42, 1000])
def test_various_seeds_all_produce_valid_results(seed: int) -> None:
    result = validate_hypothesis(_inputs(seed=seed))
    assert result.validation_id


# --- batch -------------------------------------------------------------------------


def test_validate_hypotheses_sorts_by_validation_id() -> None:
    inputs = tuple(
        _inputs(hypothesis=make_hypothesis(hypothesis_id=f"hyp-{i}"))
        for i in ("c", "a", "b")
    )
    results = validate_hypotheses(inputs)
    ids = [r.validation_id for r in results]
    assert ids == sorted(ids)


def test_validate_hypotheses_is_input_order_independent() -> None:
    inputs = tuple(
        _inputs(hypothesis=make_hypothesis(hypothesis_id=f"hyp-{i}"))
        for i in ("a", "b")
    )
    assert validate_hypotheses(inputs) == validate_hypotheses(tuple(reversed(inputs)))


def test_validate_hypotheses_handles_an_empty_batch() -> None:
    assert validate_hypotheses(()) == ()


def test_summarise_covers_every_outcome() -> None:
    results = validate_hypotheses((_inputs(),))
    summary = summarise(results)
    assert set(summary) == {"total", "validated", "conditionally_validated", "rejected"}


def test_summarise_total_matches_the_batch_size() -> None:
    inputs = tuple(
        _inputs(hypothesis=make_hypothesis(hypothesis_id=f"hyp-{i}")) for i in range(3)
    )
    results = validate_hypotheses(inputs)
    assert summarise(results)["total"] == 3


def test_summarise_counts_are_consistent() -> None:
    inputs = tuple(
        _inputs(hypothesis=make_hypothesis(hypothesis_id=f"hyp-{i}")) for i in range(3)
    )
    results = validate_hypotheses(inputs)
    summary = summarise(results)
    assert (
        summary["validated"] + summary["conditionally_validated"] + summary["rejected"]
        == summary["total"]
    )


def test_average_score_is_none_for_an_empty_batch() -> None:
    assert average_score(()) is None


def test_average_score_of_one_result_is_its_own() -> None:
    results = validate_hypotheses((_inputs(),))
    assert average_score(results) == results[0].decision.overall_score


def test_average_score_is_decimal() -> None:
    results = validate_hypotheses((_inputs(),))
    assert isinstance(average_score(results), Decimal)


def test_average_score_is_bounded() -> None:
    results = validate_hypotheses((_inputs(),))
    score = average_score(results)
    assert score is not None
    assert D("0") <= score <= D("1")
