"""Information value of the C3 and S03 outcome tests, BEFORE any outcome.

    python3 c3_information.py   # writes docs/evidence/aree/information_value.json

Inputs are signals-only: `c3_candidate_manifest.json` (timestamps,
direction, planned entry/stop) and `s03_final_audit.json` (usable event
counts). No fill, return or R is read.

C3, per partition and pooled:
* clustering: candidates per London trading date, ISO week, regime;
* design effect deff = 1 + (m* - 1) * ICC, m* = sum(m^2) / sum(m) (the
  size-weighted cluster size), for assumed within-cluster correlations;
* per-trade SD of R: 1.0 and 1.25 (a 1R stop / 1.5R target rule with
  forced exits; assumed, not measured);
* MDE (80% power, one-sided alpha 0.025 = Holm first step) and power
  for 0.05 / 0.10 / 0.20 / 0.33 R;
* cost in R per trade from the planned geometry: rt_bp * 1e-4 * entry /
  |entry - stop|, per cost scenario (c3_exec.COSTS; outside 09:30-16:00
  ET the unmeasured multiplier applies);
* expected information gain: with a sceptical prior mu ~ N(0, tau^2)
  on the true expectancy, bits = 0.5 log2(tau^2 / posterior variance);
  P(the frozen primary test is significant) under that prior;
* the futility diagnostic (option A): P(upper one-sided 95% bound <
  0.20 R) if the true mean is 0 or 0.10 R.

S03: the same quantities in correlation units for ES (n = 79) and SPY
(n = 175), SE(rho) ~ 1 / sqrt(n) (HAC ignored; the frozen simulation
gives the exact A1 power: 0.34 at rho 0.15).
"""

from __future__ import annotations

import json
import math
from collections import Counter
from datetime import datetime, time
from pathlib import Path
from statistics import NormalDist
from typing import Any
from zoneinfo import ZoneInfo

import c3_exec as ex

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
N = NormalDist()
Z_A, Z_B = 1.959964, 0.841621
EFFECTS = (0.05, 0.10, 0.20, 0.33)
SDS = (1.0, 1.25)
ICC = {"day": (0.0, 0.1, 0.3), "week": (0.0, 0.05, 0.15)}
TAUS = (0.05, 0.10, 0.20)
ET = ZoneInfo("America/New_York")
LON = ZoneInfo("Europe/London")


def m_star(sizes: list[int]) -> float:
    return sum(m * m for m in sizes) / sum(sizes) if sizes else 1.0


def power(delta: float, se: float) -> float:
    return N.cdf(delta / se - Z_A)


def cost_r(c: dict[str, Any], cost: ex.Cost) -> float:
    t = datetime.fromisoformat(c["t"])
    e, s = float(c["entry"]), float(c["stop"])
    lt = t.astimezone(ET).time()
    inside = time(9, 30) <= lt < time(16, 0)
    rt = cost.rt_bp_measured * (1.0 if inside else cost.unmeasured_mult)
    # spread both sides, plus stop slippage on roughly half the trades
    return (rt + 0.5 * cost.stop_slip_bp) * 1e-4 * e / abs(e - s)


def c3_block(cands: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(cands)
    days = Counter(
        datetime.fromisoformat(c["t"]).astimezone(LON).date().isoformat() for c in cands
    )
    weeks = Counter(
        "{}-W{:02d}".format(*datetime.fromisoformat(c["t"]).isocalendar()[:2])
        for c in cands
    )
    regimes = Counter(c["regime"] for c in cands)
    out: dict[str, Any] = {
        "n": n,
        "clusters": {
            "days": len(days),
            "days_m_star": m_star(list(days.values())),
            "max_per_day": max(days.values()) if days else 0,
            "weeks": len(weeks),
            "weeks_m_star": m_star(list(weeks.values())),
            "regimes": dict(regimes),
        },
    }
    scen = {}
    for unit, iccs in ICC.items():
        ms = out["clusters"][f"{unit}s_m_star"]
        for icc in iccs:
            n_eff = n / (1 + (ms - 1) * icc)
            for sd in SDS:
                se = sd / math.sqrt(n_eff)
                scen[f"{unit}_icc{icc}_sd{sd}"] = {
                    "n_eff": round(n_eff, 1),
                    "se": round(se, 4),
                    "mde_r": round((Z_A + Z_B) * se, 3),
                    "power": {str(d): round(power(d, se), 3) for d in EFFECTS},
                }
    out["scenarios"] = scen
    costs = {
        k: sorted(cost_r(c, v) for c in cands)
        for k, v in ex.COSTS.items()
        if k != "gross"
    }
    out["cost_r_per_trade"] = {
        k: {
            "mean": round(sum(v) / len(v), 4),
            "median": round(v[len(v) // 2], 4),
            "p90": round(v[int(0.9 * len(v))], 4),
        }
        for k, v in costs.items()
        if v
    }
    base = scen["day_icc0.1_sd1.25"]["se"]
    gain = {}
    for tau in TAUS:
        post = 1 / (1 / tau**2 + 1 / base**2)
        # P(z > 1.96) when mu ~ N(0, tau^2): estimate ~ N(0, tau^2 + se^2)
        p_sig = 1 - N.cdf(Z_A * base / math.sqrt(tau**2 + base**2))
        gain[f"tau{tau}"] = {
            "bits": round(0.5 * math.log2(tau**2 / post), 3),
            "posterior_sd": round(math.sqrt(post), 4),
            "p_primary_significant": round(p_sig, 3),
        }
    out["information_gain_reference_se"] = base
    out["information_gain"] = gain
    out["futility_upper95_below_0.20"] = {
        str(mu): round(N.cdf((0.20 - mu) / base - 1.644854), 3) for mu in (0.0, 0.10)
    }
    return out


def main() -> None:
    man = json.loads((EV / "c3_candidate_manifest.json").read_text())["partitions"]
    elig: dict[str, list[dict[str, Any]]] = {}
    for part, cands in man.items():
        elig[part] = [
            c
            for c in cands
            if ex.entry_status(
                t=datetime.fromisoformat(c["t"]),
                trace_open_times=[
                    datetime.fromisoformat(x.split(":", 2)[2]) for x in c["trace"]
                ],
                variant="INTRADAY_1655",
            )
            == "ELIGIBLE"
        ]
    out: dict[str, Any] = {"outcomes_computed": False, "c3": {}}
    for part in ("validation", "discovery"):
        out["c3"][part] = c3_block(elig[part])
    out["c3"]["pooled_2016_2022"] = c3_block(elig["discovery"] + elig["validation"])
    s03 = json.loads((EV / "s03_final_audit.json").read_text())
    out["s03"] = {}
    for inst in ("ES.F", "SPY"):
        n = s03[inst]["usable_month_end_events"]
        se = 1 / math.sqrt(n)
        out["s03"][inst] = {
            "n": n,
            "se_rho": round(se, 4),
            "mde_rho": round((Z_A + Z_B) * se, 3),
            "power_rho": {
                str(r): round(power(r, se), 3) for r in (0.10, 0.15, 0.20, 0.27, 0.30)
            },
            "information_gain_tau0.10_bits": round(
                0.5 * math.log2(0.01 / (1 / (1 / 0.01 + 1 / se**2))), 3
            ),
        }
    (EV / "information_value.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)[:5000])


if __name__ == "__main__":
    main()
