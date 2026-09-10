"""Environment-driven application configuration.

`common` owns config loading (docs/03 §3) and is stdlib-only per the
DOC-03 §4 import matrix — this loader uses no third-party dependency so
that rule holds exactly, not by convention.
"""

import os
from dataclasses import dataclass
from functools import lru_cache

_VALID_ENVIRONMENTS = frozenset({"dev", "staging", "prod"})
_VALID_LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
_VALID_LOG_FORMATS = frozenset({"json", "console"})
_VALID_MARKETDATA_ADAPTERS = frozenset({"fixture", "london_strategic_edge"})

_ENV_PREFIX = "AURUM_"


@dataclass(frozen=True, slots=True)
class Settings:
    """Process-wide configuration.

    Database URLs are per-module (docs/02 P-10: "distinct DB roles per
    module schema with least privilege"): `registry`, `audit`, and
    `pipeline` each connect with a different, schema-scoped Postgres role
    — there is deliberately no single shared "database_url" a bug could
    use to reach another module's schema.
    """

    environment: str = "dev"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    log_format: str = "json"
    registry_database_url: str = (
        "postgresql+psycopg://aurum_registry:aurum_registry@localhost:5432/aurum"
    )
    audit_database_url: str = (
        "postgresql+psycopg://aurum_audit:aurum_audit@localhost:5432/aurum"
    )
    decisions_database_url: str = (
        "postgresql+psycopg://aurum_pipeline:aurum_pipeline@localhost:5432/aurum"
    )
    marketdata_database_url: str = (
        "postgresql+psycopg://aurum_marketdata:aurum_marketdata@localhost:5432/aurum"
    )
    marketdata_adapter: str = "london_strategic_edge"
    """The historical-data vendor this deployment fetches from. Defaults
    to London Strategic Edge: it is the one vendor whose adapter is
    live-confirmed end to end (ADR-0024; `docs/06` §16), and real
    XAU/USD, EUR/USD and NAS100 corpora have been ingested and certified
    through it. `"fixture"` remains available for tests and offline work
    and must be selected explicitly — a default of `"fixture"` meant a
    misconfigured deployment silently fell back to synthetic data, which
    is precisely the failure P-11 exists to prevent.

    Selecting a vendor here is **not** an activation claim: nothing in
    `marketdata.providers.activation` moves past
    `"credential_present_unverified"` on the strength of this setting or
    of a configured key, by design."""
    marketdata_lse_api_key: str | None = None
    """London Strategic Edge API key. Resolved by the *caller* and passed
    into `LondonStrategicEdgeConfig` explicitly — the adapter never reads
    this (or any environment variable) itself, keeping it a pure,
    mockable unit. Set it via the `AURUM_MARKETDATA_LSE_API_KEY`
    environment variable or `apps/core/.env`; never commit its value."""
    marketdata_oanda_account_token: str | None = None
    """Milestone 15 Part F — credential-presence surface only; no code
    path reads this to activate real ingestion (`marketdata.providers.
    activation` module docstring: credential presence alone can never
    mean "live-verified")."""
    marketdata_twelve_data_api_key: str | None = None
    marketdata_massive_api_key: str | None = None
    marketdata_finnhub_api_key: str | None = None
    intelligence_database_url: str = (
        "postgresql+psycopg://aurum_intelligence:aurum_intelligence@localhost:5432/aurum"
    )
    research_database_url: str = (
        "postgresql+psycopg://aurum_research:aurum_research@localhost:5432/aurum"
    )
    risk_database_url: str = (
        "postgresql+psycopg://aurum_risk:aurum_risk@localhost:5432/aurum"
    )
    shadow_database_url: str = (
        "postgresql+psycopg://aurum_shadow:aurum_shadow@localhost:5432/aurum"
    )
    paper_database_url: str = (
        "postgresql+psycopg://aurum_paper:aurum_paper@localhost:5432/aurum"
    )
    challenger_database_url: str = (
        "postgresql+psycopg://aurum_challenger:aurum_challenger@localhost:5432/aurum"
    )
    edge_database_url: str = (
        "postgresql+psycopg://aurum_edge:aurum_edge@localhost:5432/aurum"
    )
    discovery_database_url: str = (
        "postgresql+psycopg://aurum_discovery:aurum_discovery@localhost:5432/aurum"
    )
    portfolio_database_url: str = (
        "postgresql+psycopg://aurum_portfolio:aurum_portfolio@localhost:5432/aurum"
    )
    knowledge_graph_database_url: str = (
        "postgresql+psycopg://aurum_knowledge_graph:aurum_knowledge_graph@localhost:5432/aurum"
    )
    research_scheduler_database_url: str = (
        "postgresql+psycopg://aurum_research_scheduler:aurum_research_scheduler@localhost:5432/aurum"
    )
    relationship_discovery_database_url: str = (
        "postgresql+psycopg://aurum_relationship_discovery:aurum_relationship_discovery@localhost:5432/aurum"
    )
    hypothesis_engine_database_url: str = (
        "postgresql+psycopg://aurum_hypothesis_engine:aurum_hypothesis_engine@localhost:5432/aurum"
    )
    validation_evidence_engine_database_url: str = (
        "postgresql+psycopg://aurum_validation_evidence_engine:aurum_validation_evidence_engine@localhost:5432/aurum"
    )
    monte_carlo_scenario_engine_database_url: str = (
        "postgresql+psycopg://aurum_monte_carlo_scenario_engine:aurum_monte_carlo_scenario_engine@localhost:5432/aurum"
    )
    behavioural_finance_database_url: str = (
        "postgresql+psycopg://aurum_behavioural_finance:aurum_behavioural_finance@localhost:5432/aurum"
    )
    market_universe_database_url: str = (
        "postgresql+psycopg://aurum_market_universe:aurum_market_universe@localhost:5432/aurum"
    )
    research_registry_database_url: str = (
        "postgresql+psycopg://aurum_research_registry:aurum_research_registry@localhost:5432/aurum"
    )
    strategy_evolution_database_url: str = (
        "postgresql+psycopg://aurum_strategy_evolution:aurum_strategy_evolution@localhost:5432/aurum"
    )
    alpha_discovery_database_url: str = (
        "postgresql+psycopg://aurum_alpha_discovery:aurum_alpha_discovery@localhost:5432/aurum"
    )
    research_orchestrator_database_url: str = (
        "postgresql+psycopg://aurum_research_orchestrator:aurum_research_orchestrator@localhost:5432/aurum"
    )
    portfolio_intelligence_database_url: str = (
        "postgresql+psycopg://aurum_portfolio_intelligence:aurum_portfolio_intelligence@localhost:5432/aurum"
    )
    decision_engine_database_url: str = (
        "postgresql+psycopg://aurum_decision_engine:aurum_decision_engine@localhost:5432/aurum"
    )
    analytics_database_url: str = (
        "postgresql+psycopg://aurum_analytics:aurum_analytics@localhost:5432/aurum"
    )
    operator_database_url: str = (
        "postgresql+psycopg://aurum_operator:aurum_operator@localhost:5432/aurum"
    )
    """Milestone 53: shared by every `aurum_core.operator.*` subpackage
    needing persistence (`daily_planning`) -- `operator_intelligence`
    itself remains schema-less (ADR-0054), same "one schema/role per
    top-level package, shared across its subpackages" convention as
    `portfolio_database_url`/`research_database_url`."""
    research_runner_database_url: str = (
        "postgresql+psycopg://aurum_research_runner:aurum_research_runner@localhost:5432/aurum"
    )

    def __post_init__(self) -> None:
        if self.environment not in _VALID_ENVIRONMENTS:
            raise ValueError(
                f"{_ENV_PREFIX}ENVIRONMENT must be one of "
                f"{sorted(_VALID_ENVIRONMENTS)}, got {self.environment!r}"
            )
        if not 1 <= self.port <= 65535:
            raise ValueError(
                f"{_ENV_PREFIX}PORT must be between 1 and 65535, got {self.port}"
            )
        if self.log_level not in _VALID_LOG_LEVELS:
            raise ValueError(
                f"{_ENV_PREFIX}LOG_LEVEL must be one of "
                f"{sorted(_VALID_LOG_LEVELS)}, got {self.log_level!r}"
            )
        if self.log_format not in _VALID_LOG_FORMATS:
            raise ValueError(
                f"{_ENV_PREFIX}LOG_FORMAT must be one of "
                f"{sorted(_VALID_LOG_FORMATS)}, got {self.log_format!r}"
            )
        for field_name in (
            "registry_database_url",
            "audit_database_url",
            "decisions_database_url",
            "marketdata_database_url",
            "intelligence_database_url",
            "research_database_url",
            "risk_database_url",
            "shadow_database_url",
            "paper_database_url",
            "challenger_database_url",
            "edge_database_url",
            "discovery_database_url",
            "portfolio_database_url",
            "knowledge_graph_database_url",
            "research_scheduler_database_url",
            "relationship_discovery_database_url",
            "hypothesis_engine_database_url",
            "validation_evidence_engine_database_url",
            "monte_carlo_scenario_engine_database_url",
            "behavioural_finance_database_url",
            "market_universe_database_url",
            "research_registry_database_url",
            "strategy_evolution_database_url",
            "alpha_discovery_database_url",
            "research_orchestrator_database_url",
            "portfolio_intelligence_database_url",
            "decision_engine_database_url",
            "analytics_database_url",
            "operator_database_url",
            "research_runner_database_url",
        ):
            value = getattr(self, field_name)
            if not value.startswith("postgresql+psycopg://"):
                raise ValueError(
                    f"{field_name} must be a postgresql+psycopg:// URL, got {value!r}"
                )
        if self.marketdata_adapter not in _VALID_MARKETDATA_ADAPTERS:
            raise ValueError(
                f"{_ENV_PREFIX}MARKETDATA_ADAPTER must be one of "
                f"{sorted(_VALID_MARKETDATA_ADAPTERS)}, got {self.marketdata_adapter!r}"
            )


