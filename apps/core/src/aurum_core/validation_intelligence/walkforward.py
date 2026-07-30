"""Walk-Forward Validation (`docs/75` §6, ADR-0059).

Every computation is reused directly from `research.validation_science
.scientific_tests` (Milestone 51), which itself reuses
`research.walkforward.generate_walk_forward_windows` for genuine,
structurally leak-proof window generation (`train_end == test_start` by
construction). Nothing here recomputes a window boundary or an
out-of-sample metric a second time.

Cross-validation is included in this module rather than a separate one:
conceptually it is the same family of question -- "does performance
generalise beyond the exact sample it was measured on" -- just split by
fold rather than by time, and `validation_evidence_engine.interfaces
.CrossValidator` groups it with `WalkForwardValidator` for the identical
reason.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.scientific_tests import (
    CrossValidationResult,
    RollingWindowResult,
    WalkForwardConsistencyResult,
    run_cross_validation,
    run_rolling_window_validation,
    run_walk_forward_optimisation,
)
from aurum_core.research.validation_science.scoring import (
    compute_out_of_sample_performance,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class WalkForwardValidationResult:
    """`docs/75` §6. In-sample versus out-of-sample performance, rolling
    windows, walk-forward window structure, and the cross-validation
    fold consistency check, together."""

    walk_forward: WalkForwardConsistencyResult
    rolling_window: RollingWindowResult
    cross_validation: CrossValidationResult
    out_of_sample_performance: Decimal
    in_sample_count: int
    out_of_sample_count: int


def run_walk_forward_validation(
    evidence: ValidationEvidenceInput,
    *,
    start: datetime,
    end: datetime,
    train_span: timedelta,
    test_span: timedelta,
    rolling_window_size: int,
    fold_count: int,
    target_sharpe_ratio: Decimal = Decimal("1.0"),
) -> WalkForwardValidationResult:
    """`docs/75` §6. `rolling_window_size`/`fold_count` are explicit,
    caller-supplied parameters -- picking one automatically from the
    sample size would be a guess, and the milestone's Determinism
    section prohibits guessing."""
    walk_forward = run_walk_forward_optimisation(
        start=start, end=end, train_span=train_span, test_span=test_span
    )
    rolling_window = run_rolling_window_validation(
        evidence.in_sample_returns, window_size=rolling_window_size
    )
    cross_validation = run_cross_validation(
        evidence.in_sample_returns, fold_count=fold_count
    )
    out_of_sample_performance = compute_out_of_sample_performance(
        evidence, target_sharpe_ratio=target_sharpe_ratio
    )
    return WalkForwardValidationResult(
        walk_forward=walk_forward,
        rolling_window=rolling_window,
        cross_validation=cross_validation,
        out_of_sample_performance=out_of_sample_performance,
        in_sample_count=len(evidence.in_sample_returns),
        out_of_sample_count=len(evidence.out_of_sample_returns),
    )
