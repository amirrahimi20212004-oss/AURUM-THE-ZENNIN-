"""Evidence grading and research prioritisation (the bounded research loop's scoring rules)."""
from __future__ import annotations

import math

from scipy.stats import norm

from .mechanisms import LEVELS


def grade(role: str, r: dict, flags: dict, mechanism_prespecified: bool, falsification_passed: bool,
          adjusted_p: float) -> str:
    """Map a result to an evidence level. Levels can only be earned in order; the data role caps the level."""
    if r.get("empty") or r.get("mean_net_cond", 0) <= 0:
        return "NOT_SUPPORTED"
    level = "OBSERVED_CORRELATION" if r["p_cond_gt0"] < 0.05 or r["p_diff_gt0"] < 0.05 else "NOT_SUPPORTED"
    if level == "NOT_SUPPORTED":
        return level
    if mechanism_prespecified:
        level = "PLAUSIBLE_MECHANISM"
    if level == "PLAUSIBLE_MECHANISM" and role in ("PRESPECIFIED", "DEV_CHRONO_CHECK", "INDEPENDENT_CONFIRMATION") \
            and flags.get("all") and falsification_passed and adjusted_p < 0.05:
        level = "SUPPORTED_MECHANISM_DEV"
    if level == "SUPPORTED_MECHANISM_DEV" and role == "INDEPENDENT_CONFIRMATION":
        level = "INDEPENDENTLY_VALIDATED"
    if role in ("EXPLORATORY", "DESCRIPTIVE"):            # exploration can never pass PLAUSIBLE_MECHANISM
        level = min(level, "PLAUSIBLE_MECHANISM", key=LEVELS.index)
    return level


def mde(sd: float, n_eff: float, alpha_one_sided: float, power: float = 0.8) -> float:
    """Smallest true mean detectable with the given power."""
    return (norm.isf(alpha_one_sided) + norm.isf(1 - power)) * sd / math.sqrt(max(n_eff, 1))


def futile(sd: float, n_eff: float, m_family: int, plausible_effect: float, alpha: float = 0.05, power: float = 0.5) -> bool:
    """A slice is futile for a family when, after Bonferroni over all its tests, even a plausible effect would be
    detected less than half the time. Then only new data reopens it."""
    return mde(sd, n_eff, alpha / max(m_family, 1), power) > plausible_effect


def priority(info_gain: float, economic_relevance: float, prior_evidence: float, data_available: float, power: float,
             independence: float, cost_usd: float) -> float:
    """Each input in [0, 1] except cost. Zero independence or zero power gives zero priority for confirmation work."""
    return info_gain * economic_relevance * (0.5 + 0.5 * prior_evidence) * data_available * power * independence / (1.0 + cost_usd)
