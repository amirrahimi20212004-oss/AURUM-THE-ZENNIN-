"""SUI-1 v1.2: generator-level derivation of the revised synthetic expectations (run BEFORE any v1.2 gate).

Independent of the engine, state, transitions and gate code: uses only the FROZEN generator (synth.minutes, unchanged)
or its exact bar-level law, and the frozen constants. Derivation seed 20261120 (never a gate seed; gates use 20261119).
Writes out_v12_derivations/derivations.json (write-once). Synthetic only; runs under the D1 isolation hook.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from sui1 import guards as G  # noqa: E402
from sui1 import synth as SY  # noqa: E402

OUT = HERE / "out_v12_derivations"
SEED = 20261120
THR_RHO, THR_F = 1.50, 2.0
N13 = 13


def bar_log_ranges(rng, v_value: float, n_sess: int, chunk: int = 2000) -> np.ndarray:
    """(n_sess, 13) ln(H/L) of 30-min bars from the frozen generator with v constant."""
    out = []
    left = n_sess
    while left:
        n = min(chunk, left)
        m = SY.minutes(rng, np.full((n, N13), v_value), np.zeros((n, N13)))
        h = m["h"].reshape(n, N13, 30).max(axis=2)
        lo = m["l"].reshape(n, N13, 30).min(axis=2)
        out.append(np.log(h / lo))
        left -= n
    return np.vstack(out)


def exceed_prob(R: np.ndarray, M: np.ndarray, above: bool) -> tuple[float, int, int]:
    """P(R / M >= 1.5) (above) or P(R / M < 1.5), averaged over the M distribution; per slot pooled.
    Returns (probability, count of exceedances in the pairing, number of pairs)."""
    tot, cnt = 0, 0
    for b in range(N13):
        r = np.sort(R[:, b])
        for mval in M[:, b]:
            k = np.searchsorted(r, THR_RHO * mval, side="left")       # r < 1.5 M
            cnt += (len(r) - k) if above else k
            tot += len(r)
    return cnt / tot, cnt, tot


def rule3_upper(cnt: int, n_eff: int) -> float:
    """One-sided 95% upper bound for a proportion (exact Clopper-Pearson via the beta quantile)."""
    from scipy.stats import beta
    return float(beta.ppf(0.95, cnt + 1, n_eff - cnt)) if cnt < n_eff else 1.0


def binom_allowance(n: int, p: float, alpha: float = 0.001) -> int:
    """Smallest c with P(Binomial(n, p) > c) <= alpha."""
    from scipy.stats import binom
    c = 0
    while binom.sf(c, n, p) > alpha:
        c += 1
    return c


def syn4_bar_level(rng, n_sim: int) -> dict:
    """Exact bar-level law of the frozen generator (rounding to 0.25 ignored; bar sd ~1.7e-3 vs tick 2.5e-5).
    r_b ~ N(mu_b, s_b^2), s_b = sigma*m_b*sqrt(30), mu_b = 1.5 s_b on bars 6-12. Baseline sd = sample sd (ddof 1) of
    20 null bar returns per slot. Logic: frozen prereg v1.1 §2.2-§2.4 for B->D re-implemented here independently."""
    s = SY.SIGMA * SY.SLOT_M * math.sqrt(30)
    base = rng.standard_normal((n_sim, 20, 9)) * s[:9]
    sd = base.std(axis=1, ddof=1)
    mu = np.zeros(9)
    mu[6:9] = 1.5 * s[6:9]
    r = rng.standard_normal((n_sim, 9)) * s[:9] + mu

    def D(k):
        return r[:, k - 5:k + 1].sum(1) / np.sqrt((sd[:, k - 5:k + 1] ** 2).sum(1))

    def F(k):
        return (r[:, k - 1] + r[:, k]) / np.sqrt(sd[:, k - 1] ** 2 + sd[:, k] ** 2)

    def lab(x):
        return np.where(x >= 2, 1, np.where(x <= -2, -1, 0))        # +1 up, -1 down, 0 not directional

    d5, d6, d7 = lab(D(5)), lab(D(6)), lab(D(7))
    conf6 = (d6 != 0) & (d6 == d5)
    conf7 = (d7 != 0) & (d7 == d6)
    f6, f7, f8 = (np.abs(F(k)) >= THR_F for k in (6, 7, 8))
    t1 = np.where(f6, 6, np.where(f7 & ~conf6, 7, np.where(f8 & ~(conf6 | conf7), 8, 0)))
    p = float((t1 > 0).mean())
    # known-sigma reference (no baseline noise, no source loss): P(max |F6,F7,F8| >= 2)
    sk = np.broadcast_to(s[:9], (n_sim, 9))
    Fk = [(r[:, k - 1] + r[:, k]) / np.sqrt(sk[:, k - 1] ** 2 + sk[:, k] ** 2) for k in (6, 7, 8)]
    p_known = float((np.max(np.abs(np.vstack(Fk)), axis=0) >= THR_F).mean())
    return dict(p_t1_in_6_8=p, se=math.sqrt(p * (1 - p) / n_sim), n_sim=n_sim, t1_share={k: float((t1 == k).mean()) for k in (6, 7, 8)},
                source_lost_before_trigger=float(((~f6) & conf6).mean() + ((~f6) & (~f7) & conf7 & ~conf6).mean()),
                p_known_sigma_no_source_loss=p_known,
                conservative_direction="ignores conditioning on a recent confirmed balanced state (which lowers early |D|), "
                                       "so source loss is over-, and p under-estimated")


def main():
    if OUT.exists():
        raise SystemExit("write-once")
    G.start_isolation()
    try:
        rng = np.random.default_rng(np.random.SeedSequence(SEED))
        R1 = bar_log_ranges(rng, 1.0, 40_000)                         # baseline sessions
        M = np.median(R1.reshape(2000, 20, N13), axis=1)              # 2,000 baseline medians per slot
        Rlow = bar_log_ranges(rng, 0.5, 100_000)
        R3 = bar_log_ranges(rng, 3.0, 20_000)
        R5 = bar_log_ranges(rng, 5.0, 20_000)
        q_low, c_low, n_low = exceed_prob(Rlow, M[:200], True)        # 200 medians x 100k bars x 13 slots
        n_eff_low = Rlow.shape[0] * N13                               # independent bars (conservative effective n)
        q_low_upper = rule3_upper(int(round(q_low * n_eff_low)), n_eff_low)
        p3_below, _, _ = exceed_prob(R3, M[:200], False)
        p5_below, _, _ = exceed_prob(R5, M[:200], False)
        syn4 = syn4_bar_level(rng, 2_000_000)
    finally:
        viol = G.stop_isolation()
    p3_bound = min(1.0, 12 * q_low_upper)                             # SYN-3: 12 low bars in the scenario session
    p7_bound = min(1.0, 11 * q_low_upper + 3 * q_low_upper)          # SYN-7: 11 low-bar triggers + S11 needs a low bar >= 1.5
    res = dict(seed=SEED, data_isolation_violations=viol,
               q_low=dict(definition="P(rho >= 1.5 | v = 0.5 bar, baseline = median of 20 v = 1 bars, same slot)",
                          estimate=q_low, pairs=n_low, effective_n=n_eff_low, upper95=q_low_upper),
               p_rho_below_1_5_v3=p3_below, p_rho_below_1_5_v5=p5_below,
               syn3=dict(bound_per_replicate=p3_bound, replicates=1000,
                         allowance_c=binom_allowance(1000, p3_bound), argument="any C->E confirmation in the scenario session "
                         "needs some v = 0.5 bar with rho >= 1.5 (trigger on a low bar, or S >= 1.5 with one spike implies the "
                         "second-largest of the window >= 1.5)"),
               syn7=dict(bound_per_triggered_replicate=p7_bound, allowance_rule="c = binom_allowance(n_triggered, bound)",
                         expected_trigger_rate_upper=1 - p3_below),
               syn4=syn4,
               syn4_threshold_rule="threshold = p_t1_in_6_8 - 3 * sqrt(p (1 - p) / n_conditional), n_conditional = the realised size "
                                   "of the conditional set in the gate run")
    OUT.mkdir()
    (OUT / "derivations.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
