"""AREE design study for OPEN_DRIFT: where does the noise come from, and
which valid measurement would test the same hypothesis more efficiently?

    python3 design_study.py      # EXPLORE (2008-2016) only; writes JSON

This is power calibration, NOT a hypothesis test. It reads only the
EXPLORE partition, which S01 already read in full. It never reads CHECK
per measurement, nor any reserved, consumed or forward data
(lse.guard). Any design chosen from these numbers must be confirmed on
data this study never saw.

Questions answered:
1. Decomposition: per-trade SD, per-date SD, the SPY/QQQ same-day
   correlation, and the design effect.
2. Horizon: signed return from 09:35 to t, in bp. Does a shorter horizon
   that the mechanism predicts (P809: the drift is a front-loaded ramp)
   carry more signal per unit of noise?
3. Continuous predictor: does the size of the opening move (not only its
   sign) carry the effect (one degree of freedom)?
4. Weighting: does ex-ante volatility weighting (bars 0-4 range) raise
   efficiency?
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import core
import lse
import stats

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
YEARS = range(2008, 2017)  # EXPLORE only
HORIZONS = (15, 30, 60, 120, 240, 380)  # minutes after the 09:35 entry
Z80 = stats.mde(1.0)  # (z_0.95 + z_0.80) = 2.486


def need(mean: float, sd: float) -> float | None:
    return None if mean <= 0 else (Z80 * sd / mean) ** 2


def ols_slope(x: list[float], y: list[float], dates: list[str]) -> dict[str, float]:
    """Slope of y on x with a CR1 date-clustered SE (pure Python)."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y, strict=True)) / sxx
    a0 = my - b * mx
    g: dict[str, float] = {}
    for xi, yi, d in zip(x, y, dates, strict=True):
        g[d] = g.get(d, 0.0) + (xi - mx) * (yi - a0 - b * xi)
    k = len(g)
    var = sum(v * v for v in g.values()) / sxx**2 * k / (k - 1) * (n - 1) / (n - 2)
    return {"slope": b, "se": math.sqrt(var), "t": b / math.sqrt(var), "n": n}


