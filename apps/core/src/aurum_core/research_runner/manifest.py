"""The research campaign manifest (task requirement 2: "a manifest
describing every research campaign"). Mirrors `operator.daily_planning.
repository`'s "insert-only version row, `version` computed as latest+1,
never an update" pattern -- the one structural difference is that a
campaign's `version` is scoped *per `campaign_id`* (many independent
campaigns can exist), not a platform-wide singleton the way
`DailyPlanVersionRow` is.

A campaign definition is immutable once created: registering the same
`campaign_id` again with different fields inserts a new, higher
`version` row -- the old version is never mutated, so a campaign run
months ago remains reproducible against the exact manifest it actually
used (`ResearchRunRow.campaign_definition_id`).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.models import ResearchCampaignRow


class DuplicateCampaignDefinitionError(ValueError):
    """Raised when `register_campaign` is asked to create a
    `campaign_definition_id` that already exists -- a fact, never
    silently overwritten (docs/02 P-06)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchCampaign:
    campaign_definition_id: str
    campaign_id: str
    version: int
    name: str
    purpose: str
    inputs: dict[str, Any]
    outputs: dict[str, Any]
    assumptions: dict[str, Any]
    required_datasets: dict[str, Any]
    generated_reports: dict[str, Any]
    success_criteria: dict[str, Any]
    created_at: datetime
    created_by: str


def _get_latest_campaign_version_number(campaign_id: str) -> int:
    """Direct, single-row, bounded query (`ORDER BY version DESC LIMIT
    1`) -- applies the Milestone 52 "missing `.limit(1)` transfers/sorts
    the whole table just to discard all but one row" lesson from the
    start, same as `daily_planning.get_latest_daily_plan_version_number`."""
    with session_scope() as session:
        result = session.execute(
            select(ResearchCampaignRow.version)
            .where(ResearchCampaignRow.campaign_id == campaign_id)
            .order_by(ResearchCampaignRow.version.desc())
            .limit(1)
        ).first()
        return int(result[0]) if result is not None else 0


def register_campaign(
    *,
    campaign_id: str,
    name: str,
    purpose: str,
    inputs: dict[str, Any],
    outputs: dict[str, Any],
    assumptions: dict[str, Any],
    required_datasets: dict[str, Any],
    generated_reports: dict[str, Any],
    success_criteria: dict[str, Any],
    created_by: str,
    created_at: datetime,
) -> str:
    """Registers a new version of `campaign_id`'s manifest. Returns the
    fresh `campaign_definition_id` (PK) -- the value `ResearchRunRow.
    campaign_definition_id` should reference so a run's provenance is
    pinned to the exact manifest content it used, reproducible months
    later even if `campaign_id` is later registered again with
    different fields."""
    if not campaign_id.strip():
        raise ValueError("campaign_id must be a non-empty string")
    if not name.strip():
        raise ValueError("name must be a non-empty string")
    if not purpose.strip():
        raise ValueError("purpose must be a non-empty string")
    require_utc(created_at, field_name="created_at")

    campaign_definition_id = new_id()
    next_version = _get_latest_campaign_version_number(campaign_id) + 1
    with session_scope() as session:
        if session.get(ResearchCampaignRow, campaign_definition_id) is not None:
            raise DuplicateCampaignDefinitionError(
                f"campaign_definition_id {campaign_definition_id!r} already exists"
            )
        session.add(
            ResearchCampaignRow(
                campaign_definition_id=campaign_definition_id,
                campaign_id=campaign_id,
                version=next_version,
                name=name,
                purpose=purpose,
                inputs=inputs,
                outputs=outputs,
                assumptions=assumptions,
                required_datasets=required_datasets,
                generated_reports=generated_reports,
                success_criteria=success_criteria,
                created_at=created_at,
                created_by=created_by,
            )
        )
    return campaign_definition_id


def _row_to_campaign(row: ResearchCampaignRow) -> ResearchCampaign:
    return ResearchCampaign(
        campaign_definition_id=row.campaign_definition_id,
        campaign_id=row.campaign_id,
        version=row.version,
        name=row.name,
        purpose=row.purpose,
        inputs=dict(row.inputs),
        outputs=dict(row.outputs),
        assumptions=dict(row.assumptions),
        required_datasets=dict(row.required_datasets),
        generated_reports=dict(row.generated_reports),
        success_criteria=dict(row.success_criteria),
        created_at=row.created_at,
        created_by=row.created_by,
    )


def get_campaign(campaign_id: str) -> ResearchCampaign | None:
    """The latest registered version of `campaign_id`'s manifest --
    `None` if this `campaign_id` has never been registered."""
    with session_scope() as session:
        row = session.execute(
            select(ResearchCampaignRow)
            .where(ResearchCampaignRow.campaign_id == campaign_id)
            .order_by(ResearchCampaignRow.version.desc())
            .limit(1)
        ).scalar_one_or_none()
        return _row_to_campaign(row) if row is not None else None


def get_campaign_definition(campaign_definition_id: str) -> ResearchCampaign | None:
    """Point lookup by the immutable per-version id -- the exact
    manifest a specific `ResearchRunRow` actually used, regardless of
    whether a newer version has since been registered."""
    with session_scope() as session:
        row = session.get(ResearchCampaignRow, campaign_definition_id)
        return _row_to_campaign(row) if row is not None else None


def list_campaigns() -> tuple[str, ...]:
    """Every distinct `campaign_id` ever registered, alphabetical."""
    with session_scope() as session:
        rows = session.execute(select(ResearchCampaignRow.campaign_id).distinct()).all()
        return tuple(sorted(row[0] for row in rows))


def list_campaign_versions(campaign_id: str) -> tuple[ResearchCampaign, ...]:
    """Every version of `campaign_id`'s manifest ever registered,
    ascending -- the full reproducibility history requirement 2 asks
    for ("campaigns should be reproducible months later")."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchCampaignRow)
                .where(ResearchCampaignRow.campaign_id == campaign_id)
                .order_by(ResearchCampaignRow.version.asc())
            )
            .scalars()
            .all()
        )
        return tuple(_row_to_campaign(row) for row in rows)
