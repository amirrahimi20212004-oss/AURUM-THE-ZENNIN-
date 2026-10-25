"""Experiment prioritisation (directive §26).

A closed-form weighted score over ten named criteria, each in [0, 1].
No ML, no randomness. The breakdown is recorded with every enqueue so a
priority can always be explained and argued with. Historical returns
are deliberately *not* a criterion on their own: "potential economic
significance" uses development evidence only after it exists, and is
capped so a flattering in-sample number cannot dominate the queue.

Weights are UNVALIDATED judgements (docs/84 parameter register).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from aurum_core.strategy_lab.orchestration.plans import Plan
from aurum_core.strategy_lab.registry.models import StrategySpec

WEIGHTS: dict[str, float] = {
    "mechanistic_plausibility": 2.0,
    "intraday_relevance": 1.0,
    "data_availability": 1.5,
    "execution_feasibility": 1.0,
    "statistical_power": 1.0,
    "expected_information_gain": 1.5,
    "independence": 1.0,
    "computational_cost": 0.5,
    "scientific_uncertainty": 0.75,
    "economic_significance": 0.75,
}

# Replication and falsification capacity (directive §26) is not a budget
# share: every experiment carries >= 39 matched random-entry controls
# (falsification), and a PROMISING result enqueues its frozen-parameter
# replications at the highest priority (loop._replicate), so they run first.


@dataclass(frozen=True, slots=True)
class PriorityInput:
    spec: StrategySpec
    plan: Plan
    status: str
    """Current research status of the (strategy, instrument) subject."""
    data_ok: bool
    expected_trades: int | None
    duplicate_group_already_tested: bool
    n_variants: int
    dev_net_r: float | None = None
    stage: str = "entry_grid"


def score(x: PriorityInput) -> tuple[float, dict[str, float]]:
    s = x.spec
    entry_type_cost = 0.6 if "limit" in s.entry_logic.lower() else 1.0
    criteria = {
        "mechanistic_plausibility": x.plan.mechanism_prior,
        "intraday_relevance": 1.0 if max(x.plan.timeframes_seconds) <= 3600 else 0.5,
        "data_availability": 1.0 if x.data_ok else 0.0,
        "execution_feasibility": entry_type_cost
        * (0.5 if s.min_data_level != "L1" else 1.0),
        "statistical_power": (
            min(1.0, math.log10(max(x.expected_trades, 1)) / 3.0)
            if x.expected_trades
            else 0.5
        ),
        "expected_information_gain": {
            "UNTESTED": 1.0,
            "INCONCLUSIVE": 0.6,
            "PROMISING": 0.8,
            "BLOCKED": 0.3,
            "FAILED": 0.1,
            "VALIDATED": 0.2,
        }.get(x.status, 0.5),
        "independence": 0.4 if x.duplicate_group_already_tested else 1.0,
        "computational_cost": 1.0 / (1.0 + x.n_variants / 6.0),
        "scientific_uncertainty": (
            1.0 if x.status in ("UNTESTED", "INCONCLUSIVE") else 0.4
        ),
        "economic_significance": (
            min(1.0, max(0.0, x.dev_net_r) / 0.3) if x.dev_net_r is not None else 0.5
        ),
    }
    if x.stage == "validation":
        criteria["expected_information_gain"] = 1.0
    total = sum(WEIGHTS[k] * v for k, v in criteria.items()) / sum(WEIGHTS.values())
    if not x.data_ok:
        total = 0.0
    return round(total, 4), {k: round(v, 3) for k, v in criteria.items()}
