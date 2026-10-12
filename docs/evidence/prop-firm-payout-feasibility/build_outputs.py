"""Build rules_matrix.csv and plan_rules.json from the saved evidence (stdlib only).

Inputs (beside this file):
  research_evidence.json  per firm: the researcher's structured extraction
                          (every claim with primary URL + verbatim quote) and
                          an independent verifier's per-item verdicts.
  adjudications.json      explicit, quote-backed decisions for values the
                          automatic mapping cannot settle (contradictions,
                          "none" vs "unknown", rule shapes). Each entry names
                          its basis; nothing is filled silently.

Outputs:
  rules_matrix.csv        one row per plan/account size (human-readable).
  plan_rules.json         machine inputs for payout_feasibility_model.py;
                          null = unknown/UNVERIFIED (the model refuses it).

Confidence per value:
  HIGH     researcher quoted it from a primary page AND the verifier
           independently CONFIRMED it on a primary page;
  MEDIUM   quoted from a primary page by one agent; the other could not
           confirm (UNCONFIRMABLE / not checked) and nobody contradicted it;
  CONTRADICTED  agents disagree and no adjudication settled it -> null;
  UNVERIFIED    no primary-source value -> null.

Run:  python3 build_outputs.py
"""

from __future__ import annotations

import csv
import fnmatch
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "research_evidence.json"
ADJUDICATIONS = HERE / "adjudications.json"  # optional manual overrides (applied last)
ADJ_EVIDENCE = (
    HERE / "adjudication_evidence.json"
)  # per-firm adjudication + independent audit
DATE_CHECKED = "2026-10-12"

FIRM_PREFIX = {
    "mff": "MFF",
    "fundednext": "FN",
    "tradeify": "TFY",
    "lucid": "LUCID",
    "tpt": "TPT",
    "tradeday": "TD",
    "purdia": "PURDIA",
}

SIZE_NUMERIC = [
    "price_full_usd",
    "price_displayed_usd",
    "activation_fee_usd",
    "reset_fee_usd",
    "funded_monthly_fee_usd",
    "eval_profit_target_usd",
    "eval_max_drawdown_usd",
    "eval_dd_lock_threshold_offset_usd",
    "eval_daily_loss_limit_usd",
    "funded_max_drawdown_usd",
    "funded_dd_lock_threshold_offset_usd",
    "funded_daily_loss_limit_usd",
    "payout_qualifying_day_min_profit_usd",
    "payout_buffer_usd",
    "payout_min_usd",
    "payout_max_first_usd",
]

# CSV claim columns, in brief order: (column, claim field names)
CLAIM_COLUMNS: List[Tuple[str, List[str]]] = [
    ("discount_terms", ["discount"]),
    ("recurring_billing_terms", ["recurring_billing"]),
    ("mandatory_costs", ["mandatory_costs", "commissions"]),
    ("drawdown_calculation_and_timing", ["drawdown_calculation", "drawdown_lock"]),
    ("daily_loss_limit_rule", ["daily_loss_limit"]),
    ("consistency_rule_eval", ["consistency_rule_eval"]),
    ("min_pass_days", ["min_pass_days"]),
    ("max_days", ["max_days"]),
    ("contract_limits", ["contract_limits"]),
    ("scaling_plan", ["scaling_plan"]),
    ("allowed_instruments", ["allowed_instruments"]),
    ("holding_overnight_weekend", ["holding_overnight_weekend"]),
    ("news_trading", ["news_trading"]),
    ("prohibited_strategies", ["prohibited_strategies"]),
    ("payout_risk_rules", ["payout_risk_rules"]),
    ("funded_drawdown_and_lock", ["funded_drawdown", "funded_drawdown_lock"]),
    ("funded_daily_loss_limit_rule", ["funded_daily_loss_limit"]),
    ("funded_consistency_rule", ["funded_consistency_rule"]),
    ("payout_frequency", ["payout_frequency"]),
    ("payout_min_days", ["payout_min_days"]),
    ("payout_daily_profit_threshold", ["payout_daily_profit_threshold"]),
    ("payout_buffer_rule", ["payout_buffer"]),
    ("payout_min_rule", ["payout_min"]),
    ("payout_max_rule_claims", ["payout_max"]),
    ("profit_split", ["profit_split"]),
    ("payout_cycle_reset", ["payout_cycle_reset"]),
    ("post_payout_drawdown", ["post_payout_drawdown"]),
    ("loss_recovery_requirement", ["loss_recovery_requirement"]),
    ("number_of_payouts", ["number_of_payouts"]),
    ("earnings_cap", ["earnings_cap"]),
    ("live_transition", ["live_transition"]),
    ("live_transition_economics", ["live_transition_economics"]),
    ("account_closure", ["account_closure"]),
    ("rule_change_discretion", ["rule_change_discretion"]),
    ("payout_processing_time", ["payout_processing_time"]),
    ("kyc_or_payout_review", ["kyc_or_payout_review"]),
]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def slug(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "-", text.upper()).strip("-")


