"""Historical comparison (task requirement 4: "automatically compare
today's report against the previous report... highlight confidence
changes, regime frequency changes, threshold status, newly available
evidence, regression warnings"). Mirrors `operator.daily_planning.
comparison.compare_daily_plans` exactly: reads the immediately
preceding *persisted* evidence row for the same `campaign_id` via a
direct, bounded query -- never a live recomputation -- and diffs the
two.
"""

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select

from aurum_core.research_runner.db import session_scope
from aurum_core.research_runner.models import ResearchEvidenceRow, ResearchRunRow


@dataclass(frozen=True, slots=True, kw_only=True)
class RegimeFrequencyChange:
    regime: str
    previous_count: int | None
    """`None` when this regime label appears in the new run's frequency
    distribution but was entirely absent from the previous one --
    "newly observed," not "went from 0 to N.\""""
    new_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchRunComparison:
    campaign_id: str
    previous_run_id: str | None
    new_run_id: str
    previous_evidence_id: str | None
    new_evidence_id: str
    evaluation_count_delta: int | None
    """`None` when there is no previous evidence row to diff against."""
    insufficient_data_fraction_delta: Decimal | None
    marginal_fraction_delta: Decimal | None
    regime_frequency_changes: tuple[RegimeFrequencyChange, ...]
    """Every regime label whose count changed, plus every label newly
    observed -- omits labels whose count is identical to the previous
    run (task requirement 4's "regime frequency changes," not a full
    restatement of both distributions)."""
    newly_available_regimes: tuple[str, ...]
    """Regime labels present in the new run's evidence that never
    appeared in the previous run -- task requirement 4's "newly
    available evidence," read literally as "evidence about a regime we
    had none of before," not a claim about a threshold changing."""
    regression_warnings: tuple[str, ...]
    """Plain-text warnings for a run whose own outcome or evaluation
    depth got *worse* than its predecessor -- e.g. the previous run
    completed but this one failed, or fewer evaluations were possible
    this time. Never a recommendation to act, only an observation
    (matches `research.regime_validation`'s own "descriptive, not a
    verdict" discipline)."""
    narrative: str


