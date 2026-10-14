"""Shared definitions for experiments E1-E20: trade models, risk grids, compliance and feasibility filters,
and a parallel scenario runner. Every number here is either a declared assumption (labelled) or
measured (with its source)."""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from .engine import simulate, summarise
from .models import BusinessPolicy, PayoutPolicy, Product, RiskPolicy, Scenario, TradeModel
from .products import GBPUSD

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SEED = 20261014
RISK_GRID = (0.001, 0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02)
BUDGETS_GBP = (100, 250, 500, 1000, 2500, 5000)
H90, H180, H365 = 63, 126, 252  # trading days for 90 / 180 / 365 calendar days

# ---- execution cost in R (measured / derived; see 07_HISTORICAL_STRATEGY_VALIDATION.md) ----------------------
COST_WIDE = 0.025  # S1 measured: gross 0.0525 R - net 0.0279 R on NQ.F with MNQ costs (median stop 78 pts)
COST_TIGHT = 0.061  # P906 derived MES friction at a 12-point stop (P833 stop costs + $1.22 commission)


def _binary(name: str, net_edge: float, cost: float, **kw) -> TradeModel:
    """Symmetric 1:1 payoff whose NET expectancy is ``net_edge`` R after ``cost`` R per trade."""
    p = 0.5 + (net_edge + cost) / 2
    return TradeModel(name, p_win=p, win_r=1.0, loss_r=1.0, cost_r=cost, mae_win=0.6, mfe_loss=0.6, **kw)


def synthetic_models() -> dict[str, TradeModel]:
    return {
        "Z0_gross_zero_alpha": _binary("Z0_gross_zero_alpha", 0.0, 0.0),
        "Z0c_zero_alpha_wide_cost": _binary("Z0c_zero_alpha_wide_cost", -COST_WIDE, COST_WIDE),
        "Z0t_zero_alpha_tight_cost": _binary("Z0t_zero_alpha_tight_cost", -COST_TIGHT, COST_TIGHT),
        "T3_heavy_tail_zero_alpha": TradeModel("T3_heavy_tail_zero_alpha", kind="student_t", mean_r=0.0, sd_r=1.0,
                                               df=3.0, cost_r=COST_WIDE, gap_cap_r=3.0, mae_win=0.6, mfe_loss=0.6),
        "G_vol_cluster_zero_alpha": TradeModel("G_vol_cluster_zero_alpha", kind="garch", mean_r=0.0, sd_r=1.0,
                                               cost_r=COST_WIDE, garch_persistence=0.95, garch_vol_of_vol=0.25,
                                               mae_win=0.6, mfe_loss=0.6),
        "NEG_minus_0.05R": _binary("NEG_minus_0.05R", -0.05, COST_WIDE),
        "POS_plus_0.02R": _binary("POS_plus_0.02R", 0.02, COST_WIDE),
        "POS_plus_0.05R": _binary("POS_plus_0.05R", 0.05, COST_WIDE),
        "POS_plus_0.10R": _binary("POS_plus_0.10R", 0.10, COST_WIDE),
    }


