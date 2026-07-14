"""Promotion (task brief "Promotion"): "The framework NEVER promotes
automatically... Human approval remains mandatory." Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.challenger import (
    PromotionError,
    create_challenger,
    evaluate_promotion_decision,
    get_current_champion,
    get_latest_promotion_decision,
    get_status,
    list_status_history,
    promote_challenger,
    record_initial_draft,
    record_promotion_decision,
    record_status_change,
    seed_initial_champion,
)
from aurum_core.challenger.eligibility import EligibilityAssessment
from aurum_core.registry import get_latest_strategy_state
from aurum_core.research.hypotheses import record_hypothesis_status, register_hypothesis
from aurum_core.research.promotion import PromotionAssessment
from support.fixture_strategies import ensure_fixture_strategy_registered

_CANDIDATE = PromotionAssessment(
    recommendation="candidate_for_validation", reasons=("ok",)
)
_NOT_CANDIDATE = PromotionAssessment(
    recommendation="needs_more_evidence", reasons=("not enough",)
)

_ELIGIBLE_SHADOW = EligibilityAssessment(
    tier="shadow", status="eligible", reason_codes=("ALL_CHECKS_PASSED",)
)
_INELIGIBLE_SHADOW = EligibilityAssessment(
    tier="shadow", status="ineligible", reason_codes=("HOLDOUT_CONTAMINATED",)
)
_ELIGIBLE_PAPER = EligibilityAssessment(
    tier="paper", status="eligible", reason_codes=("ALL_CHECKS_PASSED",)
)
_INELIGIBLE_PAPER = EligibilityAssessment(
    tier="paper", status="ineligible", reason_codes=("SHADOW_ELIGIBILITY_NOT_MET",)
)


def test_evaluate_promotion_decision_recommends_when_every_gate_clears() -> None:
    decision, reasons = evaluate_promotion_decision(
        research_promotion=_CANDIDATE,
        shadow_eligibility=_ELIGIBLE_SHADOW,
        paper_eligibility=_ELIGIBLE_PAPER,
    )
    assert decision == "PROMOTION_RECOMMENDED"
    assert reasons


@pytest.mark.parametrize(
    "research_promotion,shadow,paper",
    [
        (_NOT_CANDIDATE, _ELIGIBLE_SHADOW, _ELIGIBLE_PAPER),
        (_CANDIDATE, _INELIGIBLE_SHADOW, _ELIGIBLE_PAPER),
        (_CANDIDATE, _ELIGIBLE_SHADOW, _INELIGIBLE_PAPER),
    ],
)
def test_evaluate_promotion_decision_do_not_promote_when_any_gate_fails(
    research_promotion: PromotionAssessment,
    shadow: EligibilityAssessment,
    paper: EligibilityAssessment,
) -> None:
    decision, reasons = evaluate_promotion_decision(
        research_promotion=research_promotion,
        shadow_eligibility=shadow,
        paper_eligibility=paper,
    )
    assert decision == "DO_NOT_PROMOTE"
    assert reasons


def _seed_promotable_challenger(*, suffix: str) -> tuple[str, str]:
    """Returns `(challenger_id, strategy_id)` for a challenger already
    advanced to `promotion_candidate` with a recorded
    `PROMOTION_RECOMMENDED` decision — the exact precondition
    `promote_challenger` requires."""
    strategy_id = f"promotion-test-strategy-{suffix}"
    ensure_fixture_strategy_registered(strategy_id)
    champion = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-X": DecimalValue.from_str("1.0")},
        created_by="test-suite",
    )
    hypothesis_id = f"promotion-test-hyp-{suffix}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=hypothesis_id,
        statement="Test statement.",
        mechanism_reasoning="Test mechanism.",
        source="human",
        registered_by="test-suite",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )
    challenger = create_challenger(
        champion_id=champion.champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-X",
        varied_parameter_display_alias="x",
        new_value=DecimalValue.from_str("1.5"),
        rationale="test",
        author="test-suite",
    )
    now = datetime.now(UTC)
    record_initial_draft(challenger_id=challenger.challenger_id, at=now)
    for status in (
        "queued",
        "running",
        "completed",
        "validated",
        "promotion_candidate",
    ):
        record_status_change(
            challenger_id=challenger.challenger_id,
            status=status,
            reason="progressing",
            at=now,
        )
    record_promotion_decision(
        challenger_id=challenger.challenger_id,
        decision="PROMOTION_RECOMMENDED",
        reasons=("every gate cleared",),
        at=now,
    )
    return challenger.challenger_id, strategy_id


def test_promote_challenger_refuses_without_a_recommended_decision() -> None:
    strategy_id = f"promotion-test-strategy-{uuid4().hex[:10]}"
    ensure_fixture_strategy_registered(strategy_id)
    champion = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-X": DecimalValue.from_str("1.0")},
        created_by="test-suite",
    )
    hypothesis_id = f"promotion-test-hyp-{uuid4().hex[:10]}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=hypothesis_id,
        statement="Test statement.",
        mechanism_reasoning="Test mechanism.",
        source="human",
        registered_by="test-suite",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )
    challenger = create_challenger(
        champion_id=champion.champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-X",
        varied_parameter_display_alias="x",
        new_value=DecimalValue.from_str("1.5"),
        rationale="test",
        author="test-suite",
    )
    with pytest.raises(PromotionError, match="no recorded PROMOTION_RECOMMENDED"):
        promote_challenger(
            challenger_id=challenger.challenger_id,
            approved_by="a-human",
            approval_note="looks good",
        )


def test_promote_challenger_refuses_empty_approved_by() -> None:
    challenger_id, _strategy_id = _seed_promotable_challenger(suffix=uuid4().hex[:10])
    with pytest.raises(PromotionError, match="non-empty human identity"):
        promote_challenger(
            challenger_id=challenger_id, approved_by="   ", approval_note="ok"
        )


def test_promote_challenger_refuses_empty_approval_note() -> None:
    challenger_id, _strategy_id = _seed_promotable_challenger(suffix=uuid4().hex[:10])
    with pytest.raises(PromotionError, match="approval_note must be"):
        promote_challenger(
            challenger_id=challenger_id, approved_by="a-human", approval_note=""
        )


def test_promote_challenger_refuses_wrong_lifecycle_status() -> None:
    challenger_id, _strategy_id = _seed_promotable_challenger(suffix=uuid4().hex[:10])
    record_status_change(
        challenger_id=challenger_id,
        status="promoted",
        reason="already promoted once",
        at=datetime.now(UTC),
    )
    with pytest.raises(PromotionError, match="is not at 'promotion_candidate'"):
        promote_challenger(
            challenger_id=challenger_id, approved_by="a-human", approval_note="ok"
        )


def test_promote_challenger_succeeds_and_creates_a_new_champion() -> None:
    challenger_id, strategy_id = _seed_promotable_challenger(suffix=uuid4().hex[:10])
    new_champion = promote_challenger(
        challenger_id=challenger_id,
        approved_by="research-lead-a",
        approval_note="Clears every gate; promoting.",
    )
    assert new_champion.champion_number == 2
    assert new_champion.source == "promoted_from_challenger"
    assert new_champion.source_challenger_id == challenger_id
    assert get_current_champion(strategy_id).champion_id == new_champion.champion_id
    assert get_status(challenger_id) == "promoted"


def test_promote_challenger_updates_registry_validation_status_to_champion() -> None:
    challenger_id, strategy_id = _seed_promotable_challenger(suffix=uuid4().hex[:10])
    promote_challenger(
        challenger_id=challenger_id,
        approved_by="research-lead-a",
        approval_note="Clears every gate; promoting.",
    )
    state = get_latest_strategy_state(strategy_id=strategy_id, version="v1")
    assert state is not None
    assert state["validation_status"] == "champion"


def test_promote_challenger_records_a_champion_promoted_event() -> None:
    challenger_id, _strategy_id = _seed_promotable_challenger(suffix=uuid4().hex[:10])
    new_champion = promote_challenger(
        challenger_id=challenger_id,
        approved_by="research-lead-a",
        approval_note="Clears every gate; promoting.",
    )
    history = list_status_history(challenger_id)
    assert history[-1]["status"] == "promoted"

    decision = get_latest_promotion_decision(challenger_id)
    assert decision is not None
    assert decision.decision == "PROMOTION_RECOMMENDED"
    assert new_champion.champion_number == 2
