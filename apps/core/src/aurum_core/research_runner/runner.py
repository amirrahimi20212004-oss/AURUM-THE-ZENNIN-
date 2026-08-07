"""`run_campaign` -- the single-command ResearchRunner orchestrator
(task requirement 1). Runs the real, already-approved research
pipeline stage by stage:

    Import market data -> Integrity verification -> Dataset
    certification -> Feature generation -> Regime detection ->
    Validation reports -> Research metrics -> Persist reports/metadata

**Technical stage order note (disclosed, not silently reordered):**
dataset certification (`marketdata.dataset_certification.certify_dataset`,
called via `marketdata.dataset_vendor_lse.import_from_london_strategic_
edge`) operates on raw/normalised bars (L0/L1) and necessarily runs
*before* candles exist to build integrity checks over; integrity
verification (`marketdata.integrity.run_integrity_checks`) operates on
built candles (L2) and therefore runs after candle-building. This
module's stage order is Import+Certify -> Build candles -> Integrity ->
Feature -> Regime -> Validation report -> Research metrics -> Persist --
the same eight named stages the task lists, in the order the data
actually has to flow.

**Every stage calls an existing, unmodified primitive.** Nothing in
this module computes a feature, classifies a regime, or judges a
threshold -- it only sequences calls to `marketdata`/`intelligence`/
`research` and records what happened. No strategy runs here (there is
no clean, non-test-only way to enable one today -- see this module's
own README) -- "research metrics" therefore reports genuine, honest
zero-trade-activity for every run, not a fabricated result.

**Fail-closed discipline (task requirement 1).** Each stage either
succeeds or raises; nothing is caught and silently continued. The
top-level `try/except Exception` in `run_campaign` exists only to
record *which* stage failed and *why* before re-raising the original,
unmodified exception -- mirrors `research_scheduler.executor.run_job`'s
"record FAILED, then don't swallow" pattern exactly.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from aurum_core.common.clock import Clock, RealClock
from aurum_core.common.config import get_settings
from aurum_core.common.identifiers import new_id
from aurum_core.intelligence import (
    FEATURE_VECTOR_SCHEMA_VERSION,
    FeatureEngine,
    RegimeEngine,
    get_latest_regime_record,
    persist_regime_record,
)
from aurum_core.intelligence.snapshots import create_feature_regime_snapshot
from aurum_core.marketdata.candles import CURRENT_CANDLE_BUILD_VERSION, build_candles
from aurum_core.marketdata.dataset_certification import (
    DatasetCertificationReport,
    DatasetIdentityConflictError,
    DatasetNotPromotableError,
)
from aurum_core.marketdata.integrity import IntegrityReport, run_integrity_checks
from aurum_core.marketdata.market_view import build_market_view
from aurum_core.marketdata.normalisation import CURRENT_NORMALISATION_VERSION
from aurum_core.research.metrics import ResearchMetrics, compute_metrics
from aurum_core.research.regime_validation import (
    RegimeValidationReport,
    build_regime_validation_report,
)
from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.evidence import persist_run_evidence
from aurum_core.research_runner.import_bridge import import_and_certify_via_live_adapter
from aurum_core.research_runner.manifest import ResearchCampaign, get_campaign
from aurum_core.research_runner.models import ResearchRunEventRow, ResearchRunRow
from aurum_core.research_runner.readiness import ReadinessResult, check_warmup_readiness

STAGE_MANIFEST_VALIDATION = "manifest_validation"
STAGE_READINESS_CHECK = "readiness_check"
STAGE_IMPORT_CERTIFY = "import_certify"
STAGE_BUILD_CANDLES = "build_candles"
STAGE_INTEGRITY = "integrity_verification"
STAGE_FEATURE_REGIME = "feature_regime_generation"
STAGE_VALIDATION_REPORT = "validation_report"
STAGE_RESEARCH_METRICS = "research_metrics"
STAGE_PERSIST_EVIDENCE = "persist_evidence"

ALL_STAGES = (
    STAGE_MANIFEST_VALIDATION,
    STAGE_READINESS_CHECK,
    STAGE_IMPORT_CERTIFY,
    STAGE_BUILD_CANDLES,
    STAGE_INTEGRITY,
    STAGE_FEATURE_REGIME,
    STAGE_VALIDATION_REPORT,
    STAGE_RESEARCH_METRICS,
    STAGE_PERSIST_EVIDENCE,
)


class CampaignNotFoundError(LookupError):
    """Raised when `run_campaign` is asked to run a `campaign_id` that
    has never been registered (`research_runner.manifest.
    register_campaign`)."""


class ResearchRunnerStageError(RuntimeError):
    """Raised by a stage helper for an expected, named failure mode
    (dataset not promotable, integrity not verified, a malformed
    campaign manifest) -- distinct from an unexpected exception
    (a DB outage, a programming bug), which propagates with its own
    real type/traceback unchanged. Both are recorded identically by
    `run_campaign`'s own fail-closed bookkeeping; this type exists so
    callers can distinguish "the data genuinely isn't ready/certifiable"
    from "something broke.\" """


