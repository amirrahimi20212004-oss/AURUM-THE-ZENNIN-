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
    "aurum_core.common.eventbus",
    "aurum_core.common.identifiers",
    "aurum_core.common.build_info",
    "aurum_core.api",
    "aurum_core.api.app",
    "aurum_core.api.routes.health",
    "aurum_core.ai_gateway",
    "aurum_core.audit",
    "aurum_core.audit.models",
    "aurum_core.audit.db",
    "aurum_core.audit.repository",
    "aurum_core.intelligence",
    "aurum_core.intelligence.db",
    "aurum_core.intelligence.models",
    "aurum_core.intelligence.identity",
    "aurum_core.intelligence.sessions",
    "aurum_core.intelligence.feature_registry",
    "aurum_core.intelligence.features",
    "aurum_core.intelligence.engine",
    "aurum_core.intelligence.feature_view",
    "aurum_core.intelligence.regime",
    "aurum_core.intelligence.snapshots",
    "aurum_core.learning",
    "aurum_core.marketdata",
    "aurum_core.marketdata.adapters",
    "aurum_core.marketdata.adapters.base",
    "aurum_core.marketdata.adapters.fixture",
    "aurum_core.marketdata.adapters.london_strategic_edge",
    "aurum_core.marketdata.db",
    "aurum_core.marketdata.models",
    "aurum_core.marketdata.identity",
    "aurum_core.marketdata.ingestion",
    "aurum_core.marketdata.normalisation",
    "aurum_core.marketdata.candles",
    "aurum_core.marketdata.integrity",
    "aurum_core.marketdata.replay",
    "aurum_core.marketdata.market_view",
    "aurum_core.marketdata.lineage",
    "aurum_core.pipeline",
    "aurum_core.pipeline.models",
    "aurum_core.pipeline.db",
    "aurum_core.pipeline.repository",
    "aurum_core.pipeline.coordinator",
    "aurum_core.pipeline.fingerprint",
    "aurum_core.registry",
    "aurum_core.registry.models",
    "aurum_core.registry.db",
    "aurum_core.registry.repository",
    "aurum_core.research",
    "aurum_core.research.db",
    "aurum_core.research.models",
    "aurum_core.research.hypotheses",
    "aurum_core.research.snapshots",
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
