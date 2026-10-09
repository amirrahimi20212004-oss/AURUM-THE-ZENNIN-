"""The five rules, executable.

M106's brief states them as prose. Prose does not refuse anything, and this
programme has now twice found that a rule which cannot refuse is a rule that
gets quietly broken — `UNOBSERVABLE` in `forecast.conditions` only started
working when `require_observable` began raising.

    No feature without source.
    No forecast without source.
    No source without registry entry.
    No source integration without validation plan.
    No source survives if it cannot be resolved and scored.

`check_integration` is the gate the last two rules collapse into: a source
may be integrated only if it is in the register, verified by a real call,
and carries a resolution path naming the forecast, the resolving
observation, the baseline and the horizon.
"""

from __future__ import annotations

from dataclasses import dataclass

from aurum_core.information_registry.models import (
    InformationRegistryError,
    InformationSource,
    ResolutionPath,
)


@dataclass(frozen=True, slots=True)
class GovernanceVerdict:
    """Why a source may or may not be integrated."""

    source_id: str
    permitted: bool
    failures: tuple[str, ...]


def check_integration(
    source: InformationSource | None,
    resolution: ResolutionPath | None,
    *,
    registered: bool,
) -> GovernanceVerdict:
    """Apply every rule to one proposed integration.

    Returns a verdict rather than raising, because a caller auditing many
    sources needs all the failures, not the first one.
    """
    failures: list[str] = []
    if source is None:
        return GovernanceVerdict(
            source_id="",
            permitted=False,
            failures=(
                "no source: a feature or forecast without a named source is forbidden",
            ),
        )
    if not registered:
        failures.append("no registry entry for this source")
    if not source.verified:
        failures.append(
            "source is not verified: no real call to its endpoint has succeeded, "
            "so its availability is documentation rather than measurement"
        )
    if resolution is None:
        failures.append(
            "no validation plan: the forecast, resolving observation, baseline "
            "and horizon must be named before integration, not after"
        )
    if source.rows <= 0:
        failures.append("source reports no observations; nothing could be scored")
    return GovernanceVerdict(
        source_id=source.source_id, permitted=not failures, failures=tuple(failures)
    )


def require_integrable(
    source: InformationSource | None,
    resolution: ResolutionPath | None,
    *,
    registered: bool,
) -> None:
    """Raise unless every rule passes. The executable form of the register."""
    verdict = check_integration(source, resolution, registered=registered)
    if not verdict.permitted:
        raise InformationRegistryError(
            f"{verdict.source_id or 'unnamed source'} may not be integrated: "
            + "; ".join(verdict.failures)
        )
