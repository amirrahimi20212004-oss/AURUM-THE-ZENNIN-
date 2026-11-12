"""Conditional Mechanism Registry: one entry per conditional pattern worth remembering, positive or negative.

Entries are advisory knowledge for the Dynamic Relevance Engine. They can never place, size or block a trade: this
module has no order interface, and `environment_match` reports a favourable match ONLY for INDEPENDENTLY_VALIDATED
entries; every other entry is returned as information with `may_inform_decisions=False`.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REG_DIR = HERE / "mechanism_registry"
LEVELS = ("NOT_SUPPORTED", "OBSERVED_CORRELATION", "PLAUSIBLE_MECHANISM", "SUPPORTED_MECHANISM_DEV", "INDEPENDENTLY_VALIDATED")
EXPLANATIONS = ("trend_momentum", "volatility_expansion", "volatility_contraction", "liquidity_volume", "market_open",
                "macro_event_positioning", "cross_market", "time_of_day", "risk_premium", "institutional_constraint",
                "statistical_coincidence", "other")
REQUIRED = ("entry_id", "parent", "condition", "feature_definition", "economic_rationale", "competing_explanations",
            "supporting_evidence", "contradictory_evidence", "historical_performance", "validation_status",
            "failure_conditions", "markets", "horizons", "estimated_economic_value", "data_requirements", "limitations",
            "ledger_rows", "learned_at")
FORBIDDEN_KEYS = {"order", "action", "size", "position", "trade_signal", "execute"}


class RegistryError(ValueError):
    pass


def validate(e: dict) -> None:
    miss = [k for k in REQUIRED if k not in e]
    if miss:
        raise RegistryError(f"missing fields {miss}")
    if e["validation_status"] not in LEVELS:
        raise RegistryError("unknown validation_status")
    if FORBIDDEN_KEYS & set(e):
        raise RegistryError("registry entries cannot carry trading instructions")
    fd = e["feature_definition"]
    if not isinstance(fd, dict) or "avail_min" not in fd or "definition" not in fd:
        raise RegistryError("feature_definition needs definition and avail_min (point-in-time)")
    ex = e["competing_explanations"]
    if len(ex) < 2 or "statistical_coincidence" not in {x["kind"] for x in ex}:
        raise RegistryError("at least two competing explanations, one of them statistical_coincidence")
    for x in ex:
        if x["kind"] not in EXPLANATIONS or not x.get("falsification_test"):
            raise RegistryError("each explanation needs a known kind and a falsification test")
    if e["validation_status"] == "INDEPENDENTLY_VALIDATED" and not e.get("independent_evidence"):
        raise RegistryError("INDEPENDENTLY_VALIDATED requires independent_evidence (ledger role INDEPENDENT_CONFIRMATION)")


def save(e: dict) -> Path:
    validate(e)
    REG_DIR.mkdir(exist_ok=True)
    p = REG_DIR / f"{e['entry_id']}.json"
    json.dump(e, open(p, "w"), indent=1)
    return p


def load_all() -> list[dict]:
    out = []
    for p in sorted(REG_DIR.glob("*.json")) if REG_DIR.exists() else []:
        e = json.load(open(p))
        validate(e)
        out.append(e)
    return out


def environment_match(entries: list[dict], current: dict, as_of: str) -> list[dict]:
    """Which registry conditions does the current (point-in-time) environment satisfy? `current` maps feature names to
    values known at as_of; a condition is a dict {feature: [lo, hi]} or {feature: [allowed values]}."""
    out = []
    for e in entries:
        if e["learned_at"] > as_of:
            continue                                            # never visible before it was learned
        cond = e["condition"]
        ok = True
        for f, rule in cond.items():
            v = current.get(f)
            if v is None:
                ok = None
                break
            if isinstance(rule, list) and len(rule) == 2 and all(isinstance(r, (int, float)) for r in rule):
                ok = ok and (rule[0] <= v <= rule[1])
            else:
                ok = ok and (v in rule)
        validated = e["validation_status"] == "INDEPENDENTLY_VALIDATED"
        out.append(dict(entry_id=e["entry_id"], condition_holds=ok, validation_status=e["validation_status"],
                        favourable_environment_match=bool(ok) and validated, may_inform_decisions=validated,
                        effect="ADVISORY_ONLY", note=None if validated else "exploratory or development evidence: information only"))
    return out
