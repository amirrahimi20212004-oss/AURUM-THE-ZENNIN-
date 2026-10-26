"""Lab configuration: which datasets exist, what execution costs to
assume for each, the research budget.

Costs live here — in a file the owner writes and signs off — not in
code, so DOC-11 §5's "no built-in cost default" holds: the repository
ships only an *example* config whose every number is labelled an
UNVALIDATED assumption. An instrument with no declared cost cannot be
researched.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from aurum_core.strategy_lab.engine.orders import CostModel
from aurum_core.strategy_lab.orchestration.scheduler import Budget


@dataclass(frozen=True, slots=True)
class DatasetEntry:
    file: Path
    instrument_key: str
    aliases: tuple[str, ...]
    """Catalogue instrument names this dataset may serve (e.g. "XAUUSD").
    Explicit — the lab never guesses that a CFD is a future."""
    cost: CostModel
    role: str = "primary"


@dataclass(frozen=True, slots=True)
class LabConfig:
    state_dir: Path
    datasets: tuple[DatasetEntry, ...]
    budget: Budget = field(default_factory=Budget)
    strategies: tuple[str, ...] | None = None
    """None = every implemented catalogue entry with a plan."""
    n_controls: int = 40
    mlflow: bool = False
    aux: dict[str, dict[str, str]] = field(default_factory=dict)
    """strategy_id -> {primary instrument_key: aux instrument_key}."""
    max_cycles: int = 4
    engineering_mode: bool = False
    conditional_research: bool = True
    """P836: after a family's development stage concludes, also ask *when*
    its best variant works (conditional edge + recency study)."""


def load_config(path: Path) -> LabConfig:
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    base = path.parent
    datasets = []
    for d in raw["datasets"]:
        cost = d.get("cost")
        if cost is None:
            raise ValueError(
                f"dataset {d['file']}: no cost assumptions declared; the lab has no default "
                "(DOC-11 §5). Add spread / slippage_per_side / commission_per_side."
            )
        datasets.append(
            DatasetEntry(
                file=(base / d["file"]).resolve(),
                instrument_key=d["instrument_key"],
                aliases=tuple(a.upper() for a in d.get("aliases", [])),
                cost=CostModel(
                    name=cost.get("name", d["instrument_key"]),
                    spread=float(cost["spread"]),
                    slippage_per_side=float(cost["slippage_per_side"]),
                    commission_per_side=float(cost["commission_per_side"]),
                    assumption_source=cost.get(
                        "assumption_source", "UNVALIDATED assumption"
                    ),
                ),
                role=d.get("role", "primary"),
            )
        )
    budget = Budget(**raw.get("budget", {}))
    strategies = (
        tuple(raw["strategies"]) if raw.get("strategies") not in (None, "all") else None
    )
    return LabConfig(
        state_dir=(base / raw.get("state_dir", "lab_state")).resolve(),
        datasets=tuple(datasets),
        budget=budget,
        strategies=strategies,
        n_controls=int(raw.get("n_controls", 40)),
        mlflow=bool(raw.get("mlflow", False)),
        aux=raw.get("aux", {}),
        max_cycles=int(raw.get("max_cycles", 4)),
        engineering_mode=bool(raw.get("engineering_mode", False)),
        conditional_research=bool(raw.get("conditional_research", True)),
    )
