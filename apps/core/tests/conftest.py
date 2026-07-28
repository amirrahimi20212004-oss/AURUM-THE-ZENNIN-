"""Skips DB-dependent tests with a clear, explicit reason when Postgres
isn't reachable, rather than failing with a raw connection-refused
traceback. `make up` (or CI's postgres service container) is what makes
these runnable.

Two-layer mechanism (Milestone 15 Part A — the audit found the explicit
allowlist below had silently drifted, missing 9 genuinely DB-dependent
files added across Milestones 5/7/10/11, which crashed with raw
`psycopg.OperationalError` tracebacks instead of skipping cleanly):

1. **Primary — the explicit allowlist (`_DB_DEPENDENT_FILES`)**: fast,
   pre-emptive, zero-connection-attempt skipping for every file already
   known to need Postgres. This remains the first line of defense
   precisely because it is cheap (a single `SELECT 1` at collection
   time, not per-test) and gives the most specific, earliest possible
   skip reason. It must still be updated by hand when a new DB-dependent
   test file is added — nothing below removes that responsibility.
2. **Safety net — `pytest_runtest_makereport`**: catches the case the
   allowlist misses (a new DB-dependent file nobody remembered to add).
   It is deliberately gated behind `not _postgres_is_reachable()` —
   already independently confirmed once per session — so it can *never*
   convert a genuine, reachable-Postgres bug (a real connection-pool
   defect, a deadlock, a bad connection string reached only in one code
   path) into a false "skipped". It only ever activates in the exact
   scenario where Postgres is already known to be down, which is the
   only scenario this net exists to soften.

Both layers report the identical, explicit skip reason — a contributor
sees the same message whether their new test file was remembered or not.
"""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
from typing import Any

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
    "test_marketdata_providers_health.py",
    "test_marketdata_providers_selection.py",
    "test_marketdata_providers_snapshots.py",
    "test_marketdata_providers_streaming.py",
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
    "test_research_gates.py",
    "test_research_risk_integration.py",
    "test_research_validation_two_strategies.py",
    "test_risk_persistence.py",
    "test_risk_schema_grants.py",
    "test_risk_migration.py",
    "test_risk_profile.py",
    "test_pipeline_strategy_invocation.py",
    "test_pipeline_strategy_bootstrap.py",
    "test_pipeline_parity.py",
    "test_research_backtest.py",
    "test_research_experiments.py",
    "test_research_validation.py",
    "test_research_reports.py",
    "test_research_holdout_unlock.py",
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
    "test_cross_module_metrics_consistency.py",
    "test_edge_observations.py",
    "test_edge_schema_grants.py",
    "test_edge_migration.py",
    "test_discovery_research_unit.py",
    "test_discovery_lifecycle.py",
    "test_discovery_reports.py",
    "test_discovery_schema_grants.py",
    "test_discovery_migration.py",
    "test_marketdata_instrument_registry.py",
    "test_marketdata_dataset_import.py",
    "test_marketdata_dataset_certification.py",
    "test_marketdata_dataset_resampling.py",
    "test_marketdata_dataset_migration.py",
    "test_marketdata_dataset_schema_grants.py",
    "test_import_market_data_script.py",
    "test_marketdata_instrument_templates.py",
    "test_marketdata_dataset_vendor_lse.py",
    "test_portfolio_registry.py",
    "test_portfolio_performance.py",
    "test_portfolio_correlation.py",
    "test_portfolio_allocation.py",
    "test_portfolio_health.py",
    "test_portfolio_stress.py",
    "test_portfolio_state.py",
    "test_portfolio_triggers.py",
    "test_portfolio_risk_integration.py",
    "test_portfolio_schema_grants.py",
    "test_portfolio_migration.py",
    "test_knowledge_graph_schema_grants.py",
    "test_knowledge_graph_migration.py",
    "test_knowledge_graph_nodes_edges.py",
    "test_knowledge_graph_sync_reference.py",
    "test_knowledge_graph_sync_hypotheses.py",
    "test_knowledge_graph_sync_experiments.py",
    "test_knowledge_graph_sync_validation.py",
    "test_knowledge_graph_sync_execution.py",
    "test_knowledge_graph_sync_portfolio.py",
    "test_knowledge_graph_sync_orchestrator.py",
    "test_knowledge_graph_queries.py",
    "test_research_scheduler_schema_grants.py",
    "test_research_scheduler_migration.py",
    "test_research_scheduler_repository.py",
    "test_research_scheduler_queue.py",
    "test_research_scheduler_executor.py",
    "test_research_scheduler_scheduler.py",
    "test_relationship_discovery_schema_grants.py",
    "test_relationship_discovery_migration.py",
    "test_relationship_discovery_repository.py",
    "test_relationship_discovery_discovery.py",
    "test_relationship_discovery_monitoring.py",
    "test_hypothesis_engine_schema_grants.py",
    "test_hypothesis_engine_migration.py",
    "test_hypothesis_engine_evidence.py",
    "test_hypothesis_engine_repository.py",
    "test_hypothesis_engine_hypotheses.py",
    "test_hypothesis_engine_monitoring.py",
    "test_validation_evidence_engine_schema_grants.py",
    "test_validation_evidence_engine_migration.py",
    "test_validation_evidence_engine_repository.py",
    "test_validation_evidence_engine_validation.py",
    "test_validation_evidence_engine_monitoring.py",
    "test_monte_carlo_scenario_engine_schema_grants.py",
    "test_monte_carlo_scenario_engine_migration.py",
    "test_monte_carlo_scenario_engine_repository.py",
    "test_monte_carlo_scenario_engine_simulation.py",
    "test_monte_carlo_scenario_engine_scenarios.py",
    "test_monte_carlo_scenario_engine_monitoring.py",
    "test_behavioural_finance_schema_grants.py",
    "test_behavioural_finance_migration.py",
    "test_behavioural_finance_repository.py",
    "test_behavioural_finance_evidence.py",
    "test_behavioural_finance_observations.py",
    "test_behavioural_finance_monitoring.py",
    "test_market_universe_markets.py",
    "test_market_universe_discovery.py",
    "test_market_universe_evidence.py",
    "test_market_universe_repository.py",
    "test_market_universe_monitoring.py",
    "test_market_universe_schema_grants.py",
    "test_market_universe_migration.py",
    "test_research_registry_experiments.py",
    "test_research_registry_results.py",
    "test_research_registry_evidence.py",
    "test_research_registry_repository.py",
    "test_research_registry_monitoring.py",
    "test_research_registry_schema_grants.py",
    "test_research_registry_migration.py",
    "test_strategy_evolution_strategies.py",
    "test_strategy_evolution_revisions.py",
    "test_strategy_evolution_evaluations.py",
    "test_strategy_evolution_evidence.py",
    "test_strategy_evolution_repository.py",
    "test_strategy_evolution_monitoring.py",
    "test_strategy_evolution_schema_grants.py",
    "test_strategy_evolution_migration.py",
    "test_alpha_discovery_candidates.py",
    "test_alpha_discovery_assessments.py",
    "test_alpha_discovery_evidence.py",
    "test_alpha_discovery_repository.py",
    "test_alpha_discovery_monitoring.py",
    "test_alpha_discovery_schema_grants.py",
    "test_alpha_discovery_migration.py",
    "test_research_orchestrator_workflows.py",
    "test_research_orchestrator_steps.py",
    "test_research_orchestrator_dependencies.py",
    "test_research_orchestrator_repository.py",
    "test_research_orchestrator_monitoring.py",
    "test_research_orchestrator_schema_grants.py",
    "test_research_orchestrator_migration.py",
    "test_portfolio_intelligence_portfolios.py",
    "test_portfolio_intelligence_positions.py",
    "test_portfolio_intelligence_recommendations.py",
    "test_portfolio_intelligence_repository.py",
    "test_portfolio_intelligence_monitoring.py",
    "test_portfolio_intelligence_schema_grants.py",
    "test_portfolio_intelligence_migration.py",
    "test_decision_engine_decisions.py",
    "test_decision_engine_evidence.py",
    "test_decision_engine_recommendations.py",
    "test_decision_engine_repository.py",
    "test_decision_engine_monitoring.py",
    "test_decision_engine_schema_grants.py",
    "test_decision_engine_migration.py",
    "test_analytics_analyses.py",
    "test_analytics_executions.py",
    "test_analytics_results.py",
    "test_analytics_repository.py",
    "test_analytics_monitoring.py",
    "test_analytics_schema_grants.py",
    "test_analytics_migration.py",
    "test_analytics_correlation_runner.py",
    "test_analytics_correlation_repository.py",
    "test_analytics_correlation_monitoring.py",
    "test_analytics_correlation_schema_grants.py",
    "test_analytics_correlation_migration.py",
    "test_analytics_cointegration_runner.py",
    "test_analytics_cointegration_repository.py",
    "test_analytics_cointegration_monitoring.py",
    "test_analytics_cointegration_schema_grants.py",
    "test_analytics_cointegration_migration.py",
    "test_analytics_lead_lag_runner.py",
    "test_analytics_lead_lag_repository.py",
    "test_analytics_lead_lag_monitoring.py",
    "test_analytics_lead_lag_schema_grants.py",
    "test_analytics_lead_lag_migration.py",
    "test_analytics_regime_runner.py",
    "test_analytics_regime_repository.py",
    "test_analytics_regime_monitoring.py",
    "test_analytics_regime_schema_grants.py",
    "test_analytics_regime_migration.py",
    "test_research_edge_lifecycle_edges.py",
    "test_research_edge_lifecycle_evidence.py",
    "test_research_edge_lifecycle_health.py",
    "test_research_edge_lifecycle_repository.py",
    "test_research_edge_lifecycle_monitoring.py",
    "test_research_edge_lifecycle_migration.py",
    "test_research_edge_lifecycle_schema_grants.py",
    "test_research_opportunity_ranking_opportunities.py",
    "test_research_opportunity_ranking_evaluation.py",
    "test_research_opportunity_ranking_ranking_pass.py",
    "test_research_opportunity_ranking_repository.py",
    "test_research_opportunity_ranking_monitoring.py",
    "test_research_opportunity_ranking_migration.py",
    "test_research_opportunity_ranking_schema_grants.py",
    "test_research_autonomous_orchestrator_tasks.py",
    "test_research_autonomous_orchestrator_queue_management.py",
    "test_research_autonomous_orchestrator_execution.py",
    "test_research_autonomous_orchestrator_repository.py",
    "test_research_autonomous_orchestrator_monitoring.py",
    "test_research_autonomous_orchestrator_migration.py",
    "test_research_autonomous_orchestrator_schema_grants.py",
    "test_research_explainability_facts.py",
    "test_research_explainability_generation.py",
    "test_research_explainability_comparison.py",
    "test_research_explainability_lifecycle_ops.py",
    "test_research_explainability_repository.py",
    "test_research_explainability_monitoring.py",
    "test_research_explainability_migration.py",
    "test_research_explainability_schema_grants.py",
    "test_portfolio_capital_allocation_facts.py",
    "test_portfolio_capital_allocation_generation.py",
    "test_portfolio_capital_allocation_lifecycle_ops.py",
    "test_portfolio_capital_allocation_repository.py",
    "test_portfolio_capital_allocation_monitoring.py",
    "test_portfolio_capital_allocation_migration.py",
    "test_portfolio_capital_allocation_schema_grants.py",
    "test_portfolio_risk_governance_facts.py",
    "test_portfolio_risk_governance_generation.py",
    "test_portfolio_risk_governance_lifecycle_ops.py",
    "test_portfolio_risk_governance_repository.py",
    "test_portfolio_risk_governance_monitoring.py",
    "test_portfolio_risk_governance_migration.py",
    "test_portfolio_risk_governance_schema_grants.py",
    "test_portfolio_decision_authorization_facts.py",
    "test_portfolio_decision_authorization_generation.py",
    "test_portfolio_decision_authorization_lifecycle_ops.py",
    "test_portfolio_decision_authorization_repository.py",
    "test_portfolio_decision_authorization_monitoring.py",
    "test_portfolio_decision_authorization_migration.py",
    "test_portfolio_decision_authorization_schema_grants.py",
    "test_research_validation_science_facts.py",
    "test_research_validation_science_generation.py",
    "test_research_validation_science_lifecycle_ops.py",
    "test_research_validation_science_repository.py",
    "test_research_validation_science_monitoring.py",
    "test_research_validation_science_migration.py",
    "test_research_validation_science_schema_grants.py",
    "test_operator_operator_intelligence_facts.py",
    "test_operator_operator_intelligence_explanation.py",
    "test_operator_operator_intelligence_snapshot.py",
    "test_operator_operator_intelligence_session.py",
    "test_operator_operator_intelligence_timeline.py",
    "test_operator_daily_planning_schema_grants.py",
    "test_operator_daily_planning_migration.py",
    "test_operator_daily_planning_repository.py",
    "test_operator_daily_planning_generation.py",
    "test_operator_daily_planning_lifecycle_ops.py",
    "test_operator_daily_planning_comparison.py",
    "test_operator_daily_planning_explanation.py",
    "test_operator_daily_planning_snapshot.py",
    "test_operator_daily_planning_session.py",
    "test_operator_daily_planning_timeline.py",
    "test_operator_daily_planning_monitoring.py",
    "test_operator_daily_briefing_generation.py",
}

