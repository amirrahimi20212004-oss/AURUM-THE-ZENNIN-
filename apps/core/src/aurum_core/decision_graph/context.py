"""`ExecutionContext` (`docs/81` §4) -- the immutable data store
threaded through the graph: every input a state consumes and every
output it produces lives here, keyed by name. `JsonValue` is the
closed set of types every context/outcome/trace value must belong to,
since the "Execution Trace... Export as JSON" requirement must never
fail on a value some state happened to produce.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

JsonValue = (
    str | int | float | bool | None | Sequence["JsonValue"] | Mapping[str, "JsonValue"]
)
"""Recursive alias: the closed set of types safe to `json.dumps`
without a custom encoder -- every `ExecutionContext`/`StateOutcome`/
`ExecutionTrace` value belongs to this type."""


class UnknownContextKeyError(KeyError):
    """Raised when `ExecutionContext.get` is asked for a key the
    context does not (yet) carry -- e.g. a state's own declared
    `inputs` names something no prior state has produced."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutionContext:
    """The data flowing through one graph run. Never mutated in place
    -- `with_values` returns a *new* `ExecutionContext`, `self`
    untouched, the same immutability discipline every value type in
    this package follows."""

    values: Mapping[str, JsonValue]

    def get(self, key: str) -> JsonValue:
        if key not in self.values:
            raise UnknownContextKeyError(key)
        return self.values[key]

    def get_or(self, key: str, default: JsonValue) -> JsonValue:
        return self.values.get(key, default)

    def has(self, key: str) -> bool:
        return key in self.values

    def with_values(self, updates: Mapping[str, JsonValue]) -> "ExecutionContext":
        """`docs/81` §4. A new `ExecutionContext` with `updates` merged
        in (later values win on key collision) -- `self` is untouched."""
        return ExecutionContext(values={**self.values, **updates})


def build_execution_context(
    values: Mapping[str, JsonValue] | None = None
) -> ExecutionContext:
    """`docs/81` §4. The one constructor every caller should use."""
    return ExecutionContext(values=dict(values) if values is not None else {})