def size_label(size: float) -> str:
    return f"{int(size) // 1000}K" if size >= 1000 else str(int(size))


def plan_id(firm_key: str, plan: str, size: float) -> str:
    return (
        f"{FIRM_PREFIX.get(firm_key, slug(firm_key))}-{slug(plan)}-{size_label(size)}"
    )


def parse_sizes(text: str) -> Optional[List[int]]:
    """'all' -> None (all sizes); '25K,50K' -> [25000, 50000]."""
    t = (text or "").strip().lower()
    if t in ("", "all", "all sizes", "n/a"):
        return None
    out = []
    for num, k in re.findall(r"\$?(\d[\d,]*(?:\.\d+)?)\s*(k)?", t):
        v = float(num.replace(",", ""))
        out.append(int(v * 1000 if k else v))
    return out or None


def claims_for(
    plan: Dict[str, Any], fields: List[str], size: int
) -> List[Dict[str, Any]]:
    out = []
    for c in plan.get("claims", []):
        if c["field"] not in fields:
            continue
        sizes = parse_sizes(c.get("sizes", "all"))
        if sizes is None or size in sizes:
            out.append(c)
    return out


def fmt_claims(cs: List[Dict[str, Any]]) -> str:
    parts = []
    for c in cs:
        prefix = "" if c["status"] == "VERIFIED" else f"{c['status']}: "
        parts.append(f"{prefix}{c['value']} [{c['url']}]")
    return " || ".join(parts)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


GENERIC_TOKENS = {"all", "configs", "config", "sizes", "plans", "plan", "the", "and"}


def _tokens(s: str) -> set:
    return set(re.findall(r"[a-z0-9]+", (s or "").lower())) - GENERIC_TOKENS


def plan_match_score(verifier_plan: str, plan: str) -> int:
    """2 = same plan name, 1 = verifier names a subset of the plan's words
    (e.g. 'Trading Test -> PRO', 'LucidFlex (all configs)'), 0 = all plans,
    -1 = different plan."""
    if norm(verifier_plan) == norm(plan):
        return 2
    vt = _tokens(verifier_plan)
    if not vt:
        return 0
    return 1 if vt <= _tokens(plan) else -1


def checks_for(ver: Optional[Dict[str, Any]], plan: str) -> List[Dict[str, Any]]:
    if not ver:
        return []
    out = []
    for c in ver.get("checks", []):
        score = plan_match_score(c.get("plan", ""), plan)
        if score >= 0:
            out.append(dict(c, _plan_score=score))
    return out


def verdict_for(
    checks: List[Dict[str, Any]], field: str, size: Optional[int]
) -> Optional[Dict[str, Any]]:
    """Find the verifier check for a field (and size, if given)."""
    best = None
    for c in checks:
        item = c.get("item", "")
        if not re.search(rf"(?<![a-z_]){re.escape(field)}(?![a-z_])", item):
            continue
        sizes = parse_sizes(item.split(".")[0]) if "." in item else None
        if size is not None and sizes is not None and size not in sizes:
            continue
        # Prefer the most specific (size-qualified) and the most severe verdict.
        rank = {"CONTRADICTED": 3, "CONFIRMED": 2, "UNCONFIRMABLE": 1}.get(
            c.get("verdict"), 0
        )
        key = (c.get("_plan_score", 0), sizes is not None, rank)
        if best is None or key > best[0]:
            best = (key, c)
    return best[1] if best else None


