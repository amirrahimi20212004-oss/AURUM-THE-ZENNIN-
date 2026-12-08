"""Familywise error check for E1 sequential plan (no data). Two hypotheses (A1, A2), three looks t=0.2/0.5/1.0.
Bonferroni split alpha=0.0125 each, O'Brien-Fleming-form boundaries calibrated by simulation; FWER simulated for
correlations 0..1 between the two z processes, with and without (non-binding) futility, and with the fallback rule."""
import json
import math

import numpy as np

T = np.array([0.2, 0.499, 1.0])     # actual information fractions of the frozen session order
N = 1_000_000
rng = np.random.default_rng(2026)


def paths(n, rho):
    dt = np.diff(np.r_[0, T])
    a = rng.standard_normal((n, 3)); b = rng.standard_normal((n, 3))
    b = rho * a + math.sqrt(1 - rho ** 2) * b
    za = np.cumsum(a * np.sqrt(dt), 1) / np.sqrt(T)
    zb = np.cumsum(b * np.sqrt(dt), 1) / np.sqrt(T)
    return za, zb


def calibrate(alpha):
    za, _ = paths(N, 0.0)
    lo, hi = 1.5, 4.0
    for _ in range(45):
        c = (lo + hi) / 2
        a = (za >= c / np.sqrt(T)).any(1).mean()
        lo, hi = (c, hi) if a > alpha else (lo, c)
    return [hi / math.sqrt(t) for t in T]


out = {}
b_single = calibrate(0.025)
b_half = calibrate(0.0125)
out["bounds_alpha_0.025_single_hypothesis"] = [round(x, 3) for x in b_single]
out["bounds_alpha_0.0125_each_bonferroni"] = [round(x, 3) for x in b_half]
res = []
for rho in (0.0, 0.5, 0.8, 0.95, 1.0):
    za, zb = paths(N, rho)
    b = np.array(b_half)
    rej_a = (za >= b).any(1); rej_b = (zb >= b).any(1)
    fw_nofut = float((rej_a | rej_b).mean())
    # with non-binding futility: stop all if max(z_A1, z_A2) < 0 at look 1 or 2
    alive = np.ones(N, bool); rej = np.zeros(N, bool)
    for j in range(3):
        rej |= alive & ((za[:, j] >= b[j]) | (zb[:, j] >= b[j]))
        if j < 2:
            alive &= ~(np.maximum(za[:, j], zb[:, j]) < 0)
        alive &= ~rej
    # old plan: A1 at 0.025 bounds + A2 also at 0.025 bounds (no multiplicity control)
    bs = np.array(b_single)
    fw_old = float(((za >= bs).any(1) | (zb >= bs).any(1)).mean())
    res.append(dict(rho=rho, FWER_bonferroni_no_futility=round(fw_nofut, 4), FWER_bonferroni_with_futility=round(float(rej.mean()), 4),
                    FWER_if_both_tested_at_alpha_025=round(fw_old, 4)))
out["fwer"] = res
out["fallback_rule"] = ("If A1 prevalence (features only, before outcomes) is < 5% or > 95%, A1 is not tested; A2 keeps its "
                        "alpha = 0.0125 boundaries. The selection depends only on feature data, and dropping a hypothesis cannot "
                        "raise the Bonferroni bound, so FWER <= 0.025 holds under the global null.")
json.dump(out, open("fwer_check.json", "w"), indent=1)
print(json.dumps(out, indent=1))
