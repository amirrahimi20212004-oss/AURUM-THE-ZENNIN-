"""The JSON renderer for `EvidenceDashboard` (task requirement 5).
Walks `EvidenceDashboard` directly, same information content as
`render_markdown.render_dashboard_markdown` -- the two renderers are
equivalent by construction because both read only the one dataclass,
never a database or each other.
"""

import json
from typing import Any

from aurum_core.research_runner.dashboard import EvidenceDashboard


def dashboard_to_json_object(dashboard: EvidenceDashboard) -> dict[str, Any]:
    return {
        "generated_at": dashboard.generated_at.isoformat(),
        "instrument_health": [
            {
                "instrument": h.instrument,
                "timeframe": h.timeframe,
                "as_of": h.as_of.isoformat(),
                "integrity_state": h.integrity_state,
                "certification_status": h.certification_status,
                "feature_engine_version": h.feature_engine_version,
                "regime_engine_version": h.regime_engine_version,
                "regime_taxonomy_version": h.regime_taxonomy_version,
                "evaluation_count": h.evaluation_count,
                "regime_frequency": h.regime_frequency,
                "insufficient_data_fraction": h.insufficient_data_fraction,
                "marginal_fraction": h.marginal_fraction,
            }
            for h in dashboard.instrument_health
        ],
        "campaigns": [
            {
                "campaign_id": c.campaign_id,
                "latest_run_id": c.latest_run_id,
                "latest_outcome": c.latest_outcome,
                "latest_as_of": c.latest_as_of.isoformat() if c.latest_as_of else None,
            }
            for c in dashboard.campaigns
        ],
        "outstanding_blockers": list(dashboard.outstanding_blockers),
        "pending_validation": list(dashboard.pending_validation),
        "insufficient_evidence_warnings": list(
            dashboard.insufficient_evidence_warnings
        ),
    }


def render_dashboard_json(dashboard: EvidenceDashboard) -> str:
    return (
        json.dumps(dashboard_to_json_object(dashboard), indent=2, sort_keys=True) + "\n"
    )
