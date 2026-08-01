"""The two callable shapes this engine executes against (`docs/77` §4,
ADR-0061) -- named Protocols, not bare `Callable` aliases, so a
concrete equation/constraint implementation (this milestone supplies
none -- ADR-0061 Context) has one contract to satisfy, the same
"Protocol-first interfaces" discipline the instruction itself names.

**A true leaf.** Neither Protocol references `DomainModel` or any other
type this package declares -- both are expressed purely in terms of
`Mapping[str, Decimal]`, so `equations.py`/`constraints.py` (which need
these shapes for their own field annotations) can import this module
without it importing anything back, avoiding the circularity a
`DomainModel`-aware Protocol here would create.
"""

from collections.abc import Mapping
from decimal import Decimal
from typing import Protocol, runtime_checkable


@runtime_checkable
class EquationEvaluator(Protocol):
    """The shape an equation's deterministic evaluator must satisfy --
    every named input variable's current value in, one output value
    out. Never reads a clock, never reads global state, never raises
    for reasons other than a genuinely missing/invalid input (this
    package's own Determinism section)."""

    def __call__(self, inputs: Mapping[str, Decimal]) -> Decimal: ...


@runtime_checkable
class ConstraintChecker(Protocol):
    """The shape a constraint's deterministic check must satisfy --
    every named variable's current value in, a single pass/fail
    verdict out. Never partial, never a warning: a constraint either
    holds or it does not."""

    def __call__(self, values: Mapping[str, Decimal]) -> bool: ...
