"""Generate the numeric tables in the 0X_*.md reports from results/*.json (no hand-copied numbers).

    python build_reports.py      # writes results/tables/*.md, included by the reports
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from pcae import experiments as X
from pcae.products import GBPUSD, all_products

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
TAB = RES / "tables"
CUR = {"GBP": "£", "USD": "$"}
CONFLICTING_AVAILABILITY = ("FN-RAPID",)  # P906 primary quote: Rapid discontinued for new purchases from 10 Jul 2026


def load(name: str) -> dict:
    return json.loads((RES / f"{name}.json").read_text())


def money(x, cur="") -> str:
    if x is None:
        return "n/a"
    s = CUR.get(cur, "")
    return f"-{s}{abs(x):,.0f}" if x < 0 else f"{s}{x:,.0f}"


def pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def table(head: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def products_table() -> str:
    prods, refused = all_products()
    rows = []
    for p in sorted(prods, key=lambda p: (p.firm, p.category, p.size)):
        e = p.evaluation
        tgt = " / ".join(f"{s.target:,.0f}" for s in e) if e else "none (instant)"
        dd = f"{p.funded.dd:,.0f} {p.funded.dd_type}" + (f" lock+{p.funded.dd_lock:,.0f}" if p.funded.dd_lock else "")
        edd = f"{e[0].dd:,.0f} {e[0].dd_type}" if e else "-"
        dll = f"{p.funded.dll:,.0f} ({p.funded.dll_type})" if p.funded.dll else "none"
        pr = p.payout
        cap = ", ".join("none" if c is None else f"{c:,.0f}" for c in pr.max_amounts)
        status = "price UNKNOWN" if p.rule_status.get("price") == "UNKNOWN" else (
            "AVAILABILITY CONFLICTING" if p.id.startswith(CONFLICTING_AVAILABILITY) else
            ("has ASSUMED fields" if "ASSUMED" in p.rule_status.values() else "VERIFIED"))
        rows.append([p.id, p.category, f"{CUR.get(p.currency, '')}{p.size:,.0f}",
                     "UNKNOWN" if status == "price UNKNOWN" else money(p.fee, p.currency), tgt, edd, dd, dll,
                     f"{pr.splits[0]:.0%}", pr.first_min_days, cap, "" if pr.consistency is None else pct(pr.consistency),
                     p.checked_on, status])
    head = ["product", "type", "size", "fee", "eval target(s)", "eval max loss", "funded max loss", "funded daily loss",
            "split", "1st payout (trading days)", "payout cap(s)", "payout consistency", "checked", "status"]
    ref = table(["refused plan", "reason"], [[k, v[:160]] for k, v in sorted(refused.items())])
    return table(head, rows) + "\n**Refused (unknown or conflicting contractual rules; never priced):**\n\n" + ref


def cur_of(r) -> str:
    return r.get("currency", "")


def m_se(r, key="net") -> str:
    return f"{money(r[key]['mean'], cur_of(r))} ± {r[key]['se']:,.0f}"


def row_core(r) -> list[str]:
    return [m_se(r), money(r["net_median"], cur_of(r)), money(r["net_p10"], cur_of(r)), pct(r["p_net_positive"]["p"]),
            pct(r["p_first_payout"]["p"]), "-" if r["days_to_first_payout_median"] is None else
            f"{r['days_to_first_payout_median']:.0f}", f"{r['payouts_received']['mean']:.2f}", pct(r["p_exhausted"]["p"]),
            money(r["fees"]["mean"], cur_of(r))]


CORE = ["net (mean ± MC s.e.)", "median net", "worst-decile net (p10)", "P(net > 0)", "P(first payout)",
        "median days to 1st payout", "payouts received", "P(budget exhausted)", "fees paid"]
PRICED = None


def priced_ids() -> set:
    global PRICED
    if PRICED is None:
        prods, _ = all_products()
        PRICED = {p.id for p in prods if p.rule_status.get("price") != "UNKNOWN"}
    return PRICED


def t_zero_alpha() -> str:
    d = load("e01_e02_zero_alpha")
    out = []
    for key, title in (("E1_single_attempt", "E1 - one purchase only (252 trading days ≈ 365 calendar days)"),
                       ("E2_budget_1000gbp", "E2 - GBP 1,000 budget, re-buy on failure, payouts reinvested")):
        rows = [r for r in d[key] if r["product"] in priced_ids()]
        out.append(f"### {title}\n")
        for tm in ("Z0_gross_zero_alpha", "Z0c_zero_alpha_wide_cost", "Z0t_zero_alpha_tight_cost"):
            rs = sorted([r for r in rows if r["trades"] == tm], key=lambda r: -r["net"]["mean"])
            npos = sum(r["net"]["mean"] - 2 * r["net"]["se"] > 0 for r in rs)
            out.append(f"**{tm}** - products with net > 0 (beyond 2 s.e.): **{npos} of {len(rs)}**\n")
            out.append(table(["product", "type", "fee"] + CORE + ["P(eval pass / attempt)"],
                             [[r["product"], r["scenario"]["category"], money(r["scenario"]["fee"], cur_of(r))] +
                              row_core(r) + [pct(r.get("p_eval_pass_per_attempt"))] for r in rs]))
    # Lucid break-even (fee 0, one purchase): expected cash received = maximum economic fee
    lu = [r for r in d["E1_single_attempt"] if r["product"].startswith("LUCID")]
    out.append("### Lucid - price UNKNOWN: break-even fee (expected cash from ONE purchase at zero fee)\n")
    out.append(table(["product", "trade model", "break-even fee (E[received])", "P(first payout)", "P(funded)"],
                     [[r["product"], r["trades"], money(r["received"]["mean"], "USD"), pct(r["p_first_payout"]["p"]),
                       pct(r["p_funded"]["p"])] for r in sorted(lu, key=lambda r: (r["product"], r["trades"]))]))
    return "\n".join(out)


def t_by(name: str, key: str, label_fn, products=None, trades=None, extra=None) -> str:
    rows = load(name)[key]
    if products:
        rows = [r for r in rows if r["product"] in products]
    if trades:
        rows = [r for r in rows if r["trades"] in trades]
    rows.sort(key=lambda r: (r["product"], r["trades"], label_fn(r)))
    head = ["product", "trades", "variant"] + CORE + (list(extra[0]) if extra else [])
    return table(head, [[r["product"], r["trades"], label_fn(r)] + row_core(r) + (extra[1](r) if extra else [])
                        for r in rows])


def t_risk_grid() -> str:
    rows = load("e04_risk_grid")["E4_risk_grid"]
    out = []
    for tm in ("Z0c_zero_alpha_wide_cost", "S1_ORB30_EOD_full"):
        best = {}
        for r in rows:
            if r["trades"] != tm or not (r["flags"]["compliant"] and r["flags"]["feasible"]):
                continue
            if r["product"] not in best or r["net"]["mean"] > best[r["product"]]["net"]["mean"]:
                best[r["product"]] = r
        rs = sorted(best.values(), key=lambda r: -r["net"]["mean"])
        out.append(f"**{tm}: best compliant & feasible risk per product** (E4)\n")
        out.append(table(["product", "best risk / trade"] + CORE,
                         [[r["product"], pct(r["scenario"]["risk"]["eval_risk"])] + row_core(r) for r in rs]))
        grid_ids = [r["product"] for r in rs[:6]]
        out.append(f"**{tm}: net by risk level (NC = non-compliant, NF = infeasible)**\n")
        hdr = ["product"] + [pct(x) for x in X.RISK_GRID]
        body = []
        for pid in grid_ids:
            cells = []
            for x in X.RISK_GRID:
                r = next((r for r in rows if r["product"] == pid and r["trades"] == tm and
                          abs(r["scenario"]["risk"]["eval_risk"] - x) < 1e-9), None)
                if r is None:
                    cells.append("-")
                    continue
                tag = ("" if r["flags"]["compliant"] else " NC") + ("" if r["flags"]["feasible"] else " NF")
                cells.append(f"{money(r['net']['mean'], cur_of(r))}{tag}")
            body.append([pid] + cells)
        out.append(table(hdr, body))
    return "\n".join(out)


def t_compat() -> str:
    rows = load("e07_account_strategy")["E7_account_strategy"]
    tms = sorted({r["trades"] for r in rows})
    prods = sorted({r["product"] for r in rows})
    body = []
    for pid in prods:
        cells = []
        for tm in tms:
            r = next(r for r in rows if r["product"] == pid and r["trades"] == tm)
            flag = "" if r["flags"]["compliant"] else " NC"
            flag += "" if r["flags"]["feasible"] else " NF"
            sig = "*" if r["net"]["mean"] - 2 * r["net"]["se"] > 0 else ""
            cells.append(f"{money(r['net']['mean'], cur_of(r))}{sig} ({pct(r['p_first_payout']['p'])}){flag}")
        body.append([pid] + cells)
    return ("Cells: mean net cash over 252 trading days (≈365 calendar days) with a GBP 1,000 budget (P(first payout)); * = positive beyond "
            "2 Monte Carlo s.e.; NF = whole-contract sizing infeasible; NC = non-compliant sizing.\n\n"
            + table(["product"] + tms, body))


def t_costs() -> str:
    rows = load("e12_costs")["E12_cost_sensitivity"]
    prods = sorted({r["product"] for r in rows})
    costs = sorted({float(r["trades"].rsplit("_", 1)[1]) for r in rows})
    body = []
    for pid in prods:
        cells, be = [], None
        prev = None
        for c in costs:
            r = next(r for r in rows if r["product"] == pid and abs(float(r["trades"].rsplit("_", 1)[1]) - c) < 1e-9)
            cells.append(money(r["net"]["mean"], cur_of(r)))
            if prev is not None and be is None and prev[1] > 0 >= r["net"]["mean"]:
                be = prev[0] + (c - prev[0]) * prev[1] / (prev[1] - r["net"]["mean"])
            prev = (c, r["net"]["mean"])
        if be is None and prev and prev[1] > 0:
            be = f">{costs[-1]}"
        body.append([pid] + cells + [("n/a (negative at zero cost)" if be is None else
                                      (be if isinstance(be, str) else f"{be:.3f} R"))])
    return table(["product"] + [f"cost {c} R" for c in costs] + ["break-even cost"], body)


def t_min_edge() -> str:
    rows = load("e14_min_edge")["E14_minimum_edge"]
    rows.sort(key=lambda r: r["min_net_edge_r"])
    return table(["product", "type", "fee", "min NET edge (R/trade)", "min GROSS edge at 0.025 R cost",
                  "win rate needed at 1:1", "win rate at 2:1", "zero gross alpha enough?"],
                 [[r["product"], r["category"], f"{r['fee']:,.0f}", f"{r['min_net_edge_r']:+.3f}",
                   f"{r['min_gross_edge_r_at_0.025R_cost']:+.3f}", pct(r["win_rate_needed_at_1to1"]),
                   pct(r["win_rate_needed_at_2to1"]), "YES" if r["zero_alpha_supports_positive_ev"] else "no"]
                  for r in rows])


def t_checkpoints(name: str, key: str) -> str:
    rows = load(name)[key]
    body = []
    for r in sorted(rows, key=lambda r: (r["product"], r["trades"])):
        c = r["checkpoints"]
        cells = []
        for h in ("63", "126", "252"):
            k = c[h]
            cells += [f"{money(k['net_mean'], cur_of(r))} ± {k['net_se']:,.0f}", money(k["net_median"], cur_of(r)),
                      money(k["net_p10"], cur_of(r)), pct(k["p_positive"]), pct(k["p_first_payout"])]
        cu = cur_of(r)
        dt = r["days_to_first_payout_mean"]
        body.append([r["product"], r["trades"], money(r["scenario"]["business"]["budget"], cu),
                     money(r["fees"]["mean"], cu), money(r["received"]["mean"], cu)] + cells
                    + [f"{r['payouts_received']['mean']:.2f}", "-" if dt is None else f"{dt:.0f}",
                       f"{r['active_end']['mean']:.2f}", pct(r["p_exhausted"]["p"])])
    head = ["product", "trades", "initial capital (budget)", "E[fees] 365d", "E[payouts received] 365d"]
    for h in ("90d", "180d", "365d"):
        head += [f"{h} mean", f"{h} median", f"{h} p10", f"{h} P(>0)", f"{h} P(paid)"]
    return table(head + ["withdrawals (365d)", "mean trading days to 1st payout", "active accounts at 365d",
                         "P(exhausted)"], body)


def t_overfit() -> str:
    d = load("e19_overfitting")
    rows = d["E19_overfitting"]
    fresh = [r for r in rows if r["check"] == "fresh_seed"]
    inf = np.mean([r["inflation"] for r in fresh]) if fresh else 0.0
    body = [[r["product"], r["trades"], r["check"], f"{r['selected_net_seed_A']:,.0f}", f"{r['net_seed_B']:,.0f}",
             f"{r['inflation']:+,.0f}"] for r in sorted(rows, key=lambda r: -r["selected_net_seed_A"])[:40]]
    return (f"Configurations searched in E4: {d['configurations_searched_E4']}. Mean selection inflation on a fresh "
            f"seed: {inf:+,.1f} (currency units).\n\n" +
            table(["product", "trade model used", "check", "selected (seed A)", "re-run (seed B)", "inflation"], body))


def t_portfolio() -> str:
    rows = []
    for r in load("e11_portfolio")["E11_portfolio"]:
        cp = r["checkpoints"]
        rows.append([r["portfolio"], r["trades"], r["coupling"], money(r["budget_gbp"], "GBP"),
                     f"{money(r['net_mean'], 'GBP')} ± {r['net_se']:,.0f}", money(cp["63"]["mean"], "GBP"),
                     money(cp["126"]["mean"], "GBP"), money(r["net_median"], "GBP"), money(r["net_p10"], "GBP"),
                     pct(r["p_net_pos"]), pct(r["p_any_first_payout"]), pct(r["p_all_budgets_exhausted"]),
                     money(r["fees_mean"], "GBP")])
    return ("E11: ring-fenced sub-budgets per leg; means add exactly, the distribution is shown under an independent "
            "and a comonotone (rank-paired, pessimistic) coupling of the legs. Horizon 252 trading days.\n\n"
            + table(["portfolio", "trades", "coupling", "budget", "net 365d (mean ± s.e.)", "net 90d mean",
                     "net 180d mean", "median net", "p10 net", "P(net > 0)", "P(any first payout)",
                     "P(all budgets exhausted)", "fees paid"], rows))


STRATEGY_CARDS = {
    "S1_ORB30_EOD_full": ("Card A: S1 ORB30-EOD", "EMPIRICAL-UNVALIDATED",
                          ("long/short on 1st 1-min close beyond the 09:30-09:59 ET range (10:00-11:59), stop = opposite "
                          "side, exit stop or 15:55 ET; 1 trade/day")),
    "Z0c_zero_alpha_wide_cost": ("Card Z: ZA-1 zero-alpha benchmark", "STRUCTURAL BENCHMARK",
                                 "rule-based intraday entry, symmetric 1R stop / 1R target, 1 trade/day, no edge"),
}


def _gbp(x, cur):
    return None if x is None else (x / GBPUSD if cur == "USD" else x)


def decision_unknowns(p) -> tuple:
    """UNKNOWN/CONFLICTING rules that can change the decision. Two kinds are excluded, both conservatively:
    a missing reset price when the engine re-buys at the full list fee (a cheaper reset only helps), and
    evaluation-stage fields of a product that has no evaluation (instant / direct-funded)."""
    out = []
    for k in p.material_unknowns:
        if k.endswith("reset_fee") and p.reset_fee is None:
            continue
        if k.startswith("evaluation.") and not p.evaluation:
            continue
        out.append(k)
    return tuple(out)


def t_scorecard() -> str:
    """Mandatory scorecard (doc 16): every priced product x {Card A, Card Z} at the standard risk (k = 8),
    GBP 1,000 budget, 252 trading days. Recommendation tiers are computed here, never typed by hand."""
    prods, _ = all_products()
    pmap = {p.id: p for p in prods}
    e7 = {(r["product"], r["trades"]): r for r in load("e07_account_strategy")["E7_account_strategy"]}
    e2 = {(r["product"], r["trades"]): r for r in load("e01_e02_zero_alpha")["E2_budget_1000gbp"]}
    out, js = [], []
    for pid in sorted(priced_ids()):
        p = pmap[pid]
        disc = e7.get((pid, "S1_ORB30_EOD_discovery"))
        tight = e2.get((pid, "Z0t_zero_alpha_tight_cost"))
        rules_ok = not decision_unknowns(p) and not pid.startswith(CONFLICTING_AVAILABILITY)
        for tname, (card, grade, rules) in STRATEGY_CARDS.items():
            r = e7.get((pid, tname))
            if r is None:
                continue
            cur = r["currency"]
            pos = lambda x: x is not None and x["net"]["mean"] - 2 * x["net"]["se"] > 0
            fl = r["flags"]
            if r["fees"]["mean"] == 0 and r["p_exhausted"]["p"] == 1.0:
                rec = "NO PURCHASE: fee exceeds the GBP 1,000 budget"
            elif not rules_ok:
                rec = "NO PURCHASE: material rule UNKNOWN/CONFLICTING (" + ", ".join(decision_unknowns(p)) + (
                    "availability" if pid.startswith(CONFLICTING_AVAILABILITY) else "") + ")"
            elif not (fl["compliant"] and fl["feasible"]):
                rec = "NO PURCHASE: sizing " + ("non-compliant" if not fl["compliant"] else "infeasible")
            elif tname.startswith("S1"):
                rec = ("CONDITIONAL: needs measured costs + strategy validation" if pos(r) and pos(disc) else
                       "CONDITIONAL-WEAK: negative on discovery-period trades" if pos(r) else "NO PURCHASE: EV <= 0")
            else:
                rec = ("CONDITIONAL: needs measured costs <= break-even" if pos(r) and pos(tight) else
                       "CONDITIONAL-WEAK: negative at 0.061 R cost" if pos(r) else "NO PURCHASE: EV <= 0")
            cp = r["checkpoints"]
            dd = f"{p.funded.dd:,.0f} {p.funded.dd_type}" + (f" lock+{p.funded.dd_lock:,.0f}" if p.funded.dd_lock else "")
            row = {"firm": p.firm, "product": pid, "size": p.size, "currency": cur, "fee": p.fee,
                   "fee_gbp": _gbp(p.fee, cur), "funded_drawdown": dd, "instrument":
                   "US100.cash CFD" if p.firm == "FTMO" else "MNQ futures", "strategy": card, "rules": rules,
                   "risk": r["scenario"]["risk"]["eval_risk"], "p_eval_pass": r.get("p_eval_pass_per_attempt"),
                   "p_first_payout": r["p_first_payout"]["p"], "days_first_mean": r["days_to_first_payout_mean"],
                   "net90_gbp": _gbp(cp["63"]["net_mean"], cur), "net180_gbp": _gbp(cp["126"]["net_mean"], cur),
                   "net365_gbp": _gbp(r["net"]["mean"], cur), "net365_se_gbp": _gbp(r["net"]["se"], cur),
                   "p_exhausted": r["p_exhausted"]["p"], "evidence": grade, "recommendation": rec}
            js.append(row)
    tier = lambda x: (0 if x["recommendation"].startswith("CONDITIONAL:") else
                      1 if x["recommendation"].startswith("CONDITIONAL-WEAK") else 2)
    js.sort(key=lambda x: (tier(x), -x["net365_gbp"]))
    (RES / "scorecard.json").write_text(json.dumps(js, indent=1), encoding="utf-8")
    for i, x in enumerate(js, 1):
        out.append([i, x["firm"], x["product"], f"{CUR.get(x['currency'], '')}{x['size']:,.0f}",
                    money(x["fee_gbp"], "GBP"), x["funded_drawdown"], x["instrument"], x["strategy"], x["rules"],
                    f"{100 * x['risk']:.2f}%", pct(x["p_eval_pass"]), pct(x["p_first_payout"]),
                    "-" if x["days_first_mean"] is None else f"{x['days_first_mean']:.0f}",
                    money(x["net90_gbp"], "GBP"), money(x["net180_gbp"], "GBP"),
                    f"{money(x['net365_gbp'], 'GBP')} ± {x['net365_se_gbp']:,.0f}", pct(x["p_exhausted"]),
                    x["evidence"], x["recommendation"]])
    head = ["rank", "firm", "product", "size", "purchase cost (GBP)", "effective funded drawdown", "instrument",
            "strategy", "entry / exit", "risk / trade", "P(eval pass / attempt)", "P(first payout)",
            "mean trading days to 1st payout", "E[net] 90d", "E[net] 180d", "E[net] 365d (± MC s.e.)",
            "P(budget exhausted)", "evidence grade", "recommendation"]
    return ("**No strategy is VALIDATED, so no row is an executable purchase recommendation.** GBP 1,000 budget, "
            "re-buy on failure, standard risk (8 losses exhaust the first-stage allowance), 252 trading days; USD "
            f"converted at {GBPUSD}. Source: E7 (5,000 paths per cell) and E2 (Z0t gate).\n\n" + table(head, out))


def splice_scorecard() -> None:
    """Copy the generated scorecard into doc 16 between its markers, so the document never holds hand-typed numbers."""
    doc = HERE / "16_FINAL_ACCOUNT_STRATEGY_RANKINGS.md"
    begin, end = "<!-- SCORECARD:BEGIN (generated by build_reports.py) -->", "<!-- SCORECARD:END -->"
    if not doc.exists() or not (TAB / "scorecard.md").exists():
        return
    text = doc.read_text(encoding="utf-8")
    if begin in text and end in text:
        head, rest = text.split(begin, 1)
        _, tail = rest.split(end, 1)
        doc.write_text(head + begin + "\n\n" + (TAB / "scorecard.md").read_text(encoding="utf-8") + "\n" + end + tail,
                       encoding="utf-8")


def main() -> int:
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / "products.md").write_text(products_table(), encoding="utf-8")
    jobs = {
        "zero_alpha.md": t_zero_alpha,
        "risk_grid.md": t_risk_grid,
        "stage_risk.md": lambda: t_by("e05_stage_risk", "E5_stage_and_dynamic_risk", lambda r: r["risk"],
                                      extra=(["compliant"], lambda r: ["yes" if r["flags"]["compliant"] else "NO"])),
        "static_vs_trailing.md": lambda: table(["drawdown type", "trades", "risk"] + CORE, [
            [r["variant"], r["trades"], pct(r["scenario"]["risk"]["eval_risk"])] + row_core(r)
            for r in load("e06_static_vs_trailing")["E6_static_vs_trailing"]]),
        "account_strategy.md": t_compat,
        "payout_policy.md": lambda: t_by("e08_payout_policy", "E8_payout_policy", lambda r: r["payout_policy"]),
        "parallel.md": lambda: t_by("e09_parallel", "E9_sequential_vs_parallel", lambda r: r["business"]),
        "recycling.md": lambda: t_by("e10_recycling", "E10_recycling", lambda r: r["business"]),
        "portfolio.md": t_portfolio,
        "scorecard.md": t_scorecard,
        "costs.md": t_costs,
        "payout_reliability.md": lambda: t_by("e13_payout_reliability", "E13_payout_reliability",
                                              lambda r: r["business"]),
        "min_edge.md": t_min_edge,
        "budget.md": lambda: t_by("e15_e16_budget", "E15_E16_budget", lambda r: r["business"]),
        "degradation.md": lambda: t_by("e17_degradation", "E17_strategy_degradation", lambda r: r["trades"]),
        "rule_changes.md": lambda: t_by("e18_rule_changes", "E18_rule_changes", lambda r: r["business"]),
        "overfitting.md": t_overfit,
        "horizons.md": lambda: t_checkpoints("e20_long_term", "E20_long_term"),
    }
    for fname, fn in jobs.items():
        try:
            (TAB / fname).write_text(fn(), encoding="utf-8")
        except FileNotFoundError as exc:
            print("skip", fname, exc)
    splice_scorecard()
    print("tables written to", TAB)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
