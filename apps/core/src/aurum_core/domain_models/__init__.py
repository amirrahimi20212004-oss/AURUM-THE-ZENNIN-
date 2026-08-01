"""`aurum_core.domain_models` -- the Domain Model Engine (`docs/77`,
ADR-0061). Provides executable representations of how domains operate,
so downstream intelligence reasons from system structure rather than
raw observations:

```
Research Intelligence -> Domain Model Engine -> Hypothesis Generation
```

**Infrastructure only.** It does not generate hypotheses, validate
experiments, fit machine-learning models, execute optimisation,
allocate capital, or modify portfolio state -- and it ships no concrete
domain model of its own (no cost model, no Black-Scholes, no yield
curve, no market-specific model). Every equation and constraint's own
science is supplied by a future, domain-specific milestone; this
package only guarantees that whatever is supplied is internally
consistent, deterministically executable, and explainable.

**Domain-agnostic by construction**: `Variable.datatype` and
`Constraint.kind` are open strings, never closed vocabularies, and
every concrete type (`DomainModel`, `Variable`, `Equation`,
`Constraint`) is expressed purely in terms of `Decimal`s and Protocol
callables -- nothing here names a market, an instrument, or any
financial concept.

No schema, no persistence, no networking, no filesystem access, no
hidden global state. Every test is pure.

See the module-level docstrings for the full design; this file only
re-exports the public interface.
"""

from aurum_core.domain_models.constraints import (
    KNOWN_CONSTRAINT_KINDS,
    Constraint,
    ConstraintKind,
    InvalidConstraintError,
    build_constraint,
    validate_constraint,
)
from aurum_core.domain_models.equations import (
    Equation,
    InvalidEquationError,
    build_equation,
    validate_equation,
)
from aurum_core.domain_models.executor import (
    ConstraintCheckResult,
    DomainModelEvaluation,
    DomainModelExecutionError,
    execute,
)
from aurum_core.domain_models.explanation import (
    ConstraintUsage,
    DomainModelExplanation,
    EquationUsage,
    VariableUsage,
    explain_evaluation,
    render_explanation_lines,
)
from aurum_core.domain_models.identifiers import (
    derive_constraint_id,
    derive_domain_model_id,
    derive_equation_id,
    derive_evaluation_id,
    derive_variable_id,
)
from aurum_core.domain_models.metadata import (
    DomainModelMetadata,
    summarise_domain_model,
)
from aurum_core.domain_models.model import (
    DomainModel,
    InvalidDomainModelError,
    build_domain_model,
    validate_domain_model,
    variable_by_identifier,
)
from aurum_core.domain_models.protocols import ConstraintChecker, EquationEvaluator
from aurum_core.domain_models.registry import (
    DomainModelProvider,
    DomainModelRegistry,
    DuplicateDomainModelError,
    UnknownDomainModelError,
    get_registry,
    register_domain_model,
)
from aurum_core.domain_models.simulator import (
    SimulationResult,
    simulate,
    simulate_scenarios,
)
from aurum_core.domain_models.variables import (
    KNOWN_DATATYPES,
    DataType,
    InvalidVariableError,
    Variable,
    build_variable,
    is_within_bounds,
    validate_variable,
)

__all__ = [
    "KNOWN_CONSTRAINT_KINDS",
    "KNOWN_DATATYPES",
    "Constraint",
    "ConstraintCheckResult",
    "ConstraintChecker",
    "ConstraintKind",
    "ConstraintUsage",
    "DataType",
    "DomainModel",
    "DomainModelEvaluation",
    "DomainModelExecutionError",
    "DomainModelExplanation",
    "DomainModelMetadata",
    "DomainModelProvider",
    "DomainModelRegistry",
    "DuplicateDomainModelError",
    "Equation",
    "EquationEvaluator",
    "EquationUsage",
    "InvalidConstraintError",
    "InvalidDomainModelError",
    "InvalidEquationError",
    "InvalidVariableError",
    "SimulationResult",
    "UnknownDomainModelError",
    "Variable",
    "VariableUsage",
    "build_constraint",
    "build_domain_model",
    "build_equation",
    "build_variable",
    "derive_constraint_id",
    "derive_domain_model_id",
    "derive_equation_id",
    "derive_evaluation_id",
    "derive_variable_id",
    "execute",
    "explain_evaluation",
    "get_registry",
    "is_within_bounds",
    "register_domain_model",
    "render_explanation_lines",
    "simulate",
    "simulate_scenarios",
    "summarise_domain_model",
    "validate_constraint",
    "validate_domain_model",
    "validate_equation",
    "validate_variable",
    "variable_by_identifier",
]
