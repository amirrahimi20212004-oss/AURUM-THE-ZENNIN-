"""`Property`/`Attribute` (`docs/79` §4, ADR-0063) -- named values
attached to a `Node`/`Edge` respectively."""

import pickle

import pytest

from aurum_core.knowledge_graph_engine.properties import (
    Attribute,
    InvalidPropertyError,
    Property,
    attributes_by_name,
    properties_by_name,
)

# --- Property ------------------------------------------------------------------------


def test_property_holds_name_and_value() -> None:
    prop = Property(name="color", value="red")
    assert prop.name == "color"
    assert prop.value == "red"


@pytest.mark.parametrize("name", ["", " ", "\t", "\n"])
def test_property_rejects_blank_name(name: str) -> None:
    with pytest.raises(InvalidPropertyError):
        Property(name=name, value="x")


def test_property_accepts_blank_value() -> None:
    """Only `name` is validated -- an empty `value` is a legitimate
    (if uninformative) property value."""
    assert Property(name="note", value="").value == ""


def test_property_equality_by_value() -> None:
    assert Property(name="color", value="red") == Property(name="color", value="red")


def test_property_inequality_by_value() -> None:
    assert Property(name="color", value="red") != Property(name="color", value="blue")


def test_property_inequality_by_name() -> None:
    assert Property(name="color", value="red") != Property(name="hue", value="red")


def test_property_is_hashable() -> None:
    assert hash(Property(name="color", value="red")) == hash(
        Property(name="color", value="red")
    )


def test_property_usable_in_a_set() -> None:
    assert (
        len(
            {
                Property(name="a", value="1"),
                Property(name="a", value="1"),
                Property(name="a", value="2"),
            }
        )
        == 2
    )


def test_property_is_frozen() -> None:
    prop = Property(name="color", value="red")
    with pytest.raises(AttributeError):
        prop.value = "blue"  # type: ignore[misc]


def test_property_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Property("color", "red")  # type: ignore[misc]


def test_property_ordering_by_name_then_value() -> None:
    assert Property(name="a", value="z") < Property(name="b", value="a")
    assert Property(name="a", value="a") < Property(name="a", value="b")


def test_property_pickle_round_trip() -> None:
    prop = Property(name="color", value="red")
    restored = pickle.loads(pickle.dumps(prop))
    assert restored == prop


# --- Attribute -------------------------------------------------------------------------


def test_attribute_holds_name_and_value() -> None:
    attribute = Attribute(name="weight", value="5")
    assert attribute.name == "weight"
    assert attribute.value == "5"


@pytest.mark.parametrize("name", ["", " ", "\t"])
def test_attribute_rejects_blank_name(name: str) -> None:
    with pytest.raises(InvalidPropertyError):
        Attribute(name=name, value="x")


def test_attribute_equality_by_value() -> None:
    assert Attribute(name="weight", value="5") == Attribute(name="weight", value="5")


def test_attribute_is_not_equal_to_property_with_same_fields() -> None:
    """Distinct types, deliberately -- see the module docstring."""
    assert Attribute(name="a", value="1") != Property(name="a", value="1")  # type: ignore[comparison-overlap]


def test_attribute_is_hashable() -> None:
    assert hash(Attribute(name="weight", value="5")) == hash(
        Attribute(name="weight", value="5")
    )


def test_attribute_is_frozen() -> None:
    attribute = Attribute(name="weight", value="5")
    with pytest.raises(AttributeError):
        attribute.value = "6"  # type: ignore[misc]


def test_attribute_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Attribute("weight", "5")  # type: ignore[misc]


def test_attribute_ordering_by_name_then_value() -> None:
    assert Attribute(name="a", value="z") < Attribute(name="b", value="a")


def test_attribute_pickle_round_trip() -> None:
    attribute = Attribute(name="weight", value="5")
    restored = pickle.loads(pickle.dumps(attribute))
    assert restored == attribute


# --- properties_by_name / attributes_by_name --------------------------------------------


def test_properties_by_name_empty() -> None:
    assert properties_by_name(()) == {}


def test_properties_by_name_maps_each_property() -> None:
    a = Property(name="a", value="1")
    b = Property(name="b", value="2")
    assert properties_by_name((a, b)) == {"a": a, "b": b}


def test_properties_by_name_last_duplicate_wins() -> None:
    first = Property(name="a", value="1")
    second = Property(name="a", value="2")
    assert properties_by_name((first, second)) == {"a": second}


def test_properties_by_name_detects_duplicates_via_length_mismatch() -> None:
    """The pattern `Node.__post_init__` uses to reject a duplicate
    property name: comparing `len(by_name)` to `len(properties)`."""
    props = (Property(name="a", value="1"), Property(name="a", value="2"))
    assert len(properties_by_name(props)) != len(props)


def test_attributes_by_name_empty() -> None:
    assert attributes_by_name(()) == {}


def test_attributes_by_name_maps_each_attribute() -> None:
    a = Attribute(name="a", value="1")
    b = Attribute(name="b", value="2")
    assert attributes_by_name((a, b)) == {"a": a, "b": b}


def test_attributes_by_name_last_duplicate_wins() -> None:
    first = Attribute(name="a", value="1")
    second = Attribute(name="a", value="2")
    assert attributes_by_name((first, second)) == {"a": second}
