"""Audit metadata (`docs/72` §5, ADR-0056) -- deterministic briefing
ids, derived snapshot references, and the complete source-artefact
record every briefing carries."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from aurum_core.operator.daily_briefing.audit import (
    BRIEFING_PARAMETERS_VERSION,
    KNOWN_SOURCE_ARTEFACT_KINDS,
    BriefingAudit,
    SourceArtefact,
    build_briefing_audit,
    derive_briefing_id,
    derive_operator_snapshot_id,
)
from support.daily_briefing_fixtures import (
    NOW,
    make_briefing,
    make_briefing_inputs,
    make_comparison,
    make_daily_plan,
    make_daily_planning_facts,
    make_explanation,
)

_ARGS: dict[str, Any] = {
    "daily_plan_version_id": "dpv-1",
    "operator_snapshot_id": "operator-snapshot:2026-01-01T00:00:00+00:00",
    "generated_at": NOW,
    "renderer_version": "v1",
    "parameters_version": "v1",
}


# --- derive_briefing_id ------------------------------------------------------------


def test_derive_briefing_id_is_deterministic() -> None:
    assert derive_briefing_id(**_ARGS) == derive_briefing_id(**_ARGS)


def test_derive_briefing_id_has_expected_prefix() -> None:
    assert derive_briefing_id(**_ARGS).startswith("brf-")


def test_derive_briefing_id_has_stable_length() -> None:
    assert len(derive_briefing_id(**_ARGS)) == len("brf-") + 32


def test_derive_briefing_id_is_lowercase_hex_after_prefix() -> None:
    digest = derive_briefing_id(**_ARGS).removeprefix("brf-")
    assert all(character in "0123456789abcdef" for character in digest)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("daily_plan_version_id", "dpv-2"),
        ("operator_snapshot_id", "operator-snapshot:2027-01-01T00:00:00+00:00"),
        ("generated_at", NOW + timedelta(seconds=1)),
        ("renderer_version", "v2"),
        ("parameters_version", "v2"),
    ],
)
def test_derive_briefing_id_changes_with_every_component(
    field: str, value: object
) -> None:
    """Every component of the canonical tuple genuinely participates --
    a component that did not would let two different briefings share an
    id."""
    changed = {**_ARGS, field: value}
    assert derive_briefing_id(**changed) != derive_briefing_id(**_ARGS)


def test_derive_briefing_id_distinguishes_component_boundaries() -> None:
    """The `|` separator prevents two different tuples concatenating to
    the same canonical string."""
    left = derive_briefing_id(
        **{**_ARGS, "daily_plan_version_id": "a", "operator_snapshot_id": "bc"}
    )
    right = derive_briefing_id(
        **{**_ARGS, "daily_plan_version_id": "ab", "operator_snapshot_id": "c"}
    )
    assert left != right


# --- derive_operator_snapshot_id ---------------------------------------------------


def test_derive_operator_snapshot_id_is_deterministic() -> None:
    assert derive_operator_snapshot_id(NOW) == derive_operator_snapshot_id(NOW)


def test_derive_operator_snapshot_id_embeds_the_instant() -> None:
    assert NOW.isoformat() in derive_operator_snapshot_id(NOW)


def test_derive_operator_snapshot_id_is_prefixed() -> None:
    assert derive_operator_snapshot_id(NOW).startswith("operator-snapshot:")


def test_derive_operator_snapshot_id_differs_per_instant() -> None:
    assert derive_operator_snapshot_id(NOW) != derive_operator_snapshot_id(
        NOW + timedelta(microseconds=1)
    )


# --- build_briefing_audit ----------------------------------------------------------


def _audit(**overrides: object) -> BriefingAudit:
    kwargs: dict[str, object] = {
        "daily_plan_version_id": "dpv-1",
        "operator_snapshot_id": "operator-snapshot:x",
        "generated_at": NOW,
        "renderer_version": "v1",
        "source_artefacts": (),
    }
    kwargs.update(overrides)
    return build_briefing_audit(**kwargs)  # type: ignore[arg-type]


def test_build_briefing_audit_derives_the_id_when_not_supplied() -> None:
    audit = _audit()
    assert audit.briefing_id == derive_briefing_id(
        daily_plan_version_id="dpv-1",
        operator_snapshot_id="operator-snapshot:x",
        generated_at=NOW,
        renderer_version="v1",
        parameters_version=BRIEFING_PARAMETERS_VERSION,
    )


def test_build_briefing_audit_honours_an_explicit_id() -> None:
    assert _audit(briefing_id="brf-explicit").briefing_id == "brf-explicit"


def test_build_briefing_audit_defaults_the_parameters_version() -> None:
    assert _audit().parameters_version == BRIEFING_PARAMETERS_VERSION


def test_build_briefing_audit_honours_an_explicit_parameters_version() -> None:
    assert _audit(parameters_version="v9").parameters_version == "v9"


@pytest.mark.parametrize(
    "field",
    [
        "daily_plan_version_id",
        "operator_snapshot_id",
        "generated_at",
        "renderer_version",
        "parameters_version",
        "source_artefacts",
        "briefing_id",
    ],
)
def test_briefing_audit_carries_every_named_field(field: str) -> None:
    """Milestone 54's own instruction names briefing id, planning id,
    snapshot id, generation timestamp, renderer version, and source
    artefacts."""
    assert hasattr(_audit(), field)


def test_build_briefing_audit_copies_source_artefacts_verbatim() -> None:
    artefacts = (
        SourceArtefact(kind="daily_plan_version", identifier="dpv-1", description="d"),
    )
    assert _audit(source_artefacts=artefacts).source_artefacts == artefacts


def test_briefing_audit_is_frozen() -> None:
    with pytest.raises(AttributeError):
        _audit().briefing_id = "other"  # type: ignore[misc]


def test_source_artefact_is_frozen() -> None:
    artefact = SourceArtefact(
        kind="daily_plan_version", identifier="x", description="y"
    )
    with pytest.raises(AttributeError):
        artefact.kind = "other"  # type: ignore[misc]


def test_build_briefing_audit_id_is_stable_across_two_identical_calls() -> None:
    assert _audit().briefing_id == _audit().briefing_id


def test_build_briefing_audit_id_changes_with_generated_at() -> None:
    assert (
        _audit().briefing_id != _audit(generated_at=NOW + timedelta(days=1)).briefing_id
    )


def test_build_briefing_audit_id_ignores_source_artefacts() -> None:
    """The id addresses the *inputs*, not the artefact listing derived
    from them -- so a change in listing detail alone does not mint a new
    identity."""
    artefacts = (
        SourceArtefact(kind="watchlist_entry", identifier="w", description="d"),
    )
    assert _audit().briefing_id == _audit(source_artefacts=artefacts).briefing_id


# --- KNOWN_SOURCE_ARTEFACT_KINDS ---------------------------------------------------


@pytest.mark.parametrize(
    "kind",
    [
        "daily_plan_version",
        "operator_snapshot",
        "daily_plan_comparison",
        "daily_plan_explanation",
        "watchlist_entry",
        "daily_planning_evidence",
    ],
)
def test_known_source_artefact_kinds_contains(kind: str) -> None:
    assert kind in KNOWN_SOURCE_ARTEFACT_KINDS


def test_known_source_artefact_kinds_is_exactly_six() -> None:
    assert len(KNOWN_SOURCE_ARTEFACT_KINDS) == 6


def test_known_source_artefact_kinds_is_frozen() -> None:
    assert isinstance(KNOWN_SOURCE_ARTEFACT_KINDS, frozenset)


# --- the audit a real briefing carries ---------------------------------------------


def test_briefing_audit_records_the_plan_version_id() -> None:
    plan = make_daily_plan(daily_plan_version_id="dpv-audit")
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.audit.daily_plan_version_id == "dpv-audit"


def test_briefing_audit_snapshot_id_falls_back_to_generated_at() -> None:
    briefing = make_briefing(inputs=make_briefing_inputs(operator_snapshot=None))
    assert briefing.audit.operator_snapshot_id == derive_operator_snapshot_id(NOW)


def test_briefing_audit_snapshot_id_uses_the_snapshot_when_supplied() -> None:
    facts = make_daily_planning_facts(as_of=NOW - timedelta(hours=3))
    briefing = make_briefing(
        inputs=make_briefing_inputs(
            plan=make_daily_plan(facts=facts),
            operator_snapshot=facts.operator_snapshot,
        )
    )
    assert briefing.audit.operator_snapshot_id == derive_operator_snapshot_id(
        NOW - timedelta(hours=3)
    )


def test_briefing_audit_records_the_renderer_version() -> None:
    assert make_briefing(renderer_version="v42").audit.renderer_version == "v42"


def test_briefing_audit_records_generated_at() -> None:
    at = NOW + timedelta(minutes=5)
    assert make_briefing(generated_at=at).audit.generated_at == at


def test_briefing_audit_honours_an_explicit_briefing_id() -> None:
    assert make_briefing(briefing_id="brf-pinned").audit.briefing_id == "brf-pinned"


def test_briefing_audit_id_is_reproducible_for_identical_inputs() -> None:
    """Two independent builds of the same briefing agree on the id --
    the reproducibility property `new_id()` could not provide."""
    inputs = make_briefing_inputs()
    first = make_briefing(inputs=inputs)
    second = make_briefing(inputs=inputs)
    assert first.audit.briefing_id == second.audit.briefing_id


def test_briefing_audit_id_differs_for_a_different_plan() -> None:
    left = make_briefing(
        inputs=make_briefing_inputs(plan=make_daily_plan(daily_plan_version_id="dpv-a"))
    )
    right = make_briefing(
        inputs=make_briefing_inputs(plan=make_daily_plan(daily_plan_version_id="dpv-b"))
    )
    assert left.audit.briefing_id != right.audit.briefing_id


# --- source artefacts of a real briefing -------------------------------------------


def _kinds(**kwargs: object) -> tuple[str, ...]:
    briefing = make_briefing(**kwargs)  # type: ignore[arg-type]
    return tuple(a.kind for a in briefing.audit.source_artefacts)


def test_source_artefacts_start_with_the_plan_version() -> None:
    assert _kinds()[0] == "daily_plan_version"


def test_source_artefacts_place_the_snapshot_second() -> None:
    assert _kinds()[1] == "operator_snapshot"


def test_source_artefacts_place_the_comparison_third() -> None:
    assert _kinds()[2] == "daily_plan_comparison"


def test_source_artefacts_place_the_explanation_fourth() -> None:
    assert _kinds()[3] == "daily_plan_explanation"


def test_source_artefacts_include_every_watchlist_entry() -> None:
    briefing = make_briefing()
    entries = [
        a for a in briefing.audit.source_artefacts if a.kind == "watchlist_entry"
    ]
    assert len(entries) == briefing.watchlist.total_count


def test_source_artefacts_include_every_evidence_reference() -> None:
    explanation = make_explanation(evidence_ids=("e1", "e2", "e3", "e4"))
    briefing = make_briefing(inputs=make_briefing_inputs(explanation=explanation))
    evidence = [
        a
        for a in briefing.audit.source_artefacts
        if a.kind == "daily_planning_evidence"
    ]
    assert tuple(a.identifier for a in evidence) == ("e1", "e2", "e3", "e4")


def test_source_artefact_kinds_are_all_known() -> None:
    briefing = make_briefing()
    assert all(
        a.kind in KNOWN_SOURCE_ARTEFACT_KINDS for a in briefing.audit.source_artefacts
    )


def test_source_artefact_comparison_records_the_previous_plan_id() -> None:
    comparison = make_comparison(previous_daily_plan_version_id="dpv-yesterday")
    briefing = make_briefing(inputs=make_briefing_inputs(comparison=comparison))
    artefact = next(
        a for a in briefing.audit.source_artefacts if a.kind == "daily_plan_comparison"
    )
    assert artefact.identifier == "dpv-yesterday"


def test_source_artefact_comparison_records_none_when_no_prior_plan() -> None:
    comparison = make_comparison(previous_daily_plan_version_id=None)
    briefing = make_briefing(inputs=make_briefing_inputs(comparison=comparison))
    artefact = next(
        a for a in briefing.audit.source_artefacts if a.kind == "daily_plan_comparison"
    )
    assert artefact.identifier == "none"


def test_source_artefact_descriptions_are_never_empty() -> None:
    briefing = make_briefing()
    assert all(a.description for a in briefing.audit.source_artefacts)


def test_source_artefact_identifiers_are_never_empty() -> None:
    briefing = make_briefing()
    assert all(a.identifier for a in briefing.audit.source_artefacts)


def test_source_artefacts_are_a_tuple() -> None:
    assert isinstance(make_briefing().audit.source_artefacts, tuple)


def test_source_artefact_ordering_is_stable_across_builds() -> None:
    inputs = make_briefing_inputs()
    first = make_briefing(inputs=inputs).audit.source_artefacts
    second = make_briefing(inputs=inputs).audit.source_artefacts
    assert first == second


def test_source_artefacts_describe_the_plan_version_number() -> None:
    plan = make_daily_plan(version=13)
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert "13" in briefing.audit.source_artefacts[0].description


def test_source_artefacts_describe_the_snapshot_as_derived() -> None:
    assert "derived reference" in make_briefing().audit.source_artefacts[1].description


def test_watchlist_source_artefacts_use_the_persisted_entry_id() -> None:
    """One plan, built once -- `make_full_facts` mints a fresh
    uuid-suffixed opportunity id per call, so two independent plans
    never share entry ids."""
    plan = make_daily_plan()
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    persisted = {e.watchlist_entry_id for e in plan.watchlist.entries}
    rendered = {
        a.identifier
        for a in briefing.audit.source_artefacts
        if a.kind == "watchlist_entry"
    }
    assert rendered == persisted


def test_audit_survives_dataclass_replace() -> None:
    audit = _audit()
    assert replace(audit, renderer_version="v2").renderer_version == "v2"


def test_generated_at_is_timezone_aware() -> None:
    assert make_briefing().audit.generated_at.tzinfo is not None


def test_generated_at_round_trips_utc() -> None:
    at = datetime(2030, 3, 4, 5, 6, 7, tzinfo=UTC)
    assert make_briefing(generated_at=at).audit.generated_at == at
