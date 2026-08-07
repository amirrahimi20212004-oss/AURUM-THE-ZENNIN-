"""research_runner -- Continuous Research Operating Infrastructure:
orchestrates the existing, already-approved research pipeline (import
market data -> integrity verification -> dataset certification ->
feature generation -> regime detection -> validation reports ->
research metrics -> persist reports/evidence) behind one reproducible
command, tracks every execution as durable, append-only evidence,
compares each run against its predecessor, and renders a descriptive
evidence dashboard. Owns schema `research_runner`. See README.md for
full status.

**This is orchestration infrastructure only.** It changes no strategy
logic, no feature calculation, no regime classification logic, and no
threshold (`RP-xx`/`FP-xx`) value -- every stage calls an existing,
unmodified primitive from `marketdata`/`intelligence`/`research`/
`registry`. No AI, no ML, no optimisation, no new statistical method
anywhere in this package.

Public interface -- import from here, not the submodules directly.
"""

from aurum_core.research_runner.comparison import (
    RegimeFrequencyChange,
    ResearchRunComparison,
    compare_research_runs,
)
from aurum_core.research_runner.dashboard import (
    CampaignSummary,
    EvidenceDashboard,
    InstrumentTimeframeHealth,
    build_evidence_dashboard,
)
from aurum_core.research_runner.evidence import persist_run_evidence
from aurum_core.research_runner.manifest import (
    DuplicateCampaignDefinitionError,
    ResearchCampaign,
    get_campaign,
    get_campaign_definition,
    list_campaign_versions,
    list_campaigns,
    register_campaign,
)
from aurum_core.research_runner.readiness import (
    ReadinessResult,
    check_warmup_readiness,
    required_warmup_candle_count,
)
from aurum_core.research_runner.render_json import (
    dashboard_to_json_object,
    render_dashboard_json,
)
from aurum_core.research_runner.render_markdown import render_dashboard_markdown
from aurum_core.research_runner.runner import (
    ALL_STAGES,
    CampaignNotFoundError,
    PipelineResult,
    ResearchRunnerStageError,
    ResearchRunOutcome,
    run_campaign,
)

__all__ = [
    "ALL_STAGES",
    "CampaignNotFoundError",
    "CampaignSummary",
    "DuplicateCampaignDefinitionError",
    "EvidenceDashboard",
    "InstrumentTimeframeHealth",
    "PipelineResult",
    "ReadinessResult",
    "RegimeFrequencyChange",
    "ResearchCampaign",
    "ResearchRunComparison",
    "ResearchRunOutcome",
    "ResearchRunnerStageError",
    "build_evidence_dashboard",
    "check_warmup_readiness",
    "compare_research_runs",
    "dashboard_to_json_object",
    "get_campaign",
    "get_campaign_definition",
    "list_campaign_versions",
    "list_campaigns",
    "persist_run_evidence",
    "register_campaign",
    "render_dashboard_json",
    "render_dashboard_markdown",
    "required_warmup_candle_count",
    "run_campaign",
]