@dataclass(frozen=True, slots=True, kw_only=True)
class PipelineResult:
    """Everything one successful pipeline run over one campaign's
    declared instrument/timeframe/window produced -- in-memory only.
    Persisting this into `ResearchReportRow`/`ResearchEvidenceRow` is
    `evidence.py`'s job, kept separate so this module stays focused on
    orchestration, not storage shape."""

    instrument: str
    timeframe: str
    window_start: datetime
    window_end: datetime
    dataset_certification: DatasetCertificationReport
    integrity_report: IntegrityReport
    dataset_manifest_id: str
    evaluation_count: int
    regime_validation_report: RegimeValidationReport
    research_metrics: ResearchMetrics
    evidence_id: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchRunOutcome:
    run_id: str
    campaign_id: str
    campaign_definition_id: str
    as_of: datetime
    started_at: datetime
    finished_at: datetime
    outcome: str
    """`"completed"` or `"skipped_not_ready"` -- `"failed"` is never
    returned, it is always raised (see `run_campaign`'s own docstring)."""
    readiness: ReadinessResult
    pipeline_result: PipelineResult | None
    """`None` when `outcome == "skipped_not_ready"` -- no stage past
    the readiness gate ever ran."""


def _record_event(
    *, run_id: str, kind: str, payload: dict[str, Any], recorded_at: datetime
) -> None:
    with session_scope() as session:
        session.add(
            ResearchRunEventRow(
                run_id=run_id, kind=kind, payload=payload, recorded_at=recorded_at
            )
        )


def _require_campaign_input_keys(campaign: ResearchCampaign) -> None:
    required = (
        "instrument",
        "asset_class",
        "timeframe",
        "source_dataset_id",
        "source_revision",
    )
    missing = [key for key in required if key not in campaign.inputs]
    if missing:
        raise ResearchRunnerStageError(
            f"campaign {campaign.campaign_id!r} inputs missing required key(s): {missing}"
        )


def resolve_window(
    *, campaign: ResearchCampaign, as_of: datetime
) -> tuple[datetime, datetime]:
    """`required_datasets["window_days"]` (an integer number of days
    immediately preceding `as_of`) is the one window-shape convention
    this module supports -- deliberately the same fixed-lookback shape
    Milestones 65/68's own real-data windows already used, not a new
    windowing scheme. A campaign's manifest is expected to declare this
    key; its absence is a malformed-manifest error, not a silent
    default."""
    if as_of.tzinfo is None:
        raise ResearchRunnerStageError("as_of must be timezone-aware (UTC)")
    window_days = campaign.required_datasets.get("window_days")
    if not isinstance(window_days, int) or window_days <= 0:
        raise ResearchRunnerStageError(
            f"campaign {campaign.campaign_id!r} required_datasets.window_days "
            f"must be a positive integer, got {window_days!r}"
        )
    return as_of - timedelta(days=window_days), as_of


def _import_and_certify(
    *, campaign: ResearchCampaign, window_start: datetime, window_end: datetime
) -> DatasetCertificationReport:
    """Delegates to `import_bridge.import_and_certify_via_live_adapter`
    -- see that module's docstring for why this cannot be a direct call
    to `dataset_vendor_lse.import_from_london_strategic_edge` (that
    function certifies a dataset without ever persisting a candle for
    it; found via test-writing, not by inspection)."""
    api_key = get_settings().marketdata_lse_api_key
    if not api_key:
        raise ResearchRunnerStageError(
            "AURUM_MARKETDATA_LSE_API_KEY is not set -- cannot import real "
            "market data (research_runner never fabricates or substitutes "
            "synthetic data for a missing real vendor credential)"
        )
    inputs = campaign.inputs
    try:
        result = import_and_certify_via_live_adapter(
            api_key=api_key,
            canonical_instrument=inputs["instrument"],
            asset_class=inputs["asset_class"],
            timeframe=inputs["timeframe"],
            start=window_start,
            end=window_end,
            source_dataset_id=inputs["source_dataset_id"],
            source_revision=inputs["source_revision"],
        )
    except (DatasetIdentityConflictError, DatasetNotPromotableError) as exc:
        raise ResearchRunnerStageError(str(exc)) from exc
    return result.certification