_SKIP_REASON = (
    "Postgres not reachable at registry_database_url — run `make up` "
    "first (or this is CI's postgres service container)."
)


@lru_cache
def _postgres_is_reachable() -> bool:
    """Cached per test-process — Postgres reachability does not change
    mid-run in any supported workflow (`make up` is run before pytest,
    never concurrently with it), and caching keeps the safety-net hook
    below (invoked on every test's report, all three phases) cheap."""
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
    skip_marker = pytest.mark.skip(reason=_SKIP_REASON)
    for item in items:
        if item.path.name in _DB_DEPENDENT_FILES:
            item.add_marker(skip_marker)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, Any, None]:
    """The safety net (module docstring, layer 2). Only ever inspects a
    report when `_postgres_is_reachable()` has already independently
    returned `False` for this session — a test failing with a real
    connection error while Postgres *is* reachable is never touched
    here and fails exactly as loudly as it always did."""
    outcome = yield
    if _postgres_is_reachable():
        return
    report: pytest.TestReport = outcome.get_result()
    if (
        report.failed
        and call.excinfo is not None
        and call.excinfo.errisinstance(OperationalError)
    ):
        report.outcome = "skipped"
        report.longrepr = (
            f"Skipped (safety net — {item.path.name} is not in "
            f"_DB_DEPENDENT_FILES but raised a Postgres connection error): "
            f"{_SKIP_REASON}"
        )