def main() -> None:
    rec = []
    for sym in ("SPY", "QQQ"):
        ss, _ = core.sessions(sym, lse.load(sym, YEARS))
        for s in ss:
            t = core.open_drift(s)
            if t is None:
                continue
            d = t.direction
            e = s.o[core.ENTRY_BAR]
            d20 = t.stop_dist / core.STOP_MULT
            row = {
                "sym": sym,
                "date": s.day,
                "r_base": core.resolve(s, t, *core.COSTS["base"])["r"],
                "x_open": (s.c[4] - s.o[0]) / d20,  # signed opening move, D20 units
                "w_vol": (max(s.h[:5]) - min(s.l[:5])) / e * 1e4,  # ex-ante, bp
            }
            for h in HORIZONS:
                j = min(core.ENTRY_BAR + h, core.EXIT_BAR)
                row[f"h{h}"] = d * (s.o[j] - e) / e * 1e4  # signed bp, no stop
            row["y_close"] = (s.o[core.EXIT_BAR] - e) / d20  # unsigned, D20 units
            rec.append(row)
    dates = [r["date"] for r in rec]
    n_dates = len(set(dates))
    per_year = n_dates / len(YEARS)
    out: dict[str, object] = {
        "partition": "EXPLORE 2008-2016",
        "trades": len(rec),
        "dates": n_dates,
    }

    # 1. decomposition on the S01 outcome (net R, base)
    rs = [r["r_base"] for r in rec]
    cl = stats.clustered(rs, dates)
    mean, se = float(cl["mean"]), float(cl["se"])  # type: ignore[arg-type]
    sd_trade = math.sqrt(sum((x - mean) ** 2 for x in rs) / (len(rs) - 1))
    by: dict[str, dict[str, float]] = {}
    for r in rec:
        by.setdefault(r["date"], {})[r["sym"]] = r["r_base"]
    pairs = [(v["SPY"], v["QQQ"]) for v in by.values() if len(v) == 2]
    ma = sum(p[0] for p in pairs) / len(pairs)
    mb = sum(p[1] for p in pairs) / len(pairs)
    cov = sum((a - ma) * (b - mb) for a, b in pairs) / (len(pairs) - 1)
    va = sum((a - ma) ** 2 for a, _ in pairs) / (len(pairs) - 1)
    vb = sum((b - mb) ** 2 for _, b in pairs) / (len(pairs) - 1)
    rho = cov / math.sqrt(va * vb)
    sd_date_eff = se * math.sqrt(n_dates)
    out["decomposition"] = {
        "mean_net_R": mean,
        "sd_per_trade_R": sd_trade,
        "snr_per_trade": mean / sd_trade,
        "clustered_se": se,
        "iid_se": sd_trade / math.sqrt(len(rs)),
        "design_effect_var": (se / (sd_trade / math.sqrt(len(rs)))) ** 2,
        "effective_independent_trades": len(rs)
        / (se / (sd_trade / math.sqrt(len(rs)))) ** 2,
        "rho_spy_qqq_same_day_R": rho,
        "dates_with_both": len(pairs),
        "sd_per_date_effective_R": sd_date_eff,
        "dates_per_year": per_year,
        "years_to_confirm_net_base": (need(mean, sd_date_eff) or float("nan"))
        / per_year,
    }

    # 2. horizon: signed bp, no stop
    hz = {}
    for h in HORIZONS:
        c = stats.clustered([r[f"h{h}"] for r in rec], dates)
        m, s_ = float(c["mean"]), float(c["se"]) * math.sqrt(n_dates)  # type: ignore[arg-type]
        nn = need(m, s_)
        hz[h] = {
            "mean_bp": m,
            "t": c["t"],
            "sd_per_date_bp": s_,
            "snr_per_date": m / s_,
            "years_to_confirm": None if nn is None else nn / per_year,
        }
    out["horizon_signed_bp"] = hz

    # 3. continuous predictor: unsigned close move on the signed opening move
    out["continuous_predictor"] = ols_slope(
        [r["x_open"] for r in rec], [r["y_close"] for r in rec], dates
    )
    out["sign_only_same_target"] = stats.clustered(
        [math.copysign(1, r["x_open"]) * r["y_close"] for r in rec], dates
    )

    # 4. ex-ante vol weighting of the signed full-horizon return (bp / w)
    ws = [1.0 / max(r["w_vol"], 1e-9) for r in rec]
    sc = [r["h380"] * w for r, w in zip(rec, ws, strict=True)]
    norm = sum(ws) / len(ws)
    c4 = stats.clustered([x / norm for x in sc], dates)
    out["vol_weighted_h380"] = {"t": c4["t"], "unweighted_t": hz[380]["t"]}

    for inst in ("SPY", "QQQ"):
        sub = [r for r in rec if r["sym"] == inst]
        c = stats.clustered([r["r_base"] for r in sub], [r["date"] for r in sub])
        sd = float(c["se"]) * math.sqrt(int(c["n"]))  # type: ignore[arg-type]
        nn = need(float(c["mean"]), sd)  # type: ignore[arg-type]
        h = {
            k: stats.clustered([r[f"h{k}"] for r in sub], [r["date"] for r in sub])
            for k in (30, 380)
        }
        out[f"single_{inst}"] = {
            "mean_R": c["mean"],
            "t": c["t"],
            "years_to_confirm": None if nn is None else nn / per_year,
            "h30_bp": h[30]["mean"],
            "h30_t": h[30]["t"],
            "h380_bp": h[380]["mean"],
            "h380_t": h[380]["t"],
        }
    gross = stats.clustered([r["h380"] - 0.0 for r in rec], dates)
    out["h380_net_of_flat_cost_bp"] = {
        f"{c}bp_rt": {"mean_bp": float(gross["mean"]) - c, "t": (float(gross["mean"]) - c) / float(gross["se"])}  # type: ignore[arg-type]
        for c in (1.0, 2.0, 3.29)
    }
    (EV / "design_study_open_drift.json").write_text(
        json.dumps(out, indent=1, default=str)
    )
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
