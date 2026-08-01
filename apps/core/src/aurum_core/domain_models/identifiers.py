"""Deterministic identifier derivation (`docs/77` §3, ADR-0061).

**The hashing primitive is reused from `edge_intelligence.identifiers`,
not reimplemented** -- the same reuse `hypothesis_generation`,
`validation_intelligence` and `research_intelligence` already
established. This module adds only the `derive_*_id` wrappers naming
what *this* engine identifies: variables, equations, constraints,
domain models, and the evaluations a model produces.

Every identifier is a function of the content alone, so the same
variable/equation/constraint/model declared identically in a different
process on a different day carries the same id -- no UUID4, no
counter, no clock read anywhere in this module.
"""

from aurum_core.edge_intelligence.identifiers import derive_identifier


def derive_variable_id(*, identifier: str, units: str, datatype: str) -> str:
    """`docs/77` §5. A variable is identified by its own declared
    identity -- identifier, units, and datatype -- so a variable
    re-declared identically in two different models carries the same
    id, letting `adapters/research_intelligence.py` and future callers
    bind against it by content, not by object identity."""
    return derive_identifier("dmv", identifier, units, datatype)


def derive_equation_id(
    *,
    identifier: str,
    expression: str,
    inputs: tuple[str, ...],
    outputs: tuple[str, ...],
) -> str:
    """`docs/77` §6. Inputs/outputs are joined in the order given -- the
    caller (`equations.py`'s `build_equation`) sorts them first, so two
    equations naming the same variables in a different declaration order
    still derive the same id."""
    return derive_identifier(
        "dmq", identifier, expression, "|".join(inputs), "|".join(outputs)
    )


def derive_constraint_id(*, identifier: str, kind: str, expression: str) -> str:
    """`docs/77` §7."""
    return derive_identifier("dmc", identifier, kind, expression)


def derive_domain_model_id(
    *, identifier: str, name: str, variable_ids: tuple[str, ...]
) -> str:
    """`docs/77` §8. A domain model is identified by its own declared
    identity plus which variables it declares -- two models with the
    same name but a genuinely different variable set are different
    models. `variable_ids` is sorted by the caller
    (`model.build_domain_model`) before this is called."""
    return derive_identifier("dmm", identifier, name, "|".join(variable_ids))


def derive_evaluation_id(
    *, domain_model_id: str, inputs_fingerprint: str, evaluated_at: str
) -> str:
    """`docs/77` §10. One evaluation is fully determined by which model
    produced it, what inputs it was run against, and the instant it was
    evaluated -- re-running the identical inputs at the identical instant
    (a legitimate case in a replayed/reproduced analysis) yields the
    identical evaluation id, by design."""
    return derive_identifier("dme", domain_model_id, inputs_fingerprint, evaluated_at)