def _verify_integrity(
    *, instrument: str, timeframe: str, window_start: datetime, window_end: datetime
) -> IntegrityReport:
    report = run_integrity_checks(
        instrument=instrument, timeframe=timeframe, start=window_start, end=window_end
    )
    if report.new_state != "verified":
        raise ResearchRunnerStageError(
            f"integrity state is {report.new_state!r}, not 'verified' "
            f"(reasons: {report.reasons})"
        )
    return report


def _generate_features_and_regimes(
    *,
    instrument: str,
    timeframe: str,
    window_start: datetime,
    window_end: datetime,
    created_by: str,
) -> tuple[str, int]:
    """Milestone 68's own finding, restated: there is no clean
    production entry point that reaches `FeatureEngine`/`RegimeEngine`
    today (`research.backtest.run_backtest`/`pipeline.UltronCoordinator`
    only get there via a test-only monkeypatch of a strategy-enablement
    hook). This drives the same three real, unmodified primitives
    directly -- once per verified candle in the window -- exactly the
    sequence `UltronCoordinator.handle_candle_closed` uses internally,
    minus the strategy/risk/trade layer research_runner does not need.
    """
    manifest_id = create_feature_regime_snapshot(
        instrument=instrument,
        timeframe=timeframe,
        start_time=window_start,
        end_time=window_end,
        candle_build_version=CURRENT_CANDLE_BUILD_VERSION,
        normalisation_version=CURRENT_NORMALISATION_VERSION,
        feature_vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
        holdout_start=None,
        created_by=created_by,
    )

    market_view = build_market_view(evaluation_time=window_end)
    served_candles = market_view.candles(
        instrument=instrument, timeframe=timeframe, start=window_start
    )

    engine = RegimeEngine()
    evaluation_count = 0
    for candle in served_candles:
        evaluation_time = candle.close_time
        feature_vector = FeatureEngine(
            instrument=instrument, timeframe=timeframe, evaluation_time=evaluation_time
        ).evaluate(dataset_versions=manifest_id)
        previous_regime_record = get_latest_regime_record(
            instrument=instrument, evaluation_time=evaluation_time
        )
        regime_record = engine.classify(
            feature_vector=feature_vector, previous_regime_record=previous_regime_record
        )
        persist_regime_record(record=regime_record, instrument=instrument)
        evaluation_count += 1

    return manifest_id, evaluation_count