def empirical_models(trades_csv: Path = RESULTS / "strategy_trades.csv.gz", sessions: int | None = None,
                     sessions_by_split: dict[str, int] | None = None) -> dict[str, TradeModel]:
    """S1-S3 measured trade distributions (net R after MNQ costs, with each trade's MAE/MFE).
    Labelled EMPIRICAL-UNVALIDATED: none passed the pre-registered validation."""
    rows: dict[str, list[dict]] = {}
    with gzip.open(trades_csv, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.setdefault(r["strategy"], []).append(r)
    val = json.loads((RESULTS / "strategy_validation.json").read_text())
    n_sess = sessions or val["eligible_sessions"]
    split_sess = sessions_by_split or val["splits"]
    out = {}

    def mk(name: str, rs: list[dict], denom: int) -> TradeModel:
        r = tuple(float(x["net_r"]) for x in rs)
        mae = tuple(min(0.0, float(x["mae_r"])) for x in rs)
        mfe = tuple(max(0.0, float(x["mfe_r"])) for x in rs)
        return TradeModel(name, kind="empirical", samples=r, sample_mae=mae, sample_mfe=mfe,
                          trades_per_day=1, trade_prob=min(1.0, len(rs) / denom), loss_r=1.0, win_r=1.0,
                          evidence="EMPIRICAL-UNVALIDATED")

    for s, rs in rows.items():
        out[f"{s}_full"] = mk(f"{s}_full", rs, n_sess)
        hold = [x for x in rs if x["split"] == "holdout"]
        out[f"{s}_holdout"] = mk(f"{s}_holdout", hold, split_sess["holdout"])
        disc = [x for x in rs if x["split"] == "discovery"]
        out[f"{s}_discovery"] = mk(f"{s}_discovery", disc, split_sess["discovery"])
    return out


def degrade(tm: TradeModel, minus_r: float, name: str) -> TradeModel:
    if tm.kind == "empirical":
        return replace(tm, name=name, samples=tuple(x - minus_r for x in tm.samples))
    return replace(tm, name=name, cost_r=tm.cost_r + minus_r)


# ---- contract feasibility and conduct compliance ------------------------------------------------------------

MNQ_POINT_VALUE = 2.0
FUTURES_FIRMS = ("MyFundedFutures", "FundedNext", "Tradeify", "TradeDay", "Lucid", "Take Profit", "Purdia")


def is_futures(p: Product) -> bool:
    return any(f.lower() in p.firm.lower() for f in FUTURES_FIRMS) or p.currency == "USD" and "FTMO" not in p.firm


def feasible(p: Product, risk_frac: float, tm: TradeModel) -> tuple[bool, str]:
    """Whole-contract sizing: at least one MNQ contract must fit inside the risk budget on a typical trade."""
    if not is_futures(p) or tm.kind != "empirical":
        return True, "continuous sizing assumed (CFD lots of 0.01 / synthetic R)"
    rp = json.loads((RESULTS / "strategy_validation.json").read_text())["strategies"]
    key = tm.name.rsplit("_", 1)[0]
    med_pts = rp.get(key, {}).get("full", {}).get("median_r_points")
    if med_pts is None:
        return True, "no stop-size data"
    need = med_pts * MNQ_POINT_VALUE
    have = risk_frac * p.size
    if have < need:
        return False, f"1 MNQ at the median stop ({med_pts:.0f} pts) risks ${need:.0f} > budget ${have:.0f}"
    return True, f"{int(have // need)} MNQ at the median stop"


CONDUCT_CAP_DD_SHARE = 0.20  # JUDGEMENT: risk > 20% of the stage's max-loss allowance per trade = "all-in"/flipping
FIRM_RISK_CAPS = {"FTMO": 0.015}  # FTMO: "maximum recommended risk ... 1% to 1.5%" (P910, ftmo.com blog); over -> monitored


def compliant(p: Product, rp: RiskPolicy) -> tuple[bool, str]:
    dd0 = (p.evaluation[0].dd if p.evaluation else p.funded.dd)
    for stage_name, frac, dd in (("evaluation", rp.eval_risk, dd0), ("funded", rp.funded_risk, p.funded.dd)):
        if frac * p.size > CONDUCT_CAP_DD_SHARE * dd + 1e-9:
            return False, (f"{stage_name} risk {frac:.2%} of size = {frac * p.size / dd:.0%} of the max-loss allowance "
                           f"(> {CONDUCT_CAP_DD_SHARE:.0%}: treated as all-in / account-flipping conduct)")
    for firm, cap in FIRM_RISK_CAPS.items():
        if firm.lower() in p.firm.lower() and max(rp.eval_risk, rp.funded_risk) > cap + 1e-12:
            return False, f"{firm} recommends at most {cap:.1%} per trade; higher sizing is a monitored practice"
    return True, "ok"


def budget_in(p: Product, gbp: float) -> float:
    return gbp * GBPUSD if p.currency == "USD" else gbp if p.currency == "GBP" else gbp * GBPUSD


# ---- runner ----------------------------------------------------------------------------------------------------


def _run(sc: Scenario) -> dict:
    s = summarise(simulate(sc))
    s["scenario"] = {"product": sc.product.id, "category": sc.product.category, "firm": sc.product.firm,
                     "size": sc.product.size, "fee": sc.product.fee, "trades": sc.trades.name,
                     "trade_evidence": sc.trades.evidence, "risk": asdict(sc.risk), "payout": asdict(sc.payout),
                     "business": {k: v for k, v in asdict(sc.business).items() if k != "checkpoints"}}
    return s


def run_many(scenarios: Iterable[Scenario], workers: int = max(1, (os.cpu_count() or 2))) -> list[dict]:
    scs = list(scenarios)
    if workers <= 1 or len(scs) == 1:
        return [_run(s) for s in scs]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(_run, scs, chunksize=1))


def code_hash() -> str:
    h = hashlib.sha256()
    for f in sorted((ROOT / "pcae").glob("*.py")):
        h.update(f.read_bytes())
    return h.hexdigest()


def write(name: str, payload: dict) -> Path:
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{name}.json"

    def clean(o):
        if isinstance(o, float) and (np.isnan(o) or np.isinf(o)):
            return str(o)
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        return o

    path.write_text(json.dumps(clean(payload), indent=1), encoding="utf-8")
    return path


def scenario(p: Product, tm: TradeModel, eval_risk: float, funded_risk: float | None = None, *,
             budget_gbp: float = 1000.0, n: int = 10_000, horizon: int = H365, payout: PayoutPolicy = PayoutPolicy(),  # noqa: B008 (frozen dataclass)
             risk_name: str | None = None, seed: int = SEED, **bz) -> Scenario:
    fr = eval_risk if funded_risk is None else funded_risk
    rk = bz.pop("risk_policy", None) or RiskPolicy(risk_name or f"eval{eval_risk:.2%}_funded{fr:.2%}",
                                                   eval_risk=eval_risk, funded_risk=fr)
    b = BusinessPolicy(name=bz.pop("name", "budget"), budget=budget_in(p, budget_gbp), horizon_days=horizon,
                       checkpoints=(H90, H180, H365), **bz)
    return Scenario(p, tm, rk, payout, b, n_paths=n, seed=seed)


def k_risk(p: Product, k: float) -> float:
    """Risk fraction of size such that k losing trades exhaust the first stage's max-loss allowance."""
    dd0 = p.evaluation[0].dd if p.evaluation else p.funded.dd
    return dd0 / k / p.size