def _get_previous_evidence(
    *, campaign_id: str, before_run_id: str
) -> ResearchEvidenceRow | None:
    """The evidence row immediately preceding `before_run_id`'s own run,
    for the same campaign -- a direct, bounded query (`ORDER BY
    created_at DESC LIMIT 1`), never a full-history scan."""
    with session_scope() as session:
        current = session.execute(
            select(ResearchEvidenceRow.created_at).where(
                ResearchEvidenceRow.run_id == before_run_id
            )
        ).scalar_one_or_none()
        if current is None:
            return None
        return session.execute(
            select(ResearchEvidenceRow)
            .where(
                ResearchEvidenceRow.campaign_id == campaign_id,
                ResearchEvidenceRow.created_at < current,
            )
            .order_by(ResearchEvidenceRow.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()


def _get_evidence_for_run(run_id: str) -> ResearchEvidenceRow | None:
    with session_scope() as session:
        return session.execute(
            select(ResearchEvidenceRow).where(ResearchEvidenceRow.run_id == run_id)
        ).scalar_one_or_none()


def _decimal_or_none(value: str | None) -> Decimal | None:
    return Decimal(value) if value is not None else None


def _narrative(
    *,
    previous_evidence: ResearchEvidenceRow | None,
    frequency_changes: tuple[RegimeFrequencyChange, ...],
    newly_available: tuple[str, ...],
    regressions: tuple[str, ...],
) -> str:
    if previous_evidence is None:
        return (
            "No prior evidence exists for this campaign to compare against; "
            "this is the first recorded run."
        )
    parts: list[str] = []
    if regressions:
        parts.append("; ".join(regressions))
    if newly_available:
        parts.append(f"newly observed regime(s): {', '.join(newly_available)}")
    if frequency_changes:
        parts.append(f"{len(frequency_changes)} regime frequency count(s) changed")
    if not parts:
        return "No material change from the previous run for this campaign."
    return "; ".join(parts) + "."


def compare_research_runs(new_run_id: str) -> ResearchRunComparison:
    """Compares `new_run_id`'s own evidence against the immediately
    preceding evidence row for the same campaign. If no prior evidence
    exists, every field the comparison would otherwise diff is reported
    as absent/`None` -- the same "first observation, nothing to compare"
    shape `compare_daily_plans` uses when no prior plan exists."""
    with session_scope() as session:
        new_run = session.get(ResearchRunRow, new_run_id)
    if new_run is None:
        raise LookupError(f"no research run {new_run_id!r}")

    new_evidence = _get_evidence_for_run(new_run_id)
    campaign_id = new_run.campaign_id

    previous_evidence = (
        _get_previous_evidence(campaign_id=campaign_id, before_run_id=new_run_id)
        if new_evidence is not None
        else None
    )
    previous_run: ResearchRunRow | None = None
    if previous_evidence is not None:
        with session_scope() as session:
            previous_run = session.get(ResearchRunRow, previous_evidence.run_id)

    regime_frequency_changes: tuple[RegimeFrequencyChange, ...] = ()
    newly_available_regimes: tuple[str, ...] = ()
    evaluation_count_delta: int | None = None
    insufficient_delta: Decimal | None = None
    marginal_delta: Decimal | None = None
    regressions: list[str] = []

    if new_evidence is not None and previous_evidence is not None:
        new_freq: dict[str, int] = dict(
            new_evidence.confidence_summary.get("regime_frequency", {})
        )
        previous_freq: dict[str, int] = dict(
            previous_evidence.confidence_summary.get("regime_frequency", {})
        )
        changes = []
        for regime, new_count in sorted(new_freq.items()):
            previous_count = previous_freq.get(regime)
            if previous_count != new_count:
                changes.append(
                    RegimeFrequencyChange(
                        regime=regime,
                        previous_count=previous_count,
                        new_count=new_count,
                    )
                )
        regime_frequency_changes = tuple(changes)
        newly_available_regimes = tuple(sorted(set(new_freq) - set(previous_freq)))

        new_eval_count = new_evidence.confidence_summary.get("evaluation_count")
        previous_eval_count = previous_evidence.confidence_summary.get(
            "evaluation_count"
        )
        if isinstance(new_eval_count, int) and isinstance(previous_eval_count, int):
            evaluation_count_delta = new_eval_count - previous_eval_count
            if evaluation_count_delta < 0:
                regressions.append(
                    f"evaluation_count dropped from {previous_eval_count} to {new_eval_count}"
                )

        insufficient_delta = _decimal_or_none(
            new_evidence.confidence_summary.get("insufficient_data_fraction")
        )
        previous_insufficient = _decimal_or_none(
            previous_evidence.confidence_summary.get("insufficient_data_fraction")
        )
        if insufficient_delta is not None and previous_insufficient is not None:
            insufficient_delta = insufficient_delta - previous_insufficient

        marginal_delta = _decimal_or_none(
            new_evidence.confidence_summary.get("marginal_fraction")
        )
        previous_marginal = _decimal_or_none(
            previous_evidence.confidence_summary.get("marginal_fraction")
        )
        if marginal_delta is not None and previous_marginal is not None:
            marginal_delta = marginal_delta - previous_marginal

    if (
        previous_run is not None
        and previous_run.outcome == "completed"
        and new_run.outcome != "completed"
    ):
        regressions.append(
            f"previous run completed but this run's outcome is {new_run.outcome!r}"
            + (f" (failed at {new_run.failed_stage!r})" if new_run.failed_stage else "")
        )

    return ResearchRunComparison(
        campaign_id=campaign_id,
        previous_run_id=previous_run.run_id if previous_run is not None else None,
        new_run_id=new_run_id,
        previous_evidence_id=(
            previous_evidence.evidence_id if previous_evidence is not None else None
        ),
        new_evidence_id=new_evidence.evidence_id if new_evidence is not None else "",
        evaluation_count_delta=evaluation_count_delta,
        insufficient_data_fraction_delta=insufficient_delta,
        marginal_fraction_delta=marginal_delta,
        regime_frequency_changes=regime_frequency_changes,
        newly_available_regimes=newly_available_regimes,
        regression_warnings=tuple(regressions),
        narrative=_narrative(
            previous_evidence=previous_evidence,
            frequency_changes=regime_frequency_changes,
            newly_available=newly_available_regimes,
            regressions=tuple(regressions),
        ),
    )
