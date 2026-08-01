"""The Variable (`docs/77` §5, ADR-0061) -- a measurable quantity a
`DomainModel` reasons over.

`datatype` is a deliberately **open** `str`, not a closed `Literal` --
this package must "represent any scientific, engineering, economic or
financial system" (the milestone's own architectural note), and a
closed vocabulary would need a code change for every new kind of
quantity a future domain model wants to declare. `KNOWN_DATATYPES`
documents four common values for reference only, mirroring
`research_intelligence.providers.KNOWN_PROVIDER_SOURCES`'s identical
"open field, documented but not enforced" precedent.

`bounds` is `(lower, upper)`, either side `None` for "unbounded on
that side" -- never a single min-or-max field, since many real
quantities (temperature, a signed flow) are bounded on one side only.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.domain_models.identifiers import derive_variable_id

DataType = str

KNOWN_DATATYPES: tuple[str, ...] = ("continuous", "discrete", "boolean", "categorical")
"""Documentation only -- `Variable.datatype` accepts any non-empty
string (module docstring), so a fifth kind needs no change here."""


class InvalidVariableError(ValueError):
    """Raised when a caller-supplied `Variable` is internally
    inconsistent -- never silently repaired (this package's own
    "validate, never repair" discipline, mirroring `research_
    intelligence.market_inputs.InvalidMarketInputError`)."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Variable:
    """One measurable quantity. `order=True` sorts by
    `(identifier, units, datatype)`, so a caller-supplied, unordered
    variable set always has one stable, reproducible order."""

    identifier: str
    name: str
    units: str
    datatype: DataType
    description: str
    lower_bound: Decimal | None = None
    upper_bound: Decimal | None = None
    variable_id: str = ""
    """Populated by `build_variable` -- never set directly by a caller
    constructing a `Variable` literal in a test, where it defaults to
    the empty string and identity is irrelevant to what is being
    exercised."""


def validate_variable(variable: Variable) -> Variable:
    """`docs/77` §5. Raises rather than repairing: an inverted bound
    range would silently make every constraint referencing this
    variable unsatisfiable."""
    if not variable.identifier.strip():
        raise InvalidVariableError("identifier must not be empty")
    if not variable.name.strip():
        raise InvalidVariableError("name must not be empty")
    if not variable.datatype.strip():
        raise InvalidVariableError("datatype must not be empty")
    if not variable.description.strip():
        raise InvalidVariableError("description must not be empty")
    if variable.lower_bound is not None and not variable.lower_bound.is_finite():
        raise InvalidVariableError("lower_bound must be a finite Decimal or None")
    if variable.upper_bound is not None and not variable.upper_bound.is_finite():
        raise InvalidVariableError("upper_bound must be a finite Decimal or None")
    if (
        variable.lower_bound is not None
        and variable.upper_bound is not None
        and variable.lower_bound > variable.upper_bound
    ):
        raise InvalidVariableError("lower_bound must not exceed upper_bound")
    return variable


def build_variable(
    *,
    identifier: str,
    name: str,
    units: str,
    datatype: DataType,
    description: str,
    lower_bound: Decimal | None = None,
    upper_bound: Decimal | None = None,
) -> Variable:
    """`docs/77` §5. The one constructor every caller should use --
    derives `variable_id` and validates in one step, so a `Variable`
    built through this function is never in an invalid or unidentified
    state."""
    return validate_variable(
        Variable(
            identifier=identifier,
            name=name,
            units=units,
            datatype=datatype,
            description=description,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            variable_id=derive_variable_id(
                identifier=identifier, units=units, datatype=datatype
            ),
        )
    )


def is_within_bounds(variable: Variable, value: Decimal) -> bool:
    """`docs/77` §5. `True` when `variable` declares no bound on a
    given side."""
    if variable.lower_bound is not None and value < variable.lower_bound:
        return False
    return not (variable.upper_bound is not None and value > variable.upper_bound)
