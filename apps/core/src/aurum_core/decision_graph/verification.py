"""Verification (`docs/81` §13, "Verification Layer") -- the real
checks that must pass before Final Recommendation: data freshness,
provider agreement, confidence thresholds, missing data,
contradictions, risk limits. "If verification fails: Never continue.
Transition to Recover." Each check is a real, generic, deterministic
function over the `ExecutionContext` -- `Protocol`-typed so real
domain logic supplies its own concrete freshness/agreement/threshold
rule, the same "seam, not the engine" pattern `domain_models.Equation`/
`research_intelligence.providers.ResearchProvider` established: this
package ships no default implementation of any one check, since there
is no real market-data freshness rule, provider set, or risk limit to
check yet.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from aurum_core.decision_graph.context import ExecutionContext


@dataclass(frozen=True, slots=True, kw_only=True)
class VerificationCheckResult:
    name: str
    passed: bool
    detail: str


def verification_check_result_sort_key(result: VerificationCheckResult) -> str:
    return result.name


class VerificationCheck(Protocol):
    """One pluggable verification rule -- a data freshness, provider
    agreement, confidence threshold, missing-data, contradiction, or
    risk-limit check, or any future one. Real logic plugs in via
    dependency injection; nothing here fabricates a check result."""

    def __call__(self, context: ExecutionContext) -> VerificationCheckResult: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class VerificationReport:
    """`docs/81` §13. The complete result of one verification pass.
    `passed` is `True` only if every check passed -- a single failing
    check fails the whole report, per "if verification fails: never
    continue.\" """

    results: tuple[VerificationCheckResult, ...]

    @property
    def passed(self) -> bool:
        return all(result.passed for result in self.results)

    def failures(self) -> tuple[VerificationCheckResult, ...]:
        return tuple(result for result in self.results if not result.passed)


def run_verification(
    context: ExecutionContext, checks: Sequence[VerificationCheck]
) -> VerificationReport:
    """`docs/81` §13. Runs every check, in the order given, over
    `context` -- never short-circuits on the first failure, so a
    caller sees every real problem verification found in one pass,
    not just the first."""
    results = tuple(check(context) for check in checks)
    return VerificationReport(results=results)