# Evidence levels for one model input:
#   VERIFIED     researcher quoted it from a primary page AND the independent
#                verifier CONFIRMED it on a primary page
#   SOURCED      quoted from a primary page by one agent; not contradicted
#   ADJUDICATED  settled by an explicit quote-backed decision (adjudications.json)
#   ADJUDICATED+ASSUMPTION / ASSUMED  conservative approximation or default
#   CONTRADICTED / UNVERIFIED  -> value withheld (null), plan refused
STRICT_OK = ("VERIFIED", "SOURCED", "ADJUDICATED")


def confidence(value: Any, verdict: Optional[Dict[str, Any]], row_status: str) -> str:
    if value is None:
        return "UNVERIFIED"
    if verdict is not None:
        v = verdict.get("verdict")
        if v == "CONTRADICTED":
            return "CONTRADICTED"
        if v == "CONFIRMED":
            return "VERIFIED"
    return "SOURCED" if row_status != "UNVERIFIED" else "UNVERIFIED"


def _audited_entries(rec: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Apply the independent audit to one firm's adjudication.

    OK -> keep; WRONG / NOT_CONSERVATIVE with a corrected value -> use the
    auditor's value and quote; UNSUPPORTED (or WRONG without a value) ->
    the value reverts to unknown (null). Auditor-found entries are added
    at MEDIUM confidence (single agent).
    """
    adj, aud = rec.get("adjudication") or {}, rec.get("audit") or {}
    verdicts = {(v["plan_id_pattern"], v["path"]): v for v in aud.get("verdicts", [])}
    out = []
    for e in adj.get("entries", []):
        e = dict(e)
        v = verdicts.get((e["plan_id_pattern"], e["path"]))
        if v is None:
            e["audit"] = "NOT_AUDITED"
            e["confidence"] = "MEDIUM"
        elif v["verdict"] == "OK":
            e["audit"] = "OK"
        elif (
            v["verdict"] in ("WRONG", "NOT_CONSERVATIVE")
            and v.get("corrected_value") is not None
        ):
            e.update(
                value=v["corrected_value"],
                basis=f"audit {v['verdict']}: {v['reason']}",
                url=v.get("url") or e["url"],
                quote=v.get("quote") or e["quote"],
                confidence="MEDIUM",
                audit=v["verdict"],
            )
        else:
            e.update(
                value=None,
                basis=f"audit {v['verdict']}: {v['reason']}",
                audit=v["verdict"],
            )
        out.append(e)
    for m in aud.get("missed", []):
        m = dict(m, audit="AUDITOR_FOUND", confidence="MEDIUM")
        out.append(m)
    return out


def load_adjudications() -> Dict[str, Dict[str, Dict[str, Any]]]:
    """pattern -> path -> entry, from audited adjudications then manual overrides."""
    merged: Dict[str, Dict[str, Dict[str, Any]]] = {}
    if ADJ_EVIDENCE.exists():
        for rec in json.loads(ADJ_EVIDENCE.read_text(encoding="utf-8"))["firms"]:
            for e in _audited_entries(rec):
                merged.setdefault(e["plan_id_pattern"], {})[e["path"]] = e
    if ADJUDICATIONS.exists():
        data = json.loads(ADJUDICATIONS.read_text(encoding="utf-8"))
        for k, v in data.items():
            if not k.startswith("_"):
                merged.setdefault(k, {}).update(v)
    return merged


def extra_unmodelled(pid: str) -> List[str]:
    if not ADJ_EVIDENCE.exists():
        return []
    out = []
    for rec in json.loads(ADJ_EVIDENCE.read_text(encoding="utf-8"))["firms"]:
        for x in (rec.get("adjudication") or {}).get("extra_unmodelled", []):
            if fnmatch.fnmatch(pid, x["plan_id_pattern"]):
                out.append(x["rule"])
    return out


def adjudicated(
    adj: Dict[str, Dict[str, Dict[str, Any]]], pid: str
) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    # least specific first, so narrower patterns (and exact ids) win
    for pattern in sorted(
        adj, key=lambda p: (p.count("*") == 0, len(p.replace("*", "")))
    ):
        if fnmatch.fnmatch(pid, pattern):
            out.update(adj[pattern])
    # exact ids win over wildcards
    if pid in adj:
        out.update(adj[pid])
    return out


# ---------------------------------------------------------------------------
# model mapping
# ---------------------------------------------------------------------------

# model path -> (source, key). source "size" = sizes[] row, "rules" = model_rules.
MODEL_MAP: List[Tuple[str, str, str]] = [
    ("costs.eval_fee_full", "size", "price_full_usd"),
    ("costs.eval_fee_displayed", "size", "price_displayed_usd"),
    ("costs.billing", "size", "billing"),
    ("costs.reset_fee", "size", "reset_fee_usd"),
    ("costs.activation_fee", "size", "activation_fee_usd"),
    ("costs.funded_monthly_fee", "size", "funded_monthly_fee_usd"),
    ("evaluation.present", "rules", "has_evaluation"),
    ("evaluation.profit_target", "size", "eval_profit_target_usd"),
    ("evaluation.max_drawdown", "size", "eval_max_drawdown_usd"),
    ("evaluation.drawdown_type", "rules", "eval_drawdown_type"),
    ("evaluation.drawdown_lock_offset", "size", "eval_dd_lock_threshold_offset_usd"),
    ("evaluation.daily_loss_limit", "size", "eval_daily_loss_limit_usd"),
    ("evaluation.daily_loss_type", "rules", "eval_daily_loss_type"),
    ("evaluation.consistency_max_day_share", "rules", "eval_consistency_max_day_share"),
    ("evaluation.min_days", "rules", "eval_min_trading_days"),
    ("evaluation.max_trading_days", "rules", "eval_max_calendar_days"),
    ("funded.max_drawdown", "size", "funded_max_drawdown_usd"),
    ("funded.drawdown_type", "rules", "funded_drawdown_type"),
    ("funded.drawdown_lock_offset", "size", "funded_dd_lock_threshold_offset_usd"),
    ("funded.daily_loss_limit", "size", "funded_daily_loss_limit_usd"),
    ("funded.daily_loss_type", "rules", "funded_daily_loss_type"),
    ("funded.consistency_max_day_share", "rules", "funded_consistency_max_day_share"),
    ("payout.min_cycle_days", "rules", "payout_min_trading_days_per_cycle"),
    ("payout.min_qualifying_days", "rules", "payout_min_qualifying_days"),
    (
        "payout.qualifying_day_min_profit",
        "size",
        "payout_qualifying_day_min_profit_usd",
    ),
    ("payout.buffer", "size", "payout_buffer_usd"),
    ("payout.min_amount", "size", "payout_min_usd"),
    ("payout.max_first_amount", "size", "payout_max_first_usd"),
    ("payout.max_pct_of_profit", "rules", "payout_max_pct_of_balance_profit"),
    ("payout.trader_split_first", "rules", "profit_split_trader_first_payout"),
    ("payout.post_payout_threshold", "rules", "post_payout_threshold_rule"),
    ("payout.processing_business_days", "rules", "payout_processing_business_days"),
]


def set_path(d: Dict[str, Any], path: str, value: Any) -> None:
    node = d
    parts = path.split(".")
    for p in parts[:-1]:
        node = node.setdefault(p, {})
    node[parts[-1]] = value


LEVELS = (
    "VERIFIED",
    "SOURCED",
    "ADJUDICATED",
    "ADJUDICATED+ASSUMPTION",
    "ASSUMED",
    "CONTRADICTED",
    "UNVERIFIED",
)


def applicable_paths(mp: Dict[str, Any]) -> List[str]:
    """Model inputs that apply to this plan (no evaluation fields for
    instant-funded plans; reset fee is optional)."""
    no_eval = mp.get("evaluation", {}).get("present") is False
    out = []
    for path in mp["field_confidence"]:
        if path == "costs.reset_fee":
            continue
        if no_eval and path.startswith("evaluation.") and path != "evaluation.present":
            continue
        if no_eval and path == "costs.eval_fee_displayed":
            continue
        out.append(path)
    return out


def model_refusals(mp: Dict[str, Any]) -> Tuple[str, str]:
    """The model's own verdict: (normal-mode refusal, strict-mode refusal)."""
    import copy

    from payout_feasibility_model import Plan, UnknownRule, compile_plan

    res = []
    for strict in (False, True):
        p = Plan(
            id=mp["id"],
            firm=mp["firm"],
            plan=mp["plan"],
            size=mp["size"],
            raw=copy.deepcopy(mp),
        )
        try:
            compile_plan(p, "full", strict)
            res.append("")
        except UnknownRule as e:
            res.append(str(e))
    return res[0], res[1]


def build_model_plan(
    firm_key: str,
    firm: str,
    plan: Dict[str, Any],
    row: Dict[str, Any],
    checks: List[Dict[str, Any]],
    adj: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    size = int(row["account_size_usd"])
    pid = plan_id(firm_key, plan["plan"], size)
    rules = plan["model_rules"]
    out: Dict[str, Any] = {"id": pid, "firm": firm, "plan": plan["plan"], "size": size}
    conf: Dict[str, str] = {}
    basis: Dict[str, str] = {}
    for path, src, key in MODEL_MAP:
        raw = row.get(key) if src == "size" else rules.get(key)
        if raw in ("unknown", "other"):
            raw = None
        verdict = verdict_for(checks, key, size if src == "size" else None)
        c = confidence(raw, verdict, row.get("status", ""))
        value = raw if c in ("VERIFIED", "SOURCED") else None
        set_path(out, path, value)
        conf[path] = c
    assumptions: List[str] = []
    # Mechanical conversions from explicit researcher values (never from silence).
    for stage in ("evaluation", "funded"):
        st = out.get(stage, {})
        prefix = "eval" if stage == "evaluation" else "funded"
        if (
            rules.get(f"{prefix}_daily_loss_type") == "none"
            and st.get("daily_loss_limit") is None
        ):
            st["daily_loss_limit"] = "none"
            conf[f"{stage}.daily_loss_limit"] = conf.get(
                f"{stage}.daily_loss_type", "SOURCED"
            )
            basis[f"{stage}.daily_loss_limit"] = "daily_loss_type explicitly 'none'"
        if (
            st.get("drawdown_type") == "static"
            and st.get("drawdown_lock_offset") is None
        ):
            st["drawdown_lock_offset"] = "none"
            conf[f"{stage}.drawdown_lock_offset"] = conf.get(
                f"{stage}.drawdown_type", "SOURCED"
            )
            basis[f"{stage}.drawdown_lock_offset"] = (
                "static drawdown has no trailing lock"
            )
        if f"{stage}.drawdown_enforcement" not in adj:
            st["drawdown_enforcement"] = "realtime"
            conf[f"{stage}.drawdown_enforcement"] = "ASSUMED"
            assumptions.append(
                f"{stage} drawdown assumed enforced in real time on intraday equity (stricter case)"
            )
    ev = out.get("evaluation", {})
    if isinstance(ev.get("max_trading_days"), (int, float)):
        ev["max_trading_days"] = int(ev["max_trading_days"] * 5 // 7)
        basis["evaluation.max_trading_days"] = (
            "calendar-day limit converted to trading days (x5/7)"
        )
    for path, a in adj.items():
        set_path(out, path, a.get("value"))
        if a.get("value") is None:
            conf[path] = "UNVERIFIED"
        elif a.get("assumption"):
            conf[path] = "ADJUDICATED+ASSUMPTION"
        else:
            conf[path] = "ADJUDICATED"
        basis[path] = a.get("basis", "")
    if out.get("evaluation", {}).get("present") is False:
        out["evaluation"] = {"present": False}
    out["field_confidence"] = conf
    out["adjudicated"] = basis
    out["unmodelled_rules"] = list(
        rules.get("rules_not_representable", [])
    ) + extra_unmodelled(pid)
    out["assumptions"] = sorted(
        set(assumptions)
        | {a["assumption"] for a in adj.values() if a.get("assumption")}
    )
    out["source_urls"] = row.get("source_urls", [])
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main() -> None:
    evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    adj_all = load_adjudications()
    rows: List[Dict[str, Any]] = []
    model_plans: List[Dict[str, Any]] = []
    for firm_rec in evidence["firms"]:
        res, ver = firm_rec.get("research"), firm_rec.get("verification")
        if not res:
            continue
        for plan in res["plans"]:
            checks = checks_for(ver, plan["plan"])
            for sz in plan["sizes"]:
                size = int(sz["account_size_usd"])
                pid = plan_id(firm_rec["key"], plan["plan"], size)
                adj = adjudicated(adj_all, pid)
                mp = build_model_plan(
                    firm_rec["key"], res["firm"], plan, sz, checks, adj
                )
                model_plans.append(mp)
                conf = mp["field_confidence"]
                refused, strict_refused = model_refusals(mp)
                applicable = applicable_paths(mp)
                levels = [conf.get(k, "UNVERIFIED") for k in applicable]
                counts = {lv: levels.count(lv) for lv in LEVELS}
                n = len(levels)
                share = f"{round(100 * counts['VERIFIED'] / n)}% of {n} model inputs dual-verified"
                approx = counts["ADJUDICATED+ASSUMPTION"] + counts["ASSUMED"]
                if refused:
                    src_conf = f"LOW: plan refused, model inputs unknown ({share})"
                elif strict_refused:
                    src_conf = f"MEDIUM: {share}; {approx} rest on stated conservative approximations"
                elif counts["VERIFIED"] >= 0.8 * n:
                    src_conf = f"HIGH: {share}; no approximations"
                else:
                    src_conf = (
                        f"MEDIUM: {share}; rest primary-quoted, no approximations"
                    )
                vcounts = {"CONFIRMED": 0, "CONTRADICTED": 0, "UNCONFIRMABLE": 0}
                for c in checks:
                    sizes = (
                        parse_sizes(c.get("item", "").split(".")[0])
                        if "." in c.get("item", "")
                        else None
                    )
                    if sizes is None or size in sizes:
                        vcounts[c.get("verdict", "UNCONFIRMABLE")] = (
                            vcounts.get(c.get("verdict"), 0) + 1
                        )

                def val(key: str, path: str, adj=adj, sz=sz, conf=conf) -> Any:
                    a = adj.get(path)
                    if a is not None:
                        return (
                            a.get("value")
                            if a.get("value") is not None
                            else "UNVERIFIED"
                        )
                    v = sz.get(key)
                    if conf.get(path) == "CONTRADICTED":
                        return f"CONTRADICTED ({v})"
                    return "UNVERIFIED" if v is None else v

                row = {
                    "plan_id": pid,
                    "firm": res["firm"],
                    "plan": plan["plan"],
                    "account_size_usd": size,
                    "date_checked": DATE_CHECKED,
                    "source_confidence": src_conf,
                    "model_inputs_by_evidence": " ".join(
                        f"{lv}={counts[lv]}" for lv in LEVELS if counts[lv]
                    ),
                    "strict_mode": (
                        "refused: " + strict_refused if strict_refused else "accepted"
                    ),
                    "verifier_confirmed_contradicted_unconfirmable": f"{vcounts['CONFIRMED']}/{vcounts['CONTRADICTED']}/{vcounts['UNCONFIRMABLE']}",
                    "source_urls": " | ".join(sz.get("source_urls", [])),
                    "entry_price_full_usd": val(
                        "price_full_usd", "costs.eval_fee_full"
                    ),
                    "entry_price_displayed_usd": val(
                        "price_displayed_usd", "costs.eval_fee_displayed"
                    ),
                    "displayed_discount": sz.get("displayed_discount", ""),
                    "billing": sz.get("billing", ""),
                    "activation_fee_usd": val(
                        "activation_fee_usd", "costs.activation_fee"
                    ),
                    "reset_fee_usd": val("reset_fee_usd", "costs.reset_fee"),
                    "funded_monthly_fee_usd": val(
                        "funded_monthly_fee_usd", "costs.funded_monthly_fee"
                    ),
                    "other_mandatory_costs": sz.get("other_mandatory_costs", ""),
                    "eval_profit_target_usd": val(
                        "eval_profit_target_usd", "evaluation.profit_target"
                    ),
                    "eval_max_drawdown_usd": val(
                        "eval_max_drawdown_usd", "evaluation.max_drawdown"
                    ),
                    "eval_drawdown_type": mp.get("evaluation", {}).get(
                        "drawdown_type", "n/a"
                    ),
                    "eval_dd_lock_threshold_offset_usd": val(
                        "eval_dd_lock_threshold_offset_usd",
                        "evaluation.drawdown_lock_offset",
                    ),
                    "eval_daily_loss_limit_usd": val(
                        "eval_daily_loss_limit_usd", "evaluation.daily_loss_limit"
                    ),
                    "eval_max_contracts": sz.get("eval_max_contracts", ""),
                    "funded_max_drawdown_usd": val(
                        "funded_max_drawdown_usd", "funded.max_drawdown"
                    ),
                    "funded_drawdown_type": mp.get("funded", {}).get("drawdown_type"),
                    "funded_dd_lock_threshold_offset_usd": val(
                        "funded_dd_lock_threshold_offset_usd",
                        "funded.drawdown_lock_offset",
                    ),
                    "funded_daily_loss_limit_usd": val(
                        "funded_daily_loss_limit_usd", "funded.daily_loss_limit"
                    ),
                    "funded_max_contracts": sz.get("funded_max_contracts", ""),
                    "scaling": sz.get("scaling", ""),
                    "payout_qualifying_day_min_profit_usd": val(
                        "payout_qualifying_day_min_profit_usd",
                        "payout.qualifying_day_min_profit",
                    ),
                    "payout_buffer_usd": val("payout_buffer_usd", "payout.buffer"),
                    "payout_min_usd": val("payout_min_usd", "payout.min_amount"),
                    "payout_max_first_usd": val(
                        "payout_max_first_usd", "payout.max_first_amount"
                    ),
                    "payout_max_rule": sz.get("payout_max_rule", ""),
                    "trader_split_first_payout": mp.get("payout", {}).get(
                        "trader_split_first"
                    ),
                    "max_payouts_before_live_or_cap": plan["model_rules"].get(
                        "max_payouts_before_live_or_cap"
                    ),
                }
                for col, fields in CLAIM_COLUMNS:
                    row[col] = (
                        fmt_claims(claims_for(plan, fields, size)) or "UNVERIFIED"
                    )
                row["unmodelled_rules"] = " || ".join(mp["unmodelled_rules"])
                row["model_inputs_unknown"] = refused
                row["notes"] = sz.get("notes", "")
                rows.append(row)

    with open(HERE / "rules_matrix.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (HERE / "plan_rules.json").write_text(
        json.dumps(
            {
                "date_checked": DATE_CHECKED,
                "note": "Generated by build_outputs.py from research_evidence.json + adjudications.json. null = unknown/UNVERIFIED; 'none' = rule absent per primary source.",
                "plans": model_plans,
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    print(
        f"rules_matrix.csv: {len(rows)} rows; plan_rules.json: {len(model_plans)} plans"
    )


if __name__ == "__main__":
    main()
