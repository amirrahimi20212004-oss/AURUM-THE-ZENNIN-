"""`TransitionTable`/`TransitionRule` (`docs/81` §7, "Transition
Engine", ADR-0065)."""

import pytest

from aurum_core.decision_graph.transitions import (
    AmbiguousTransitionError,
    TransitionRule,
    TransitionTable,
    UnknownTransitionError,
    build_transition_table,
    transition_rule_sort_key,
)


def test_build_transition_table_empty() -> None:
    table = build_transition_table(())
    assert table.rules == ()


def test_next_state_resolves_a_success_rule() -> None:
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state="b"),)
    )
    assert table.next_state(state="a", kind="success") == "b"


def test_next_state_resolves_a_failure_rule() -> None:
    table = build_transition_table(
        (TransitionRule(state="a", kind="failure", next_state="recover"),)
    )
    assert table.next_state(state="a", kind="failure") == "recover"


def test_next_state_raises_for_unknown_state() -> None:
    table = build_transition_table(())
    with pytest.raises(UnknownTransitionError):
        table.next_state(state="a", kind="success")


def test_next_state_raises_for_known_state_wrong_kind() -> None:
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state="b"),)
    )
    with pytest.raises(UnknownTransitionError):
        table.next_state(state="a", kind="failure")


def test_has_rule_true_when_present() -> None:
    table = build_transition_table(
        (TransitionRule(state="a", kind="success", next_state="b"),)
    )
    assert table.has_rule(state="a", kind="success")


def test_has_rule_false_when_absent() -> None:
    table = build_transition_table(())
    assert not table.has_rule(state="a", kind="success")


def test_a_state_can_have_both_a_success_and_a_failure_rule() -> None:
    table = build_transition_table(
        (
            TransitionRule(state="a", kind="success", next_state="b"),
            TransitionRule(state="a", kind="failure", next_state="recover"),
        )
    )
    assert table.next_state(state="a", kind="success") == "b"
    assert table.next_state(state="a", kind="failure") == "recover"


def test_build_transition_table_rejects_ambiguous_rules() -> None:
    with pytest.raises(AmbiguousTransitionError):
        build_transition_table(
            (
                TransitionRule(state="a", kind="success", next_state="b"),
                TransitionRule(state="a", kind="success", next_state="c"),
            )
        )


def test_build_transition_table_allows_an_identical_duplicate_rule() -> None:
    """Declaring the exact same rule twice is not ambiguous -- both
    agree on the target."""
    table = build_transition_table(
        (
            TransitionRule(state="a", kind="success", next_state="b"),
            TransitionRule(state="a", kind="success", next_state="b"),
        )
    )
    assert table.next_state(state="a", kind="success") == "b"


def test_build_transition_table_sorts_rules() -> None:
    table = build_transition_table(
        (
            TransitionRule(state="b", kind="success", next_state="x"),
            TransitionRule(state="a", kind="success", next_state="y"),
        )
    )
    assert [r.state for r in table.rules] == ["a", "b"]


# --- the milestone's own worked example --------------------------------------------------


def test_the_milestones_own_worked_example() -> None:
    """ "Validation passed -> Feature Engineering"; "Validation failed
    -> Recover"; "Recover exceeded -> Escalate"; "Human approved ->
    Resume" -- the first two are literal `TransitionRule`s; the latter
    two describe `recovery.py`'s own separate mechanism and a
    human-in-the-loop concept this milestone's own foundation layer
    does not otherwise implement."""
    table = build_transition_table(
        (
            TransitionRule(
                state="data_validation",
                kind="success",
                next_state="feature_engineering",
            ),
            TransitionRule(
                state="data_validation", kind="failure", next_state="recover"
            ),
        )
    )
    assert (
        table.next_state(state="data_validation", kind="success")
        == "feature_engineering"
    )
    assert table.next_state(state="data_validation", kind="failure") == "recover"


# --- transition_rule_sort_key --------------------------------------------------------------


def test_transition_rule_sort_key_is_state_then_kind() -> None:
    rule = TransitionRule(state="a", kind="failure", next_state="b")
    assert transition_rule_sort_key(rule) == ("a", "failure")


# --- immutability, equality ------------------------------------------------------------------


def test_transition_rule_is_frozen() -> None:
    rule = TransitionRule(state="a", kind="success", next_state="b")
    with pytest.raises(AttributeError):
        rule.state = "z"  # type: ignore[misc]


def test_transition_table_is_frozen() -> None:
    table = build_transition_table(())
    with pytest.raises(AttributeError):
        table.rules = ()  # type: ignore[misc]


def test_transition_table_is_a_transition_table_instance() -> None:
    assert isinstance(build_transition_table(()), TransitionTable)
