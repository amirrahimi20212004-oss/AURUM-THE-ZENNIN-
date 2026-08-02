"""`Relationship` (`docs/79` §7, ADR-0063) -- the named type of
connection an `Edge` carries."""

import pickle

import pytest

from aurum_core.knowledge_graph_engine.relationships import (
    InvalidRelationshipError,
    Relationship,
    build_relationship,
)


def test_relationship_holds_its_name() -> None:
    assert build_relationship("knows").name == "knows"


@pytest.mark.parametrize("name", ["", " ", "\t", "\n"])
def test_relationship_rejects_blank_name(name: str) -> None:
    with pytest.raises(InvalidRelationshipError):
        Relationship(name=name)


def test_relationship_name_is_an_open_string() -> None:
    assert build_relationship("a_totally_novel_relationship_kind").name == (
        "a_totally_novel_relationship_kind"
    )


def test_relationship_equality_by_value() -> None:
    assert build_relationship("knows") == build_relationship("knows")


def test_relationship_inequality_by_name() -> None:
    assert build_relationship("knows") != build_relationship("likes")


def test_relationship_is_hashable() -> None:
    assert hash(build_relationship("knows")) == hash(build_relationship("knows"))


def test_relationship_usable_in_a_set() -> None:
    assert (
        len(
            {
                build_relationship("knows"),
                build_relationship("knows"),
                build_relationship("likes"),
            }
        )
        == 2
    )


def test_relationship_is_frozen() -> None:
    relationship = build_relationship("knows")
    with pytest.raises(AttributeError):
        relationship.name = "likes"  # type: ignore[misc]


def test_relationship_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Relationship("knows")  # type: ignore[misc]


def test_relationship_ordering_by_name() -> None:
    assert build_relationship("a") < build_relationship("b")


def test_relationship_pickle_round_trip() -> None:
    relationship = build_relationship("knows")
    assert pickle.loads(pickle.dumps(relationship)) == relationship


def test_build_relationship_is_equivalent_to_direct_construction() -> None:
    assert build_relationship("knows") == Relationship(name="knows")
