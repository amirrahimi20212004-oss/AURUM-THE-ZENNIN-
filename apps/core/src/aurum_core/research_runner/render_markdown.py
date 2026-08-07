"""The Markdown renderer for `EvidenceDashboard` (task requirement 5).
Walks `EvidenceDashboard` directly -- there is no separate database
read here, matching `operator.daily_briefing.render_markdown`'s own
"walks the document, never the database" discipline. Always ends with
exactly one trailing newline (the same byte-stable-output convention
`daily_briefing`'s renderers use).
"""

from aurum_core.research_runner.dashboard import EvidenceDashboard


def render_dashboard_markdown(dashboard: EvidenceDashboard) -> str:
    lines: list[str] = [
        "# Research Evidence Dashboard",
        "",
        f"Generated at: {dashboard.generated_at.isoformat()}",
        "",
        "## Data Health",
        "",
    ]
    if not dashboard.instrument_health:
        lines.append("No instrument/timeframe evidence recorded yet.")
    for health in dashboard.instrument_health:
        lines.append(f"### {health.instrument} @ {health.timeframe}")
        lines.append("")
        lines.append(f"- **Integrity state**: {health.integrity_state}")
        lines.append(f"- **As of**: {health.as_of.isoformat()}")
        lines.append("")

    lines.extend(["## Dataset Certification", ""])
    if not dashboard.instrument_health:
        lines.append("No certification evidence recorded yet.")
    for health in dashboard.instrument_health:
        lines.append(
            f"- **{health.instrument} @ {health.timeframe}**: "
            f"{health.certification_status}"
        )
    lines.append("")

    lines.extend(["## Feature Coverage", ""])
    if not dashboard.instrument_health:
        lines.append("No feature evidence recorded yet.")
    for health in dashboard.instrument_health:
        lines.append(
            f"- **{health.instrument} @ {health.timeframe}**: "
            f"feature_engine_version={health.feature_engine_version}"
        )
    lines.append("")

    lines.extend(["## Regime Coverage", ""])
    if not dashboard.instrument_health:
        lines.append("No regime evidence recorded yet.")
    for health in dashboard.instrument_health:
        lines.append(
            f"- **{health.instrument} @ {health.timeframe}**: "
            f"engine={health.regime_engine_version}, "
            f"taxonomy={health.regime_taxonomy_version}, "
            f"evaluations={health.evaluation_count}, "
            f"frequency={health.regime_frequency}, "
            f"insufficient_data_fraction={health.insufficient_data_fraction}, "
            f"marginal_fraction={health.marginal_fraction}"
        )
    lines.append("")

    lines.extend(["## Research Campaigns", ""])
    if not dashboard.campaigns:
        lines.append("No campaigns registered yet.")
    for campaign in dashboard.campaigns:
        lines.append(
            f"- **{campaign.campaign_id}**: latest_run={campaign.latest_run_id}, "
            f"outcome={campaign.latest_outcome}, as_of={campaign.latest_as_of}"
        )
    lines.append("")

    lines.extend(["## Outstanding Blockers", ""])
    if not dashboard.outstanding_blockers:
        lines.append("None.")
    for entry in dashboard.outstanding_blockers:
        lines.append(f"- {entry}")
    lines.append("")

    lines.extend(["## Pending Validation", ""])
    if not dashboard.pending_validation:
        lines.append("None.")
    for entry in dashboard.pending_validation:
        lines.append(f"- {entry}")
    lines.append("")

    lines.extend(["## Insufficient Evidence Warnings", ""])
    if not dashboard.insufficient_evidence_warnings:
        lines.append("None.")
    for entry in dashboard.insufficient_evidence_warnings:
        lines.append(f"- {entry}")

    return "\n".join(lines).rstrip("\n") + "\n"
