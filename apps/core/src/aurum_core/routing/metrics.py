"""Aggregating graded tasks into the three numbers the pilot exists for.

P606 named them and set their thresholds:

* **hallucination** -- `1 - precision`, and the go/no-go is per-task and
  binary: *any* fabricated path in the benchmark is a NO-GO, because a
  fabrication is not detected downstream and 66 items cannot bound its
  rate below ~4.5% anyway.
* **recall** -- omissions are tolerable to 38-74%, so this is reported but
  is not the binding constraint.
* **calibration** -- whether stated confidence tracks observed accuracy.
  This is the one that decides whether omissions are cheap or fatal, and
  P606 made its absence an independent NO-GO.

**Expected calibration error is computed locally rather than reused.** The
repository already scores calibration in `forecast.scoring`, but this
package is a leaf by contract: it must be runnable with no database, no
data feed and no research pipeline. The duplication is forced by that
boundary and is small enough to state rather than hide.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

from aurum_core.routing.models import (
    Arm,
    CalibrationBin,
    Grade,
    RunMetrics,
    WorkerReport,
)

DEFAULT_BINS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0001)
"""Bin edges for calibration. The last edge exceeds 1.0 so a perfectly
confident answer lands in the top bin rather than falling off the end."""


def calibration(
    grades: Sequence[Grade], edges: Sequence[float] = DEFAULT_BINS
) -> tuple[tuple[CalibrationBin, ...], float]:
    """Bin stated confidence against observed accuracy, and summarise.

    Accuracy per task is the exact-match indicator, not recall. A worker
    saying "I am 0.9 confident" is claiming the list is complete AND
    correct -- that is what the prompt asks for -- so partial credit would
    measure something the worker was not asked to predict.
    """
    bins: list[CalibrationBin] = []
    total = len(grades)
    error = 0.0
    for lower, upper in pairwise(edges):
        bucket = [g for g in grades if lower <= g.confidence < upper]
        if not bucket:
            continue
        mean_confidence = sum(g.confidence for g in bucket) / len(bucket)
        mean_accuracy = sum(1.0 for g in bucket if g.exact) / len(bucket)
        bins.append(
            CalibrationBin(
                lower=lower,
                upper=min(upper, 1.0),
                count=len(bucket),
                mean_confidence=mean_confidence,
                mean_accuracy=mean_accuracy,
            )
        )
        error += (len(bucket) / total) * abs(mean_confidence - mean_accuracy)
    return tuple(bins), error


def discrimination(grades: Sequence[Grade]) -> float | None:
    """Does higher stated confidence predict higher accuracy?

    **This, not calibration error, is P606's stated criterion**: "high
    confidence no more accurate than low". The two differ, and the
    difference matters. A worker can be uniformly overconfident -- bad
    calibration error -- while still ranking its own answers correctly,
    and it is the ranking the frontier model acts on. A worker that says
    0.9 on everything is useless even if 0.9 happens to be its average
    accuracy.

    Returns the accuracy of above-median-confidence answers minus that of
    the rest. **`None` when every answer carries the same confidence**,
    because discrimination is then undefined rather than zero -- a
    distinction the go/no-go rule has to see.
    """
    distinct = sorted({g.confidence for g in grades})
    if len(distinct) < 2:
        return None

    # Split on the median of the DISTINCT confidence values, not on the
    # median of the grades. Splitting on the grade median breaks whenever
    # the median value is also the minimum -- every grade then lands in
    # "high", "low" is empty, and a genuinely two-banded worker is
    # reported as having only one band.
    threshold = distinct[(len(distinct) - 1) // 2]
    high = [g for g in grades if g.confidence > threshold]
    low = [g for g in grades if g.confidence <= threshold]
    if not high or not low:
        return None
    high_accuracy = sum(1.0 for g in high if g.exact) / len(high)
    low_accuracy = sum(1.0 for g in low if g.exact) / len(low)
    return high_accuracy - low_accuracy


def summarise(
    grades: Sequence[Grade],
    reports: Sequence[WorkerReport],
    arm: Arm = "routed",
) -> RunMetrics:
    """Everything the pilot reports for one arm.

    `flagged_omission_share` is the fraction of omissions whose task also
    carried something in `unresolved`. It is the closest measurable proxy
    for "the frontier model would have known to look again", and P606
    identified it as what separates a 38% tolerance from a zero one.
    """
    if not grades:
        return RunMetrics(
            arm=arm,
            tasks=0,
            mean_recall=0.0,
            mean_precision=0.0,
            exact_matches=0,
            tasks_with_hallucination=0,
            total_hallucinations=0,
            total_omissions=0,
            flagged_omission_share=0.0,
            escalations=0,
        )

    flagged = {r.task_id for r in reports if r.unresolved}
    omissions_total = sum(len(g.omissions) for g in grades)
    omissions_flagged = sum(len(g.omissions) for g in grades if g.task_id in flagged)
    bins, error = calibration(grades)

    return RunMetrics(
        arm=arm,
        tasks=len(grades),
        mean_recall=sum(g.recall for g in grades) / len(grades),
        mean_precision=sum(g.precision for g in grades) / len(grades),
        exact_matches=sum(1 for g in grades if g.exact),
        tasks_with_hallucination=sum(1 for g in grades if g.hallucinated),
        total_hallucinations=sum(len(g.hallucinations) for g in grades),
        total_omissions=omissions_total,
        flagged_omission_share=(
            omissions_flagged / omissions_total if omissions_total else 1.0
        ),
        escalations=sum(1 for g in grades if g.escalated),
        calibration_bins=bins,
        expected_calibration_error=error,
        discrimination=discrimination(grades),
    )
