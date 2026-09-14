"""Did the producer beat its baseline, and is the margin real?

`knowledge.build_entry` measures lift in hit rate. That is the right
question for a directional call and the wrong one for a distribution: a
producer can be right more often while being badly calibrated, and a
producer can be better calibrated while being right no more often. The
quantity that answers "is this forecast better" for a full distribution is
a **proper scoring rule**, and the quantity that answers "better than what"
is that rule evaluated on the **same windows** for the producer and for its
declared baseline.

**Why the comparison is paired.** Some weeks are easy to forecast and some
are impossible, and an unpaired comparison of two mean losses is mostly
measuring which weeks each producer happened to cover. Pairing on the
resolution key removes the shared difficulty and tests the only thing at
issue: on the occasions when both spoke, was one better than the other.
This is also why `compare_skill` refuses unmatched input rather than
quietly taking the intersection — an intersection silently changes the
question being asked.

**Why the effective sample is smaller than the count.** Overlapping
windows share data. The correction is the same one `knowledge` applies and
for the same reason: treating `h`-day forecasts emitted daily as `n`
independent observations inflates significance by roughly `sqrt(h)`.

Nothing here decides anything. It reports a margin, an effective sample
and a z, and `beats_baseline` is the conjunction the platform's own rule
demands — a positive margin **and** significance — never a judgement about
whether the producer is worth trading.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

MIN_PAIRS_FOR_SKILL = 30
"""[RESEARCH DEFAULT — UNVALIDATED] Below this many paired windows the
comparison is `INSUFFICIENT` whatever the margin looks like. Same
discipline as `knowledge.MIN_SAMPLE_FOR_STATUS`."""

SKILL_SIGNIFICANCE_Z = Decimal("1.96")
"""Two-sided 0.05 on the paired mean difference. Deliberately the same
threshold as `knowledge.SIGNIFICANCE_Z`: a platform with two different
significance bars would eventually quote whichever one passed."""

SkillVerdict = Literal["INSUFFICIENT", "NO_SKILL", "SKILL"]


@dataclass(frozen=True, slots=True)
class LossPair:
    """One window on which both the producer and its baseline were scored.

    `loss` is any proper scoring rule, lower-is-better, and the *same* rule
    must be used for both sides — log loss against Brier would compare two
    different questions.
    """

    resolution_key: str
    producer_loss: Decimal
    baseline_loss: Decimal


@dataclass(frozen=True, slots=True)
class SkillComparison:
    """What the record says about one producer against one baseline."""

    producer: str
    baseline_id: str
    instrument: str
    horizon: str
    metric: str
    n: int
    effective_n: int
    mean_producer_loss: Decimal
    mean_baseline_loss: Decimal
    mean_delta: Decimal
    """`baseline - producer`. **Positive means the producer is better**,
    because the losses are lower-is-better and this is the improvement."""

    delta_std_error: Decimal
    skill_z: Decimal
    skill_score: Decimal
    """`1 - producer/baseline`. The conventional skill score: 0 is no
    better than the baseline, 1 is perfect, negative is worse."""

    beats_baseline: bool
    """`mean_delta > 0` **and** `|z| >= SKILL_SIGNIFICANCE_Z`. The
    conjunction, not either half — the platform's rule is that a producer
    must beat its baseline *and* survive significance, and a field that
    reported only the first would be read as if it meant both."""

    verdict: SkillVerdict


class SkillError(ValueError):
    """Raised when a comparison is not well posed."""


def _mean(values: list[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / Decimal(len(values))


def compare_skill(
    pairs: list[LossPair],
    *,
    producer: str,
    baseline_id: str,
    instrument: str,
    horizon: str,
    metric: str,
    overlap: int = 1,
) -> SkillComparison:
    """Paired comparison of a producer against its declared baseline.

    `overlap` is how many consecutive forecasts share data — for an
    `h`-period horizon emitted every period, it is `h`. It defaults to 1,
    the independent case, and **should almost never be left there**.
    """
    if producer == baseline_id:
        raise SkillError(
            f"{producer!r} cannot be compared against itself; a producer that is "
            "its own baseline has nothing to prove and would always score zero skill"
        )
    if overlap < 1:
        raise SkillError("overlap must be at least 1")
    if not pairs:
        raise SkillError("cannot compare skill with no paired windows")
    keys = [p.resolution_key for p in pairs]
    if len(set(keys)) != len(keys):
        raise SkillError(
            "resolution keys are not unique; the same window appears twice and "
            "would be counted as independent evidence"
        )

    n = len(pairs)
    deltas = [p.baseline_loss - p.producer_loss for p in pairs]
    mean_delta = _mean(deltas)
    mean_producer = _mean([p.producer_loss for p in pairs])
    mean_baseline = _mean([p.baseline_loss for p in pairs])

    effective = max(1, n // overlap)
    if n > 1:
        variance = sum(((d - mean_delta) ** 2 for d in deltas), Decimal(0)) / Decimal(
            n - 1
        )
    else:
        variance = Decimal(0)
    std_error = (
        Decimal(str(math.sqrt(float(variance) / effective)))
        if variance > 0 and effective > 0
        else Decimal(0)
    )
    skill_z = mean_delta / std_error if std_error > 0 else Decimal(0)
    skill_score = (
        Decimal(1) - mean_producer / mean_baseline if mean_baseline > 0 else Decimal(0)
    )

    beats = mean_delta > 0 and abs(skill_z) >= SKILL_SIGNIFICANCE_Z
    verdict: SkillVerdict
    if n < MIN_PAIRS_FOR_SKILL:
        verdict = "INSUFFICIENT"
    elif beats:
        verdict = "SKILL"
    else:
        verdict = "NO_SKILL"

    return SkillComparison(
        producer=producer,
        baseline_id=baseline_id,
        instrument=instrument,
        horizon=horizon,
        metric=metric,
        n=n,
        effective_n=effective,
        mean_producer_loss=mean_producer,
        mean_baseline_loss=mean_baseline,
        mean_delta=mean_delta,
        delta_std_error=std_error,
        skill_z=skill_z,
        skill_score=skill_score,
        beats_baseline=beats,
        verdict=verdict,
    )


def rank_by_skill(comparisons: list[SkillComparison]) -> tuple[SkillComparison, ...]:
    """Most skilful first, on `skill_z` then effective sample.

    **Ranked on the z, not the skill score.** A large skill score on a
    handful of independent windows is the same coin-landed-twice the
    knowledge registry was already caught reporting.
    """
    return tuple(
        sorted(comparisons, key=lambda c: (-c.skill_z, -c.effective_n, c.producer))
    )
