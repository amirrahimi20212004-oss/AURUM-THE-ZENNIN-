"""Proves the aurum_core package and its declared submodules import cleanly."""

import importlib

import pytest

SUBMODULES = [
    "aurum_core",
    "aurum_core.common",
    "aurum_core.common.config",
    "aurum_core.common.logging",
    "aurum_core.common.time",
    "aurum_core.common.clock",
    "aurum_core.api",
    "aurum_core.api.app",
    "aurum_core.api.routes.health",
    "aurum_core.ai_gateway",
    "aurum_core.audit",
    "aurum_core.intelligence",
    "aurum_core.learning",
    "aurum_core.marketdata",
    "aurum_core.pipeline",
    "aurum_core.registry",
    "aurum_core.research",
    "aurum_core.risk",
    "aurum_core.signals",
    "aurum_core.strategies",
    "aurum_core.strategies.framework",
    "aurum_core.strategies.trend_pullback",
    "aurum_core.strategies.failed_breakout",
    "aurum_core.strategies.opening_drive",
    "aurum_core.strategies.range_reversion",
]


@pytest.mark.parametrize("module_name", SUBMODULES)
def test_module_imports(module_name: str) -> None:
    importlib.import_module(module_name)


def test_package_version_is_set() -> None:
    import aurum_core

    assert aurum_core.__version__
