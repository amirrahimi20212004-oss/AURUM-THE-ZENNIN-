"""R1 Stage 0 supplement (outcome-blind): placebo contamination by the real round grid, temporal overlap of placebo and
real events, first-interaction counts, event-weighted unconditional volatility. Reads r1_stage0_events.parquet and
the same RTH sessions as r1_stage0.py. Computes NO post-completion return. Writes r1_stage0_supplement.json (write-once)."""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import norm
import r1_stage0 as S0

HERE = Path(__file__).resolve().parent
OUT = HERE / "r1_stage0_supplement.json"


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: exists (write-once)")
    E = pd.read_parquet(HERE / "r1_stage0_events.parquet")
    E["day"] = pd.to_datetime(E.day)
    res = {}
    P = E[E.kind == "placebo"].copy()
    dist = np.minimum(P.offset, 100 - P.offset)                     # points from the placebo level to the nearest round level
    P["dist_u"] = dist / P.u
    res["placebo_distance_to_round_in_u"] = {
        seg: dict(median=float(g.dist_u.median()), share_lt_D=float((g.dist_u < 0.5).mean()),
                  share_lt_A=float((g.dist_u < 1.0).mean()), share_lt_2A=float((g.dist_u < 2.0).mean()))
        for seg, g in P.groupby("segment")}
    # temporal overlap: a placebo event's open..complete window intersects a real event window the same session
    Rl = E[(E.kind == "real") & (E.type != "UNRESOLVED")]
    Pr = P[P.type != "UNRESOLVED"]
    rw = {d: g[["open_idx", "complete_idx"]].values for d, g in Rl.groupby("day")}
    def overlaps(r):
        w = rw.get(r.day)
        if w is None:
            return False
        return bool(np.any((w[:, 0] <= r.complete_idx + 30) & (w[:, 1] + 30 >= r.open_idx)))
    Pr = Pr.assign(ov=Pr.apply(overlaps, axis=1))
    res["placebo_overlap_with_real_event_pm30min"] = {seg: float(g.ov.mean()) for seg, g in Pr.groupby("segment")}
    res["placebo_overlap_by_year"] = {int(y): float(g.ov.mean()) for y, g in Pr.groupby(Pr.day.dt.year)}
    # clean placebo pool under a candidate outcome-blind rule (dist >= 1.0u AND no real-event overlap)
    clean = Pr[(Pr.dist_u >= 1.0) & ~Pr.ov]
    res["clean_placebo_candidate_rule"] = dict(rule="placebo level >= 1.0u from nearest round level and no real event within +-30 min",
                                               n=int(len(clean)), by_segment={k: int(v) for k, v in clean.segment.value_counts().items()},
                                               by_year={int(k): int(v) for k, v in clean.groupby(clean.day.dt.year).size().items()})
    # real events: first interaction per (day, level, direction); concurrency of real events at different levels
    res["real_first_interaction"] = dict(n=int((~Rl.duplicated(["day", "level", "direction"])).sum()),
                                         by_type={k: int(v) for k, v in Rl[~Rl.duplicated(["day", "level", "direction"])].type.value_counts().items()})
    res["real_events_per_event_day_distribution"] = {int(k): int(v) for k, v in Rl.groupby("day").size().value_counts().sort_index().items()}
    # event-weighted unconditional 30-min s.d. (per calendar year, weights = real resolved events in that year)
    a, b = S0.load()
    S1, _ = S0.sessions(a, False); S2, _ = S0.sessions(b, True); S = {**S1, **S2}
    r30 = []
    for d, s in S.items():
        cc = s["close"]
        for x in np.diff(np.log(cc[[0] + list(range(29, 390, 30))])):
            r30.append((d.year, x))
    R30 = pd.DataFrame(r30, columns=["year", "r"])
    sd_y = (1e4 * R30.groupby("year").r.std()).to_dict()
    w = Rl.groupby(Rl.day.dt.year).size()
    sd_w = math.sqrt(sum(w[y] * sd_y[y] ** 2 for y in w.index) / w.sum())
    res["unconditional_30min_sd_bp_by_year"] = {int(k): float(v) for k, v in sd_y.items()}
    res["event_weighted_unconditional_30min_sd_bp"] = sd_w
    cost = 1e4 * 0.975 / Rl.ref_price
    res["event_weighted_cost_bp_mean"] = float(cost.mean())
    # power re-stated with the event-weighted s.d.; placebo variance term (1 + 1/k_eff) for k_eff = 5 and k_eff = 1
    nC = int((Rl.type == "CROSS").sum()); nR = int((Rl.type != "CROSS").sum())
    m = float(Rl.groupby("day").size().mean())
    za, zb = norm.ppf(0.95), norm.ppf(0.8)
    z_holm = norm.ppf(1 - 0.05 / 4)
    out = {}
    for icc in (0.05, 0.2):
        deff = 1 + (m - 1) * icc
        for k in (5, 1):
            se_c = sd_w * math.sqrt(deff / nC * (1 + 1 / k)); se_r = sd_w * math.sqrt(deff / nR * (1 + 1 / k))
            se_c_alone = sd_w * math.sqrt(deff / nC); se_r_alone = sd_w * math.sqrt(deff / nR)
            out[f"icc{icc}_placebo_k{k}"] = dict(
                se_did=math.hypot(se_c, se_r), mde80_did=(za + zb) * math.hypot(se_c, se_r),
                mde80_S1_holm=(z_holm + zb) * se_c, mde80_S2_holm=(z_holm + zb) * se_r,
                gross_needed_for_80pct_S3_economic=float(cost.mean()) + (z_holm + zb) * se_c_alone,
                gross_needed_for_80pct_S4_economic=float(cost.mean()) + (z_holm + zb) * se_r_alone)
    res["power_event_weighted"] = out
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
