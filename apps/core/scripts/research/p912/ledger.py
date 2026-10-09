"""P912 Phase 3-4 — the demo execution ledger: schema, helper and analysis.

    python3 ledger.py template                 -> writes the empty ledger (header only)
    python3 ledger.py signal <mt5_m1.csv> <YYYY-MM-DD> [--server-tz Europe/Athens]
                                               -> H1 direction, D20 and stop distance for that session
    python3 ledger.py analyse                  -> cost_results.json + decision (01-preregistration C)

The ledger holds RAW observations only (what the terminal showed); every
derived number is computed here and written to cost_results.json. A field
that could not be observed is the literal string UNKNOWN; it is never
read as zero, and a row with an UNKNOWN cost component has an UNKNOWN
total. Rows with status MISSED or NO_SIGNAL are counted, never imputed.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import costs as C  # noqa: E402, N812

EV = HERE.parents[5] / "docs" / "evidence" / "p912"
LEDGER = EV / "03-demo-execution-ledger.csv"
ET = ZoneInfo("America/New_York")
UNKNOWN = "UNKNOWN"
FIELDS = [
    "session_date", "instrument", "status", "missed_reason",
    "market_tz", "open_et", "close_et", "server_tz",
    "signal_ts_utc", "signal_open_0930", "signal_close_0934", "direction",
    "d20_points", "stop_points", "requested_lots", "filled_lots", "point_value", "fx_to_account",
    "entry_order_type", "entry_submit_ts_utc", "entry_bid", "entry_ask",
    "entry_fill_price", "entry_fill_ts_utc", "entry_rejections",
    "stop_level", "exit_kind", "exit_submit_ts_utc", "exit_bid", "exit_ask",
    "exit_fill_price", "exit_fill_ts_utc", "exit_rejections",
    "commission_ccy", "swap_ccy", "account_ccy",
    "rules_followed", "anomalies", "source_files", "source_sha256",
]
REQUIRED_COST = ["entry_bid", "entry_ask", "entry_fill_price", "exit_bid", "exit_ask",
                 "exit_fill_price", "commission_ccy", "stop_points", "filled_lots"]
INSTRUMENTS = ("US500.cash", "US100.cash")


def template():
    if LEDGER.exists() and len(LEDGER.read_text().splitlines()) > 1:
        raise SystemExit("ledger already has observations; refusing to overwrite")
    with LEDGER.open("w", newline="") as f:
        csv.writer(f).writerow(FIELDS)


def _num(x):
    return None if x in (None, "", UNKNOWN) else float(x)


def row_cost(r):
    """Cost breakdown for one RECORDED row (see costs.breakdown)."""
    d = r["direction"].lower()
    entry_side, exit_side = ("buy", "sell") if d in ("long", "buy", "+1", "1") else ("sell", "buy")
    rt = C.RoundTrip(
        entry=C.Fill(entry_side, _num(r["entry_fill_price"]), _num(r["entry_bid"]), _num(r["entry_ask"]), None),
        exit=C.Fill(exit_side, _num(r["exit_fill_price"]), _num(r["exit_bid"]), _num(r["exit_ask"]), None),
        lots=_num(r["filled_lots"]) or 0.0, point_value=_num(r["point_value"]) or 1.0,
        fx=_num(r["fx_to_account"]) or 1.0, commission_ccy=_num(r["commission_ccy"]) or 0.0,
        stop_points=_num(r["stop_points"]) or float("nan"), stop_exit=r["exit_kind"] == "stop")
    if any(_num(r[k]) is None for k in ("entry_fill_price", "exit_fill_price", "filled_lots",
                                         "commission_ccy", "stop_points")):
        return {"status": UNKNOWN}
    return C.breakdown(rt)


def boot_ci(xs, reps=5000, seed=912, q=(0.05, 0.95)):
    rng = random.Random(seed)
    ms = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(reps))
    return [ms[int(q[0] * reps)], ms[int(q[1] * reps) - 1]]


def decide(pooled, per_inst, be, unknown_share):
    """01-preregistration C, verbatim."""
    n = len(pooled)
    if n < 16 or any(len(per_inst.get(i, [])) < 8 for i in INSTRUMENTS) or unknown_share > 0.20:
        return "INSUFFICIENT DATA"
    lo, hi = boot_ci(pooled)
    if lo > be:
        return "TERMINATE H1"
    med = {i: sorted(v)[len(v) // 2] for i, v in per_inst.items()}
    if hi < min(1.0, be / 2) and all(m < be / 2 for m in med.values()):
        return "COST FEASIBILITY PASSED - EDGE UNVALIDATED"
    return "INCONCLUSIVE"


def analyse(path=LEDGER, be=None):
    if be is None:
        be = json.loads((EV / "breakeven_repaired.json").read_text())["BE_frozen_rule_bp"]
    rows = list(csv.DictReader(path.open())) if path.exists() else []
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    rec = [r for r in rows if r["status"] == "RECORDED"]
    out_rows, pooled, per = [], [], {}
    unknown = 0
    for r in rec:
        b = row_cost(r)
        unknown += any(r.get(k, UNKNOWN) == UNKNOWN for k in REQUIRED_COST)
        out_rows.append({"session_date": r["session_date"], "instrument": r["instrument"], **b})
        if b.get("status") == "MEASURED":
            pooled.append(b["total_bp"])
            per.setdefault(r["instrument"], []).append(b["total_bp"])
    share = unknown / len(rec) if rec else 1.0
    res = {"break_even_bp": be, "rows_by_status": counts, "recorded": len(rec),
           "measured_round_trips": len(pooled), "unknown_share": share,
           "decision": decide(pooled, per, be, share), "rows": out_rows}
    if pooled:
        s = sorted(pooled)
        res["pooled_bp"] = {"mean": sum(s) / len(s), "median": s[len(s) // 2], "max": s[-1],
                            "ci90_mean": boot_ci(s) if len(s) > 1 else None}
        res["per_instrument_bp"] = {i: {"n": len(v), "mean": sum(v) / len(v),
                                        "median": sorted(v)[len(v) // 2], "max": max(v)}
                                    for i, v in per.items()}
    return res


def signal(mt5_csv, day, server_tz="Europe/Athens"):
    """H1's direction, D20 and stop distance from an MT5 M1 export
    (<DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> ..., server time)."""
    stz = ZoneInfo(server_tz)
    bars = {}
    with open(mt5_csv) as f:
        rd = csv.reader(f, delimiter="\t")
        next(rd)
        for row in rd:
            ts = datetime.strptime(f"{row[0]} {row[1]}", "%Y.%m.%d %H:%M:%S").replace(tzinfo=stz)
            bars[ts.astimezone(UTC)] = tuple(float(x) for x in row[2:6])

    def session(d):
        o = datetime.combine(d, time(9, 30), tzinfo=ET).astimezone(UTC)
        out = [bars.get(o + timedelta(minutes=i)) for i in range(390)]
        return out if all(out) else None
    days = sorted({k.astimezone(ET).date() for k in bars if k.astimezone(ET).date() < day})
    prior = []
    for d in reversed(days):
        s = session(d)
        if s:
            prior.append(max(b[1] for b in s) - min(b[2] for b in s))
        if len(prior) == 20:
            break
    today = session(day)
    first = [bars.get(datetime.combine(day, time(9, 30 + i), tzinfo=ET).astimezone(UTC)) for i in range(5)]
    if not all(first) or len(prior) < 20:
        return {"direction": UNKNOWN, "d20_points": UNKNOWN, "stop_points": UNKNOWN,
                "reason": "missing bars or < 20 prior complete sessions", "today_complete": bool(today)}
    move = first[4][3] - first[0][0]
    d20 = sum(prior) / 20
    return {"direction": "long" if move > 0 else "short" if move < 0 else "NO_SIGNAL",
            "d20_points": d20, "stop_points": 0.5 * d20}


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "template":
        template()
    elif cmd == "signal":
        tz = sys.argv[sys.argv.index("--server-tz") + 1] if "--server-tz" in sys.argv else "Europe/Athens"
        print(json.dumps(signal(sys.argv[2], date.fromisoformat(sys.argv[3]), tz), indent=1))
    elif cmd == "analyse":
        r = analyse()
        (EV / "cost_results.json").write_text(json.dumps(r, indent=1))
        print({k: v for k, v in r.items() if k != "rows"})