def run_campaign(
    *, campaign_id: str, as_of: datetime, clock: Clock | None = None
) -> ResearchRunOutcome:
    """The one command task requirement 1 asks for. Raises the
    original, unmodified exception from whichever stage failed (after
    recording it) -- never returns a `"failed"` outcome object; a
    caller (the CLI) distinguishes success from failure by whether this
    raised, matching every fail-closed convention already used
    elsewhere in this codebase (`assert_not_holdout`, `assert_dataset_
    promotable_for_research`, etc. -- an assertion, not a status flag a
    caller could accidentally ignore)."""
    clock = clock or RealClock()
    campaign = get_campaign(campaign_id)
    if campaign is None:
        raise CampaignNotFoundError(f"no registered campaign {campaign_id!r}")

    run_id = new_id()
    started_at = clock.now()

    current_stage = STAGE_MANIFEST_VALIDATION
    try:
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        _require_campaign_input_keys(campaign)
        window_start, window_end = resolve_window(campaign=campaign, as_of=as_of)
        instrument = campaign.inputs["instrument"]
        timeframe = campaign.inputs["timeframe"]
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )

        current_stage = STAGE_READINESS_CHECK
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        readiness = check_warmup_readiness(
            instrument=instrument, timeframe=timeframe, window_start=window_start
        )
        if not readiness.ready:
            finished_at = clock.now()
            with session_scope() as session:
                session.add(
                    ResearchRunRow(
                        run_id=run_id,
                        campaign_id=campaign.campaign_id,
                        campaign_definition_id=campaign.campaign_definition_id,
                        as_of=as_of,
                        started_at=started_at,
                        finished_at=finished_at,
                        outcome="skipped_not_ready",
                        failed_stage=None,
                        failure_reason=None,
                    )
                )
            _record_event(
                run_id=run_id,
                kind="StageSkipped",
                payload={"stage": current_stage, "shortfall": readiness.shortfall},
                recorded_at=finished_at,
            )
            return ResearchRunOutcome(
                run_id=run_id,
                campaign_id=campaign.campaign_id,
                campaign_definition_id=campaign.campaign_definition_id,
                as_of=as_of,
                started_at=started_at,
                finished_at=finished_at,
                outcome="skipped_not_ready",
                readiness=readiness,
                pipeline_result=None,
            )
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={"stage": current_stage, "shortfall": readiness.shortfall},
            recorded_at=clock.now(),
        )

        current_stage = STAGE_IMPORT_CERTIFY
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        certification_report = _import_and_certify(
            campaign=campaign, window_start=window_start, window_end=window_end
        )
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={
                "stage": current_stage,
                "dataset_id": str(certification_report.dataset_id),
            },
            recorded_at=clock.now(),
        )

        current_stage = STAGE_BUILD_CANDLES
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        candle_summary = build_candles(
            instrument=instrument,
            source_resolution=timeframe,
            target_timeframe=timeframe,
            start=window_start,
            end=window_end,
        )
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={
                "stage": current_stage,
                "candles_built": candle_summary.candles_built,
            },
            recorded_at=clock.now(),
        )

        current_stage = STAGE_INTEGRITY
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        integrity_report = _verify_integrity(
            instrument=instrument,
            timeframe=timeframe,
            window_start=window_start,
            window_end=window_end,
        )
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={"stage": current_stage, "state": integrity_report.new_state},
            recorded_at=clock.now(),
        )

        current_stage = STAGE_FEATURE_REGIME
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        dataset_manifest_id, evaluation_count = _generate_features_and_regimes(
            instrument=instrument,
            timeframe=timeframe,
            window_start=window_start,
            window_end=window_end,
            created_by=f"research_runner:{campaign_id}",
        )
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={"stage": current_stage, "evaluation_count": evaluation_count},
            recorded_at=clock.now(),
        )

        current_stage = STAGE_VALIDATION_REPORT
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        regime_validation_report = build_regime_validation_report(
            instrument=instrument, window_start=window_start, window_end=window_end
        )
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )

        current_stage = STAGE_RESEARCH_METRICS
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        research_metrics = compute_metrics(trades=())
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )

        current_stage = STAGE_PERSIST_EVIDENCE
        _record_event(
            run_id=run_id,
            kind="StageStarted",
            payload={"stage": current_stage},
            recorded_at=clock.now(),
        )
        evidence_id = persist_run_evidence(
            run_id=run_id,
            campaign_id=campaign.campaign_id,
            instrument=instrument,
            timeframe=timeframe,
            dataset_certification=certification_report,
            dataset_manifest_id=dataset_manifest_id,
            integrity_state=integrity_report.new_state,
            regime_validation_report=regime_validation_report,
            research_metrics=research_metrics,
            created_at=clock.now(),
        )
        _record_event(
            run_id=run_id,
            kind="StageCompleted",
            payload={"stage": current_stage, "evidence_id": evidence_id},
            recorded_at=clock.now(),
        )
    except Exception as exc:
        finished_at = clock.now()
        with session_scope() as session:
            session.add(
                ResearchRunRow(
                    run_id=run_id,
                    campaign_id=campaign.campaign_id,
                    campaign_definition_id=campaign.campaign_definition_id,
                    as_of=as_of,
                    started_at=started_at,
                    finished_at=finished_at,
                    outcome="failed",
                    failed_stage=current_stage,
                    failure_reason=str(exc),
                )
            )
        _record_event(
            run_id=run_id,
            kind="StageFailed",
            payload={"stage": current_stage, "reason": str(exc)},
            recorded_at=finished_at,
        )
        raise

    finished_at = clock.now()
    with session_scope() as session:
        session.add(
            ResearchRunRow(
                run_id=run_id,
                campaign_id=campaign.campaign_id,
                campaign_definition_id=campaign.campaign_definition_id,
                as_of=as_of,
                started_at=started_at,
                finished_at=finished_at,
                outcome="completed",
                failed_stage=None,
                failure_reason=None,
            )
        )

    return ResearchRunOutcome(
        run_id=run_id,
        campaign_id=campaign.campaign_id,
        campaign_definition_id=campaign.campaign_definition_id,
        as_of=as_of,
        started_at=started_at,
        finished_at=finished_at,
        outcome="completed",
        readiness=readiness,
        pipeline_result=PipelineResult(
            instrument=instrument,
            timeframe=timeframe,
            window_start=window_start,
            window_end=window_end,
            dataset_certification=certification_report,
            integrity_report=integrity_report,
            dataset_manifest_id=dataset_manifest_id,
            evaluation_count=evaluation_count,
            regime_validation_report=regime_validation_report,
            research_metrics=research_metrics,
            evidence_id=evidence_id,
        ),
    )
