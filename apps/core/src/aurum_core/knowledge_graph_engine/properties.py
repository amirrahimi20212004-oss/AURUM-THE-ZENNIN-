"""`Property` and `Attribute` (`docs/79` §4, ADR-0063) -- the two
named-value shapes this graph carries. **The distinction is
positional, not conceptual**: a `Property` is a named value attached
to a `Node`; an `Attribute` is the identically-shaped named value
attached to an `Edge`. The milestone's own required-type list names
both separately, so this package gives each its own type rather than
reusing one for both positions -- but the two are deliberately
interchangeable in shape (same fields, same validation) so nothing
downstream needs to special-case which one it is holding beyond
"which position did this come from."

Both are open-vocabulary: `name` is any non-empty string, `value` is
any string -- never a closed schema, never a domain-specific type
system. This package has no notion of "the value is really an
integer" or "the value is really a date"; a caller wanting typed
values encodes and decodes them itself. Keeping the value a bare `str`
is a deliberate scope decision, the same shape `terms.Entity.name`/
`terms.Predicate.name` took in `aurum_core.symbolic_reasoning`
(Milestone 60): open strings, never a closed vocabulary, never a
numeric assumption.
"""

from dataclasses import dataclass


class InvalidPropertyError(ValueError):
    """Raised when a caller-supplied `Property`/`Attribute` is
    internally inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Property:
    """A named value attached to a `Node`. `name` and `value` are both
    plain, open strings; two `Property`s with the same name and value
    are the same property (value equality)."""

    name: str
    value: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidPropertyError("Property name must not be empty")


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Attribute:
    """A named value attached to an `Edge`. Identical shape to
    `Property`, deliberately -- see the module docstring for why these
    are two types rather than one reused in both positions."""

    name: str
    value: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise InvalidPropertyError("Attribute name must not be empty")


def properties_by_name(properties: tuple[Property, ...]) -> dict[str, Property]:
    """`docs/79` §4. The last `Property` for a given `name` wins --
    used to validate that a `Node`'s own `properties` tuple carries at
    most one value per name (a genuine dict, not an append-only log)."""
    return {prop.name: prop for prop in properties}


def attributes_by_name(attributes: tuple[Attribute, ...]) -> dict[str, Attribute]:
    """`docs/79` §4. The `Attribute` counterpart of `properties_by_name`."""
    return {attribute.name: attribute for attribute in attributes}
