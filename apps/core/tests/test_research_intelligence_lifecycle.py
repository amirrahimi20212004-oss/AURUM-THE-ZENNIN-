"""The research intelligence pipeline stage order (`docs/76` §13,
ADR-0060) -- schema-less: a fixed order, not a persisted event log."""

import pytest

from aurum_core.research_intelligence.lifecycle import (
    ALL_RESEARCH_INTELLIGENCE_STAGES,
    RESEARCH_INTELLIGENCE_STAGE_ORDER,
    stage_index,
)

_EXPECTED_ORDER = (
    "received",
    "patterns_discovered",
    "relationships_discovered",
    "regimes_discovered",
    "anomalies_detected",
    "features_discovered",
    "concepts_extracted",
    "opportunities_generated",
    "ranked",
    "explained",
    "published",
)


def test_stage_order_matches_the_milestone_pipeline() -> None:
    assert RESEARCH_INTELLIGENCE_STAGE_ORDER == _EXPECTED_ORDER


def test_all_stages_matches_the_order_as_a_set() -> None:
    assert (
        frozenset(RESEARCH_INTELLIGENCE_STAGE_ORDER) == ALL_RESEARCH_INTELLIGENCE_STAGES
    )


def test_stage_order_has_no_duplicates() -> None:
    assert len(set(RESEARCH_INTELLIGENCE_STAGE_ORDER)) == len(
        RESEARCH_INTELLIGENCE_STAGE_ORDER
    )


def test_first_stage_is_received() -> None:
    assert RESEARCH_INTELLIGENCE_STAGE_ORDER[0] == "received"


def test_last_stage_is_published() -> None:
    assert RESEARCH_INTELLIGENCE_STAGE_ORDER[-1] == "published"


def test_stage_count_is_eleven() -> None:
    assert len(RESEARCH_INTELLIGENCE_STAGE_ORDER) == 11


@pytest.mark.parametrize(
    ("expected_index", "stage"), list(enumerate(RESEARCH_INTELLIGENCE_STAGE_ORDER))
)
def test_stage_index_matches_position(expected_index: int, stage: str) -> None:
    assert stage_index(stage) == expected_index  # type: ignore[arg-type]


def test_stage_index_rejects_an_unknown_stage() -> None:
    with pytest.raises(ValueError):
        stage_index("not_a_real_stage")  # type: ignore[arg-type]


def test_discovery_stages_precede_opportunities_generated() -> None:
    discovery_stages = (
        "patterns_discovered",
        "relationships_discovered",
        "regimes_discovered",
        "anomalies_detected",
        "features_discovered",
        "concepts_extracted",
    )
    generation_index = stage_index("opportunities_generated")
    for stage in discovery_stages:
        assert stage_index(stage) < generation_index  # type: ignore[arg-type]


def test_ranked_precedes_explained_precedes_published() -> None:
    assert stage_index("ranked") < stage_index("explained") < stage_index("published")
