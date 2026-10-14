"""Product library.

* Futures firms: loaded from the 2026-10-12 verified rule set
  (``docs/evidence/prop-firm-payout-feasibility/plan_rules.json``) through that
  model's own ``compile_plan`` so unknown rules are refused exactly as before.
* Other products (FTMO, Lucid lines verified on 2026-10-14, ...): JSON files in
  ``configs/products/`` written from the 2026-10-14 official-source check.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .models import InvalidProduct, PayoutRules, Product, Stage

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREV = ROOT.parent / "prop-firm-payout-feasibility"
GBPUSD = 1.1188 / 0.84460  # ECB reference rates 2026-10-13 (USD 1.1188, GBP 0.84460 per EUR)

# Official-source spot-check 2026-10-14 (data/verified_products_2026-10-14.json): price changes since 2026-10-12
PRICE_UPDATES_2026_10_14 = {
    "FN-FLEX-50K": (141.99, 82.99), "FN-FLEX-100K": (273.99, 157.99), "FN-FLEX-150K": (490.99, 284.99),
    "TD-FAST-PASS-END-OF-DAY-100K": (350.0, None), "TD-FAST-PASS-END-OF-DAY-150K": (530.0, None),
}

STATUS_MAP = {  # 2026-10-12 evidence levels -> this programme's labels
    "VERIFIED": "VERIFIED", "SOURCED": "VERIFIED", "ADJUDICATED": "VERIFIED",
    "ADJUDICATED+ASSUMPTION": "ASSUMED", "ASSUMED": "ASSUMED",
    "CONTRADICTED": "CONFLICTING", "UNVERIFIED": "UNKNOWN",
}


def _prev_model():
    sys.path.insert(0, str(PREV))
    import payout_feasibility_model as m  # type: ignore

    return m


def _stage_from(sr, has_target: bool) -> Stage:
    return Stage(
        target=sr.target if has_target else None, dd=sr.dd, dd_type=sr.dd_type,
        dd_lock=sr.dd_lock, enforcement=sr.enforcement, dll=sr.dll, dll_type=sr.dll_type,
        consistency=sr.consistency if has_target else None, min_days=sr.min_days if has_target else 0,
        max_days=sr.max_days if has_target else None,
    )


def _max_payouts(text: str) -> int | None:
    m = re.search(r"(\d+)\s*(?:payouts?|withdrawals?)", text or "", re.IGNORECASE)
    return int(m.group(1)) if m else None


def load_futures_2026_10_12(pricing: str = "full") -> tuple[list[Product], dict[str, str]]:
    """Products from the 2026-10-12 rule set. Returns (products, refused id -> reason)."""
    m = _prev_model()
    data, plans = m.load_plans(PREV / "plan_rules.json")
    csv_rows = {}
    import csv

    with open(PREV / "rules_matrix.csv", newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            csv_rows[r["plan_id"]] = r
    out, refused = [], {}
    for p in plans:
        try:
            cp = m.compile_plan(p, pricing)
        except m.UnknownRule as exc:
            refused[p.id] = f"unknown rule(s): {exc}"
            continue
        pr = cp.payout
        row = csv_rows.get(p.id, {})
        status = {k: STATUS_MAP.get(v, "UNKNOWN") for k, v in p.raw.get("field_confidence", {}).items()}
        evaluation = (_stage_from(cp.evaluation, True),) if cp.has_eval else ()
        funded = _stage_from(cp.funded, False)
        funded = Stage(target=None, dd=funded.dd, dd_type=funded.dd_type, dd_lock=funded.dd_lock,
                       enforcement=funded.enforcement, dll=funded.dll, dll_type=funded.dll_type,
                       consistency=None, min_days=0, max_days=None)
        payout = PayoutRules(
            first_min_days=pr.min_cycle_days, cycle_days=max(pr.min_cycle_days, 1),
            min_qualifying_days=pr.min_qualifying_days, qualifying_min_profit=pr.qualifying_min_profit,
            buffer=pr.buffer, min_amount=pr.min_amount, max_amounts=(pr.max_first,), max_pct=pr.max_pct,
            splits=(pr.split,), post_payout=("locks_at_offset" if pr.post_payout != "unchanged" else "unchanged"),
            post_payout_offset=pr.post_payout_offset, processing_days=pr.processing_days,
            consistency=cp.funded.consistency, max_payouts=_max_payouts(row.get("max_payouts_before_live_or_cap", "")),
        )
        notes = [("2026-10-12 rule set: later payouts use the FIRST payout's cap and split (later terms not modelled; "
                 "usually conservative)"),
                 "forced live transitions and discretionary reviews are not modelled"]
        fee, reset = cp.fee, cp.reset_fee
        if p.id in PRICE_UPDATES_2026_10_14:
            fee, new_reset = PRICE_UPDATES_2026_10_14[p.id]
            reset = new_reset if new_reset is not None else reset
            notes.append("price updated from the 2026-10-14 official spot-check")
        out.append(Product(
            id=p.id, firm=p.firm, name=p.plan, size=float(p.size), currency="USD", fee=fee,
            evaluation=evaluation, funded=funded, payout=payout,
            category="one_step" if cp.has_eval else "instant", billing=cp.billing, reset_fee=reset,
            activation_fee=cp.activation_fee, funded_monthly_fee=cp.funded_monthly_fee, rule_status=status,
            sources=tuple(u.strip() for u in row.get("source_urls", "").split("|") if u.strip()),
            checked_on=str(data.get("date_checked", "2026-10-12")), notes=tuple(notes),
            unmodelled=tuple(cp.plan.unmodelled),
        ))
    return out, refused


def _stage_json(d: dict) -> Stage:
    return Stage(target=d.get("target"), dd=d["dd"], dd_type=d.get("dd_type", "static"), dd_lock=d.get("dd_lock"),
                 enforcement=d.get("enforcement", "realtime"), dll=d.get("dll"), dll_type=d.get("dll_type", "none"),
                 consistency=d.get("consistency"), min_days=int(d.get("min_days", 0)), max_days=d.get("max_days"))


PAYOUT_KEYS = {"first_min_days", "cycle_days", "min_qualifying_days", "qualifying_min_profit", "buffer", "min_amount",
               "max_amounts", "max_pct", "splits", "post_payout", "post_payout_offset", "processing_days", "consistency",
               "max_payouts", "refund_fee_on_first", "cycle_min_profits"}
STAGE_KEYS = {"target", "dd", "dd_type", "dd_lock", "enforcement", "dll", "dll_type", "consistency", "min_days", "max_days"}
PRODUCT_KEYS = {"id", "firm", "name", "size", "currency", "fee", "evaluation", "funded", "payout", "category", "billing",
                "reset_fee", "activation_fee", "funded_monthly_fee", "rule_status", "sources", "checked_on", "notes",
                "unmodelled"}


def load_json_product(path: Path) -> Product:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    pay = d["payout"]
    unknown = (set(d) - PRODUCT_KEYS) | (set(pay) - PAYOUT_KEYS) | {
        k for s in d.get("evaluation", []) + [d["funded"]] for k in s if k not in STAGE_KEYS}
    if unknown:
        raise InvalidProduct(f"{d.get('id')}: unrecognised configuration keys {sorted(unknown)}")
    prod = Product(
        id=d["id"], firm=d["firm"], name=d["name"], size=float(d["size"]), currency=d["currency"], fee=float(d["fee"]),
        evaluation=tuple(_stage_json(s) for s in d.get("evaluation", [])), funded=_stage_json(d["funded"]),
        payout=PayoutRules(
            first_min_days=int(pay["first_min_days"]), cycle_days=int(pay["cycle_days"]),
            min_qualifying_days=int(pay.get("min_qualifying_days", 0)),
            qualifying_min_profit=pay.get("qualifying_min_profit"), buffer=float(pay.get("buffer", 0.0)),
            min_amount=float(pay.get("min_amount", 0.0)), max_amounts=tuple(pay.get("max_amounts", [None])),
            max_pct=pay.get("max_pct"), splits=tuple(pay["splits"]), post_payout=pay.get("post_payout", "unchanged"),
            post_payout_offset=float(pay.get("post_payout_offset", 0.0)),
            cycle_min_profits=tuple(float(x) for x in pay.get("cycle_min_profits", [0.0])),
            processing_days=int(pay.get("processing_days", 1)), consistency=pay.get("consistency"),
            max_payouts=pay.get("max_payouts"), refund_fee_on_first=bool(pay.get("refund_fee_on_first", False))),
        category=d.get("category", "one_step"), billing=d.get("billing", "one_time"), reset_fee=d.get("reset_fee"),
        activation_fee=float(d.get("activation_fee", 0.0)), funded_monthly_fee=float(d.get("funded_monthly_fee", 0.0)),
        rule_status=d.get("rule_status", {}), sources=tuple(d.get("sources", [])), checked_on=d.get("checked_on", ""),
        notes=tuple(d.get("notes", [])), unmodelled=tuple(d.get("unmodelled", [])),
    )
    prod.validate()
    return prod


def load_json_products(directory: Path = ROOT / "configs" / "products") -> tuple[list[Product], dict[str, str]]:
    out, refused = [], {}
    for f in sorted(Path(directory).glob("*.json")):
        try:
            out.append(load_json_product(f))
        except (InvalidProduct, KeyError, TypeError) as exc:
            refused[f.stem] = str(exc)
    return out, refused


def all_products() -> tuple[list[Product], dict[str, str]]:
    a, ra = load_futures_2026_10_12()
    b, rb = load_json_products()
    return a + b, {**ra, **rb}
