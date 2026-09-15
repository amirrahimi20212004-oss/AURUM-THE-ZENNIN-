"""Ranking features by what they earned, and attributing credit exactly.

`FeatureReliability` is assembled here from measurements taken elsewhere:
the paired loss comparison comes from `forecast.skill`, the multiplicity
correction from `causal_discovery`, the information terms from
`information_value`. This module adds the aggregation, the stability
measure, and the Shapley attribution.

**Shapley is computed exactly, or refused.** The usual approximations
(sampling coalitions, or the additive surrogate most libraries ship) put a
sampling error on top of an estimate whose sign is the whole question. With
a handful of features the exact computation over all `2^n` coalitions is
cheap and deterministic, so it is done properly and `MAX_SHAPLEY_FEATURES`
refuses the case where it is not.
"""

from __future__ import annotations

from decimal import Decimal
from itertools import combinations

from aurum_core.feature.governance import evaluate
from aurum_core.feature.models import (
    FeatureError,
    FeatureReliability,
    FeatureStatus,
    Recoverability,
)

MAX_SHAPLEY_FEATURES = 12
"""`2^12` coalitions is 4,096 evaluations — cheap. Beyond it the exact
computation stops being cheap, and this module refuses rather than
silently switching to an approximation whose error nobody tracks."""


def _factorial(n: int) -> int:
    out = 1
    for i in range(2, n + 1):
        out *= i
    return out


def shapley_values(
    feature_ids: list[str], value_of: dict[frozenset[str], Decimal]
) -> dict[str, Decimal]:
    """Exact Shapley values over a set of features.

    `value_of` maps every coalition to its value — in practice the log-loss
    reduction a model achieves with exactly that subset available. Every
    one of the `2^n` coalitions must be present: a missing coalition would
    be silently treated as zero, which biases the attribution toward
    whichever features happen to appear in the coalitions that were
    supplied.
    """
    n = len(feature_ids)
    if n == 0:
        raise FeatureError("cannot attribute value among no features")
    if n > MAX_SHAPLEY_FEATURES:
        raise FeatureError(
            f"{n} features needs 2^{n} coalition evaluations; exact Shapley is "
            f"refused above {MAX_SHAPLEY_FEATURES} rather than approximated, "
            "because a sampling error on top of an estimate whose sign is the "
            "question is worse than no answer"
        )
    unique = sorted(set(feature_ids))
    if len(unique) != n:
        raise FeatureError("feature_ids contains duplicates")
    for size in range(n + 1):
        for subset in combinations(unique, size):
            if frozenset(subset) not in value_of:
                raise FeatureError(
                    f"coalition {sorted(subset)} has no value; every one of the "
                    f"{2**n} coalitions must be supplied"
                )
    out: dict[str, Decimal] = {}
    n_fact = _factorial(n)
    for feature in unique:
        others = [f for f in unique if f != feature]
        total = Decimal(0)
        for size in range(len(others) + 1):
            weight = Decimal(_factorial(size) * _factorial(n - size - 1)) / Decimal(
                n_fact
            )
            for subset in combinations(others, size):
                without = value_of[frozenset(subset)]
                with_it = value_of[frozenset((*subset, feature))]
                total += weight * (with_it - without)
        out[feature] = total
    return out


def sign_stability(group_deltas: dict[str, Decimal]) -> Decimal:
    """Fraction of independent groups whose effect shares the aggregate's sign.

    Groups are instruments. A feature that helps on one and hurts on twelve
    has an aggregate and no effect, and M105 has already been caught once by
    a single cell carrying a combined statistic.
    """
    if not group_deltas:
        raise FeatureError("stability needs at least one group")
    total = sum(group_deltas.values(), Decimal(0))
    if total == 0:
        return Decimal(0)
    agreeing = sum(
        1 for v in group_deltas.values() if (v > 0) == (total > 0) and v != 0
    )
    return Decimal(agreeing) / Decimal(len(group_deltas))


def build_reliability(
    *,
    feature_id: str,
    forecasts_using: int,
    resolved: int,
    group_deltas: dict[str, Decimal],
    delta_log_loss: Decimal,
    delta_brier: Decimal,
    delta_calibration: Decimal,
    delta_ev_bps: Decimal,
    skill_z: Decimal,
    empirical_p: Decimal | None,
    family_size: int,
    family_alpha: Decimal,
    effective_sample: int,
    information_gain: Decimal,
    recoverability: Recoverability,
    tested_out_of_sample: bool,
) -> FeatureReliability:
    """Assemble one feature's verdict from measurements taken elsewhere."""
    stability = sign_stability(group_deltas) if group_deltas else Decimal(0)
    gates = evaluate(
        feature_id=feature_id,
        tested_out_of_sample=tested_out_of_sample,
        delta_log_loss=delta_log_loss,
        empirical_p=empirical_p,
        family_alpha=family_alpha,
        stability=stability,
    )
    status: FeatureStatus
    if resolved == 0:
        status = "UNTESTED"
    elif recoverability == "SYNTHETIC":
        # M105 measured what price-derived information is worth. A synthetic
        # feature is not judged on its gates; it is refused before them.
        status = "DEAD"
    elif gates.is_active:
        status = "ACTIVE"
    elif set(gates.failed) == {"survives_multiplicity"}:
        status = "CANDIDATE"
    else:
        status = "DEAD"
    failures = tuple(gates.failed)
    if recoverability == "SYNTHETIC" and "recoverable_from_price" not in failures:
        failures = (*failures, "recoverable_from_price")
    return FeatureReliability(
        feature_id=feature_id,
        forecasts_using=forecasts_using,
        resolved=resolved,
        delta_log_loss=delta_log_loss,
        delta_brier=delta_brier,
        delta_calibration=delta_calibration,
        delta_ev_bps=delta_ev_bps,
        skill_z=skill_z,
        empirical_p=empirical_p,
        family_size=family_size,
        effective_sample=effective_sample,
        information_gain=information_gain,
        recoverability=recoverability,
        stability=stability,
        status=status,
        failures=failures,
    )


def rank_features(
    reliabilities: list[FeatureReliability],
) -> tuple[FeatureReliability, ...]:
    """Best evidence first: status, then empirical p, then effective sample.

    **Not ranked on delta log loss.** A large improvement on a thin
    effective sample is the same coin-landed-twice the knowledge registry
    and the census were both caught reporting.
    """
    order = {"ACTIVE": 0, "CANDIDATE": 1, "UNTESTED": 2, "DEAD": 3}
    return tuple(
        sorted(
            reliabilities,
            key=lambda r: (
                order[r.status],
                r.empirical_p if r.empirical_p is not None else Decimal(1),
                -r.effective_sample,
                r.feature_id,
            ),
        )
    )
