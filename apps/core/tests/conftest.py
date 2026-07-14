"""Skips DB-dependent tests with a clear, explicit reason when Postgres
isn't reachable, rather than failing with a raw connection-refused
traceback. `make up` (or CI's postgres service container) is what makes
these runnable.
"""

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from aurum_core.common.config import get_settings

_DB_DEPENDENT_FILES = {
    "test_pipeline_integration.py",
    "test_schema_grants.py",
    "test_registry.py",
    "test_audit.py",
    "test_registry_transformation_versions.py",
    "test_marketdata_ingestion.py",
    "test_marketdata_normalisation.py",
    "test_marketdata_candles.py",
    "test_marketdata_integrity.py",
    "test_marketdata_replay.py",
    "test_market_view.py",
    "test_marketdata_lineage.py",
    "test_marketdata_schema_grants.py",
    "test_marketdata_migration.py",
    "test_intelligence_feature_registry.py",
    "test_intelligence_engine.py",
    "test_intelligence_feature_view.py",
    "test_intelligence_regime_persistence.py",
    "test_intelligence_schema_grants.py",
    "test_intelligence_migration.py",
    "test_registry_parameters.py",
    "test_research_hypotheses.py",
    "test_research_snapshots.py",
    "test_research_schema_grants.py",
    "test_risk_persistence.py",
    "test_risk_schema_grants.py",
    "test_risk_migration.py",
    "test_pipeline_strategy_invocation.py",
    "test_pipeline_parity.py",
    "test_research_backtest.py",
    "test_research_experiments.py",
    "test_research_validation.py",
    "test_research_reports.py",
    "test_registry_strategies.py",
    "test_registry_strategies_migration.py",
    "test_pipeline_coordinator_multistrategy.py",
    "test_pipeline_decisions_schema_grants.py",
    "test_shadow_session.py",
    "test_shadow_events.py",
    "test_shadow_runner.py",
    "test_shadow_monitoring.py",
    "test_shadow_health.py",
    "test_shadow_alerts.py",
    "test_shadow_metrics.py",
    "test_shadow_comparison.py",
    "test_shadow_schema_grants.py",
    "test_shadow_migration.py",
    "test_paper_session.py",
    "test_paper_events.py",
    "test_paper_ledger.py",
    "test_paper_positions.py",
    "test_paper_broker.py",
    "test_paper_metrics.py",
    "test_paper_reports.py",
    "test_paper_schema_grants.py",
    "test_paper_migration.py",
    "test_challenger_champions.py",
    "test_challenger_challengers.py",
    "test_challenger_lifecycle.py",
    "test_challenger_validation_pipeline.py",
    "test_challenger_comparison.py",
    "test_challenger_promotion.py",
    "test_challenger_schema_grants.py",
    "test_challenger_migration.py",
}


def _postgres_is_reachable() -> bool:
    try:
        engine = create_engine(
            get_settings().registry_database_url, connect_args={"connect_timeout": 2}
        )
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except OperationalError:
        return False


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    if _postgres_is_reachable():
        return
    skip_marker = pytest.mark.skip(
        reason="Postgres not reachable at registry_database_url — run `make up` "
        "first (or this is CI's postgres service container)."
    )
    for item in items:
        if item.path.name in _DB_DEPENDENT_FILES:
            item.add_marker(skip_marker)
