"""Read-side helpers over the static catalogue: filtering, duplicate
groups, and the structural consistency checks every build must pass."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from aurum_core.strategy_lab.registry.catalog import CATALOG, CATALOG_BY_ID
from aurum_core.strategy_lab.registry.models import StrategySpec
from aurum_core.strategy_lab.registry.sources import SOURCES_BY_ID


def filter_catalog(
    *,
    family: str | None = None,
    instrument: str | None = None,
    min_data_level: str | None = None,
    implementation_status: str | None = None,
    provenance_class: str | None = None,
    specs: Iterable[StrategySpec] = CATALOG,
) -> list[StrategySpec]:
    out: list[StrategySpec] = []
    for spec in specs:
        if family is not None and spec.family != family:
            continue
        if instrument is not None and not any(
            instrument.upper() in i.upper() for i in spec.required_instruments
        ):
            continue
        if min_data_level is not None and spec.min_data_level != min_data_level:
            continue
        if implementation_status is not None and spec.implementation_status != (
            implementation_status
        ):
            continue
        if provenance_class is not None and (
            spec.provenance_class or "unclassified"
        ) != (provenance_class):
            continue
        out.append(spec)
    return out


@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    group_id: str
    members: tuple[str, ...]
    kinds: tuple[str, ...]


def duplicate_groups(specs: Iterable[StrategySpec] = CATALOG) -> list[DuplicateGroup]:
    grouped: dict[str, list[StrategySpec]] = defaultdict(list)
    for spec in specs:
        if spec.duplicate_group is not None:
            grouped[spec.duplicate_group].append(spec)
    return [
        DuplicateGroup(
            group_id=gid,
            members=tuple(s.strategy_id for s in members),
            kinds=tuple(sorted({s.duplicate_kind or "" for s in members})),
        )
        for gid, members in sorted(grouped.items())
    ]


def catalog_problems(
    *,
    known_generators: frozenset[str] | None = None,
    specs: Iterable[StrategySpec] = CATALOG,
) -> list[str]:
    """Structural problems with the catalogue. Empty means consistent.
    `known_generators`, when given, is the set of registered signal
    generators every `implementation_ref` must resolve to."""
    problems: list[str] = []
    seen: set[str] = set()
    specs = list(specs)
    by_id = {s.strategy_id: s for s in specs}
    for spec in specs:
        if spec.strategy_id in seen:
            problems.append(f"duplicate strategy_id {spec.strategy_id}")
        seen.add(spec.strategy_id)
        if spec.source_id not in SOURCES_BY_ID:
            problems.append(f"{spec.strategy_id}: unknown source {spec.source_id}")
        if spec.reconstruction_of is not None:
            target = spec.reconstruction_of
            if target.startswith("SRC-"):
                if target.split(" ", 1)[0] not in SOURCES_BY_ID:
                    problems.append(
                        f"{spec.strategy_id}: reconstructs unknown source {target}"
                    )
            elif target not in by_id:
                problems.append(
                    f"{spec.strategy_id}: reconstructs unknown strategy {target}"
                )
        if (
            known_generators is not None
            and spec.implementation_status in ("implemented", "partially_implemented")
            and spec.implementation_ref is not None
            and not spec.implementation_ref.startswith("aurum_core.")
            and spec.implementation_ref not in known_generators
        ):
            problems.append(
                f"{spec.strategy_id}: implementation_ref {spec.implementation_ref!r} "
                "is not a registered generator"
            )
        source = SOURCES_BY_ID.get(spec.source_id)
        if (
            source is not None
            and source.verification != "VERIFIED"
            and spec.provenance_class == "A"
        ):
            problems.append(f"{spec.strategy_id}: class A from an unverified source")
    return problems


def summary_counts(
    specs: Iterable[StrategySpec] = CATALOG,
) -> dict[str, dict[str, int]]:
    by: dict[str, dict[str, int]] = {
        "family": defaultdict(int),
        "implementation_status": defaultdict(int),
        "provenance_class": defaultdict(int),
        "min_data_level": defaultdict(int),
        "source_verification": defaultdict(int),
    }
    for s in specs:
        by["family"][s.family] += 1
        by["implementation_status"][s.implementation_status] += 1
        by["provenance_class"][s.provenance_class or "unclassified"] += 1
        by["min_data_level"][s.min_data_level] += 1
        by["source_verification"][s.source_verification] += 1
    return {k: dict(sorted(v.items())) for k, v in by.items()}


def get_spec(strategy_id: str) -> StrategySpec:
    try:
        return CATALOG_BY_ID[strategy_id]
    except KeyError:
        raise KeyError(f"unknown strategy_id {strategy_id!r}") from None