def _load_env_file(path: str = ".env") -> dict[str, str]:
    """Parse a simple KEY=VALUE .env file if present. No third-party parser."""
    values: dict[str, str] = {}
    if not os.path.isfile(path):
        return values
    with open(path, encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _read(name: str, default: str, env_file_values: dict[str, str]) -> str:
    """Real process environment always wins over the .env file."""
    if name in os.environ:
        return os.environ[name]
    return env_file_values.get(name, default)


def _read_int(name: str, default: int, env_file_values: dict[str, str]) -> int:
    raw = _read(name, str(default), env_file_values)
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide Settings singleton (cached; read once per process)."""
    env_file_values = _load_env_file()
    defaults = Settings()
    return Settings(
        environment=_read(f"{_ENV_PREFIX}ENVIRONMENT", "dev", env_file_values),
        host=_read(f"{_ENV_PREFIX}HOST", "0.0.0.0", env_file_values),
        port=_read_int(f"{_ENV_PREFIX}PORT", 8000, env_file_values),
        log_level=_read(f"{_ENV_PREFIX}LOG_LEVEL", "INFO", env_file_values),
        log_format=_read(f"{_ENV_PREFIX}LOG_FORMAT", "json", env_file_values),
        registry_database_url=_read(
            f"{_ENV_PREFIX}REGISTRY_DATABASE_URL",
            defaults.registry_database_url,
            env_file_values,
        ),
        audit_database_url=_read(
            f"{_ENV_PREFIX}AUDIT_DATABASE_URL",
            defaults.audit_database_url,
            env_file_values,
        ),
        decisions_database_url=_read(
            f"{_ENV_PREFIX}DECISIONS_DATABASE_URL",
            defaults.decisions_database_url,
            env_file_values,
        ),
        marketdata_database_url=_read(
            f"{_ENV_PREFIX}MARKETDATA_DATABASE_URL",
            defaults.marketdata_database_url,
            env_file_values,
        ),
        marketdata_adapter=_read(
            f"{_ENV_PREFIX}MARKETDATA_ADAPTER",
            defaults.marketdata_adapter,
            env_file_values,
        ),
        marketdata_lse_api_key=(
            _read(f"{_ENV_PREFIX}MARKETDATA_LSE_API_KEY", "", env_file_values) or None
        ),
        marketdata_oanda_account_token=(
            _read(f"{_ENV_PREFIX}MARKETDATA_OANDA_ACCOUNT_TOKEN", "", env_file_values)
            or None
        ),
        marketdata_twelve_data_api_key=(
            _read(f"{_ENV_PREFIX}MARKETDATA_TWELVE_DATA_API_KEY", "", env_file_values)
            or None
        ),
        marketdata_massive_api_key=(
            _read(f"{_ENV_PREFIX}MARKETDATA_MASSIVE_API_KEY", "", env_file_values)
            or None
        ),
        marketdata_finnhub_api_key=(
            _read(f"{_ENV_PREFIX}MARKETDATA_FINNHUB_API_KEY", "", env_file_values)
            or None
        ),
        intelligence_database_url=_read(
            f"{_ENV_PREFIX}INTELLIGENCE_DATABASE_URL",
            defaults.intelligence_database_url,
            env_file_values,
        ),
        research_database_url=_read(
            f"{_ENV_PREFIX}RESEARCH_DATABASE_URL",
            defaults.research_database_url,
            env_file_values,
        ),
        risk_database_url=_read(
            f"{_ENV_PREFIX}RISK_DATABASE_URL",
            defaults.risk_database_url,
            env_file_values,
        ),
        shadow_database_url=_read(
            f"{_ENV_PREFIX}SHADOW_DATABASE_URL",
            defaults.shadow_database_url,
            env_file_values,
        ),
        paper_database_url=_read(
            f"{_ENV_PREFIX}PAPER_DATABASE_URL",
            defaults.paper_database_url,
            env_file_values,
        ),
        challenger_database_url=_read(
            f"{_ENV_PREFIX}CHALLENGER_DATABASE_URL",
            defaults.challenger_database_url,
            env_file_values,
        ),
        edge_database_url=_read(
            f"{_ENV_PREFIX}EDGE_DATABASE_URL",
            defaults.edge_database_url,
            env_file_values,
        ),
        discovery_database_url=_read(
            f"{_ENV_PREFIX}DISCOVERY_DATABASE_URL",
            defaults.discovery_database_url,
            env_file_values,
        ),
        portfolio_database_url=_read(
            f"{_ENV_PREFIX}PORTFOLIO_DATABASE_URL",
            defaults.portfolio_database_url,
            env_file_values,
        ),
        knowledge_graph_database_url=_read(
            f"{_ENV_PREFIX}KNOWLEDGE_GRAPH_DATABASE_URL",
            defaults.knowledge_graph_database_url,
            env_file_values,
        ),
        research_scheduler_database_url=_read(
            f"{_ENV_PREFIX}RESEARCH_SCHEDULER_DATABASE_URL",
            defaults.research_scheduler_database_url,
            env_file_values,
        ),
        relationship_discovery_database_url=_read(
            f"{_ENV_PREFIX}RELATIONSHIP_DISCOVERY_DATABASE_URL",
            defaults.relationship_discovery_database_url,
            env_file_values,
        ),
        hypothesis_engine_database_url=_read(
            f"{_ENV_PREFIX}HYPOTHESIS_ENGINE_DATABASE_URL",
            defaults.hypothesis_engine_database_url,
            env_file_values,
        ),
        validation_evidence_engine_database_url=_read(
            f"{_ENV_PREFIX}VALIDATION_EVIDENCE_ENGINE_DATABASE_URL",
            defaults.validation_evidence_engine_database_url,
            env_file_values,
        ),
        monte_carlo_scenario_engine_database_url=_read(
            f"{_ENV_PREFIX}MONTE_CARLO_SCENARIO_ENGINE_DATABASE_URL",
            defaults.monte_carlo_scenario_engine_database_url,
            env_file_values,
        ),
        behavioural_finance_database_url=_read(
            f"{_ENV_PREFIX}BEHAVIOURAL_FINANCE_DATABASE_URL",
            defaults.behavioural_finance_database_url,
            env_file_values,
        ),
        market_universe_database_url=_read(
            f"{_ENV_PREFIX}MARKET_UNIVERSE_DATABASE_URL",
            defaults.market_universe_database_url,
            env_file_values,
        ),
        research_registry_database_url=_read(
            f"{_ENV_PREFIX}RESEARCH_REGISTRY_DATABASE_URL",
            defaults.research_registry_database_url,
            env_file_values,
        ),
        strategy_evolution_database_url=_read(
            f"{_ENV_PREFIX}STRATEGY_EVOLUTION_DATABASE_URL",
            defaults.strategy_evolution_database_url,
            env_file_values,
        ),
        alpha_discovery_database_url=_read(
            f"{_ENV_PREFIX}ALPHA_DISCOVERY_DATABASE_URL",
            defaults.alpha_discovery_database_url,
            env_file_values,
        ),
        research_orchestrator_database_url=_read(
            f"{_ENV_PREFIX}RESEARCH_ORCHESTRATOR_DATABASE_URL",
            defaults.research_orchestrator_database_url,
            env_file_values,
        ),
        portfolio_intelligence_database_url=_read(
            f"{_ENV_PREFIX}PORTFOLIO_INTELLIGENCE_DATABASE_URL",
            defaults.portfolio_intelligence_database_url,
            env_file_values,
        ),
        decision_engine_database_url=_read(
            f"{_ENV_PREFIX}DECISION_ENGINE_DATABASE_URL",
            defaults.decision_engine_database_url,
            env_file_values,
        ),
        analytics_database_url=_read(
            f"{_ENV_PREFIX}ANALYTICS_DATABASE_URL",
            defaults.analytics_database_url,
            env_file_values,
        ),
        operator_database_url=_read(
            f"{_ENV_PREFIX}OPERATOR_DATABASE_URL",
            defaults.operator_database_url,
            env_file_values,
        ),
        research_runner_database_url=_read(
            f"{_ENV_PREFIX}RESEARCH_RUNNER_DATABASE_URL",
            defaults.research_runner_database_url,
            env_file_values,
        ),
    )
