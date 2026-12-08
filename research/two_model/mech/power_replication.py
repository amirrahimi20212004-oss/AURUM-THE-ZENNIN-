"""Independent replication (new seeds) of F1-P power at the frozen settings + analytic cross-check; and the
economic-endpoint pass probability implied by the synthetic trade translation. Synthetic only; no market outcome."""
import json, math
import numpy as np
from scipy import stats
import f1f2_power_sim as P

out = {}
cal = {b: P.calibrate(b, seed=1234) for b in (0.0, 0.02, 0.03)}
slope = np.polyfit(list(cal), list(cal.values()), 1)[0]
out["calibration_new_seed"] = {str(k): round(v, 4) for k, v in cal.items()}
rep = {}
for G in (40, 60, 80):
    for rho in (0.0, 0.03):
        r = P.run(G, rho / slope, tau=0.75, sims=200, seed=9000 + G + int(rho * 1000))
        ps = np.array([x["p"] for x in r]); de = np.median([x["deff"] for x in r])
        rep[f"G{G}_rho{rho}"] = dict(reject=float((ps < P.ALPHA).mean()), deff=float(de))
        print(G, rho, rep[f"G{G}_rho{rho}"], flush=True)
out["simulation_replication_tau0.75"] = rep
# analytic: Var(beta) = deff/n + (tau*rho)^2/G ; one-sided t(G-1) at alpha
an = {}
for deff in (4.05, 4.30):
    for G in (40, 60, 80):
        n = G * 2148 * 0.995
        for rho in (0.02, 0.03, 0.04):
            se = math.sqrt(deff / n + (0.75 * rho) ** 2 / G)
            crit = stats.t.ppf(1 - P.ALPHA, G - 1)
            an[f"deff{deff}_G{G}_rho{rho}"] = round(float(1 - stats.norm.cdf(crit - rho / se)), 3)
out["analytic_power"] = an
# economic endpoint: synthetic net/trade mean and across-session SD scaling (G=40 table) -> G=80
tt = json.load(open("f1f2_power_sim.json"))["trade_translation_G40"]
eco = {}
for rho in ("0.06", "0.09"):
    b, s = tt[f"{rho}_base"], tt[f"{rho}_stress"]
    sd80 = b["net_per_trade_sd_across_sims"] / math.sqrt(2)
    crit = stats.norm.ppf(1 - P.ALPHA)
    eco[rho] = dict(base_mean=b["net_per_trade_pts"], stress_mean=s["net_per_trade_pts"], sd_G80=round(sd80, 3),
                    P_E1_base_significant=round(float(1 - stats.norm.cdf(crit - b["net_per_trade_pts"] / sd80)), 3),
                    P_E2_point_ge_0_25=round(float(1 - stats.norm.cdf((0.25 - b["net_per_trade_pts"]) / sd80)), 3),
                    P_stress_point_gt_0=round(float(1 - stats.norm.cdf((0 - s["net_per_trade_pts"]) / sd80)), 3))
slope_net = (tt["0.09_base"]["net_per_trade_pts"] - tt["0.06_base"]["net_per_trade_pts"]) / 0.03
eco["rho_needed_for_stress_breakeven_linear_extrapolation"] = round(0.09 + (0 - tt["0.09_stress"]["net_per_trade_pts"]) / slope_net, 3)
out["economic_endpoint"] = eco
json.dump(out, open("power_replication.json", "w"), indent=1)
print(json.dumps(out, indent=1))
