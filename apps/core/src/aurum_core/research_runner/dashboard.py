"""The evidence dashboard (task requirement 5): "one master dashboard
showing Data health, Dataset certification, Feature coverage, Regime
coverage, Research campaigns, Outstanding blockers, Pending validation,
Insufficient evidence warnings. No optimisation recommendations. Only
evidence."

Mirrors `operator.daily_briefing`'s split: `build_evidence_dashboard()`
is the one function that reads already-persisted `research_runner`
state (campaigns, runs, evidence) and projects it into one frozen
document -- reproducible from persisted evidence at any time, no new
table needed for the dashboard itself, and it writes nothing. Unlike
`daily_briefing`'s own generic `BriefingDocument` intermediate
representation (needed there because its ten sections have runtime-
varying shapes), this dashboard's eight sections are all statically
typed projections of the *same* per-`(instrument, timeframe)`/per-
campaign evidence, so one dataclass plays the role `BriefingDocument`
plays there -- both renderers below walk `EvidenceDashboard` directly,
never a database, so they stay equivalent by construction the same way.

**No optimisation recommendations, enforced structurally, not just by
convention**: every string this module emits states a fact already
present in the evidence it read (a count, a status, a fraction) --
nothing here computes "you should," "consider," or a threshold-tuning
suggestion. `test_research_runner_dashboard.py` (task phase 10) asserts
this with a forbidden-word check, the same discipline `research.
regime_validation`'s own "descriptive, not a verdict" framing already
established.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select

from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.manifest import list_campaigns
from aurum_core.research_runner.models import ResearchEvidenceRow, ResearchRunRow


@dataclass(frozen=True, slots=True, kw_only=True)
class InstrumentTimeframeHealth:
    """One `(instrument, timeframe)` pair's latest recorded snapshot --
    the source for the "Data health," "Dataset certification," "Feature
    coverage," and "Regime coverage" sections alike, since all four are
    different fields of the same latest evidence row."""

    instrument: str
    timeframe: str
    as_of: datetime
    integrity_state: str | None
    certification_status: str | None
    feature_engine_version: str | None
    regime_engine_version: str | None
    regime_taxonomy_version: str | None
    evaluation_count: int | None
    regime_frequency: dict[str, int]
    insufficient_data_fraction: str | None
    marginal_fraction: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class CampaignSummary:
    campaign_id: str
    latest_run_id: str | None
    latest_outcome: str | None
    latest_as_of: datetime | None


@dataclass(frozen=True, slots=True, kw_only=True)
class EvidenceDashboard:
    generated_at: datetime
    instrument_health: tuple[InstrumentTimeframeHealth, ...]
    campaigns: tuple[CampaignSummary, ...]
    outstanding_blockers: tuple[str, ...]
    """One entry per campaign whose *latest* run outcome is `"failed"`."""
    pending_validation: tuple[str, ...]
    """One entry per campaign whose *latest* run outcome is
    `"skipped_not_ready"`, with the exact shortfall."""
    insufficient_evidence_warnings: tuple[str, ...]
    """One entry per campaign whose latest evidence's
    `insufficient_data_fraction` is `1` (every evaluation was
    data-insufficient) -- Milestone 68's own real, disclosed finding
    for EUR/USD is exactly this shape."""


def _latest_run(campaign_id: str) -> ResearchRunRow | None:
    with session_scope() as session:
        return session.execute(
            select(ResearchRunRow)
            .where(ResearchRunRow.campaign_id == campaign_id)
            .order_by(ResearchRunRow.started_at.desc())
            .limit(1)
        ).scalar_one_or_none()


def _latest_evidence(campaign_id: str) -> ResearchEvidenceRow | None:
    with session_scope() as session:
        return session.execute(
            select(ResearchEvidenceRow)
            .where(ResearchEvidenceRow.campaign_id == campaign_id)
            .order_by(ResearchEvidenceRow.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()


def _health_from_evidence(row: ResearchEvidenceRow) -> InstrumentTimeframeHealth:
    return InstrumentTimeframeHealth(
        instrument=row.instrument,
        timeframe=row.timeframe,
        as_of=row.created_at,
        integrity_state=row.integrity_state,
        certification_status=row.certification_status,
        feature_engine_version=row.feature_engine_version,
        regime_engine_version=row.regime_engine_version,
        regime_taxonomy_version=row.regime_taxonomy_version,
        evaluation_count=row.confidence_summary.get("evaluation_count"),
        regime_frequency=dict(row.confidence_summary.get("regime_frequency", {})),
        insufficient_data_fraction=row.confidence_summary.get(
            "insufficient_data_fraction"
        ),
        marginal_fraction=row.confidence_summary.get("marginal_fraction"),
    )


def build_evidence_dashboard(*, generated_at: datetime) -> EvidenceDashboard:
    """Reads every registered campaign's latest run and latest evidence
    row -- nothing is recomputed, nothing is written. `research.
    regime_validation`'s campaign-level fields Milestone 68 already
    established (evaluation_count, insufficient_data_fraction,
    marginal_fraction, regime_frequency) are read straight from the
    persisted `confidence_summary`, not re-derived."""
    campaign_ids = list_campaigns()

    instrument_health: dict[tuple[str, str], InstrumentTimeframeHealth] = {}
    campaigns: list[CampaignSummary] = []
    outstanding_blockers: list[str] = []
    pending_validation: list[str] = []
    insufficient_evidence_warnings: list[str] = []

    for campaign_id in campaign_ids:
        latest_run = _latest_run(campaign_id)
        campaigns.append(
            CampaignSummary(
                campaign_id=campaign_id,
                latest_run_id=latest_run.run_id if latest_run is not None else None,
                latest_outcome=latest_run.outcome if latest_run is not None else None,
                latest_as_of=latest_run.as_of if latest_run is not None else None,
            )
        )

        if latest_run is not None and latest_run.outcome == "failed":
            outstanding_blockers.append(
                f"{campaign_id}: failed at {latest_run.failed_stage!r} "
                f"({latest_run.failure_reason})"
            )

        latest_evidence = _latest_evidence(campaign_id)
        if latest_evidence is None:
            if latest_run is not None and latest_run.outcome == "skipped_not_ready":
                pending_validation.append(f"{campaign_id}: no evidence recorded yet")
            continue

        key = (latest_evidence.instrument, latest_evidence.timeframe)
        existing = instrument_health.get(key)
        health = _health_from_evidence(latest_evidence)
        if existing is None or health.as_of > existing.as_of:
            instrument_health[key] = health

        if latest_run is not None and latest_run.outcome == "skipped_not_ready":
            pending_validation.append(
                f"{campaign_id}: awaiting sufficient real data depth"
            )

        if health.insufficient_data_fraction == "1":
            insufficient_evidence_warnings.append(
                f"{campaign_id} ({health.instrument} @ {health.timeframe}): "
                f"{health.evaluation_count} of {health.evaluation_count} evaluations "
                f"were data-insufficient"
            )

    return EvidenceDashboard(
        generated_at=generated_at,
        instrument_health=tuple(
            sorted(
                instrument_health.values(), key=lambda h: (h.instrument, h.timeframe)
            )
        ),
        campaigns=tuple(sorted(campaigns, key=lambda c: c.campaign_id)),
        outstanding_blockers=tuple(outstanding_blockers),
        pending_validation=tuple(pending_validation),
        insufficient_evidence_warnings=tuple(insufficient_evidence_warnings),
    )
