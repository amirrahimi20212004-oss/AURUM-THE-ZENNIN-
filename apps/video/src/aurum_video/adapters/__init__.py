"""Experiment adapters: one per experiment whose evidence has been mapped."""

from __future__ import annotations

from ..story import StorySpec
from .base import Adapter
from .p812 import P812
from .p812_story import SPEC as P812_SPEC

REGISTRY: dict[str, tuple[type[Adapter], StorySpec]] = {
    "P812": (P812, P812_SPEC),
}


def get(experiment_id: str) -> tuple[Adapter, StorySpec]:
    try:
        cls, spec = REGISTRY[experiment_id.upper()]
    except KeyError:
        raise KeyError(
            f"no adapter for {experiment_id}; known: {sorted(REGISTRY)}"
        ) from None
    return cls(), spec
