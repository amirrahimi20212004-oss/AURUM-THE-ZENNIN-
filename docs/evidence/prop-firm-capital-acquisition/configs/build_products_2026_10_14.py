"""Write configs/products/*.json from the 2026-10-14 official-source verification.

Source of every value: verified_products_2026-10-14.json (official firm pages, fetched 2026-10-14; URL and
verbatim quote per field; kept with the deliverables as data/verified_products_2026-10-14.json).
Conventions (labelled ASSUMED where not stated by the firm):
* FTMO publishes fees in EUR only; GBP fee = EUR x 0.84460 (ECB 2026-10-13). The GBP checkout price is UNKNOWN.
* 14 calendar days ~ 10 trading days. Payout processing time is not published by FTMO or Lucid: 2 trading days.
* Lucid prices are UNKNOWN (the site blocked automated access): the fee is set to 0 and the product is used only
  to compute the break-even (maximum economic) fee; it can never receive a purchase recommendation.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "products"
EURGBP = 0.84460
CHECKED = "2026-10-14"
FTMO_SRC = ["https://ftmo.com/en/trading-objectives/", "https://ftmo.com/en/faq/", "https://ftmo.com/en/1-step-challenge/",
            "https://ftmo.com/en/instant-account/", "https://ftmo.com/en/forbidden-trading-practices/"]
LUCID_SRC = ["https://support.lucidtrading.com/ (help centre collections LucidPro / LucidFlex / LucidDaily / LucidDirect)"]

FTMO_2STEP = {10_000: 89, 20_000: 250, 35_000: 345, 70_000: 540, 140_000: 1080}  # GBP account sizes -> EUR list fee
FTMO_1STEP = {10_000: 79, 20_000: 199, 35_000: 319, 70_000: 499, 140_000: 999}
FTMO_INSTANT = {4_000: 169, 8_000: 339, 20_000: 749, 35_000: 1499, 70_000: 2999}
FTMO_DEALS = {("2step", 70_000): 439, ("1step", 70_000): 399}


def stage(target, dd, dd_type="static", dll=None, dll_type="none", lock=None, cons=None, min_days=0):
    return {"target": target, "dd": dd, "dd_type": dd_type, "dd_lock": lock, "enforcement": "realtime", "dll": dll,
            "dll_type": dll_type, "consistency": cons, "min_days": min_days, "max_days": None}


def write(d):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{d['id']}.json").write_text(json.dumps(d, indent=1), encoding="utf-8")


def ftmo():
    common_status = {"price_eur": "VERIFIED", "price_gbp": "ASSUMED", "targets": "VERIFIED", "daily_loss": "VERIFIED",
                     "max_loss": "VERIFIED", "min_days": "VERIFIED", "split": "VERIFIED", "first_payout": "VERIFIED",
                     "payout_cycle": "VERIFIED", "payout_processing_days": "ASSUMED", "reset_fee": "UNKNOWN"}
    for size, eur in FTMO_2STEP.items():
        write({"id": f"FTMO-2STEP-GBP-{size // 1000}K", "firm": "FTMO", "name": "FTMO Challenge 2-Step (GBP account)",
               "size": size, "currency": "GBP", "fee": round(eur * EURGBP, 2), "category": "two_step",
               "evaluation": [stage(0.10 * size, 0.10 * size, dll=0.05 * size, dll_type="hard_breach", min_days=4),
                              stage(0.05 * size, 0.10 * size, dll=0.05 * size, dll_type="hard_breach", min_days=4)],
               "funded": stage(None, 0.10 * size, dll=0.05 * size, dll_type="hard_breach"),
               "payout": {"first_min_days": 10, "cycle_days": 10, "min_amount": 15.0, "splits": [0.8],
                          "post_payout": "unchanged", "processing_days": 2, "refund_fee_on_first": True},
               "rule_status": {**common_status, "refund": "VERIFIED"}, "sources": FTMO_SRC, "checked_on": CHECKED,
               "notes": [f"EUR list fee {eur}" + (f"; displayed deal EUR {FTMO_DEALS[('2step', size)]}"
                                                   if ("2step", size) in FTMO_DEALS else ""),
                         "a new FTMO Account is issued after each Reward (balance back to start, static floor kept)",
                         "split 90% only via Scaling Plan (not modelled: upside only)"],
               "unmodelled": ["Scaling Plan (+25% every 4 months)", ("news 2-min rule and weekend close on the "
                              "Standard funded account"), "forbidden practices / discretionary review",
                              "$400k total-allocation cap across accounts"]})
    for size, eur in FTMO_1STEP.items():
        write({"id": f"FTMO-1STEP-GBP-{size // 1000}K", "firm": "FTMO", "name": "FTMO Challenge 1-Step (GBP account)",
               "size": size, "currency": "GBP", "fee": round(eur * EURGBP, 2), "category": "one_step",
               "evaluation": [stage(0.10 * size, 0.10 * size, "eod_trailing", dll=0.03 * size, dll_type="hard_breach",
                                    cons=0.5)],
               "funded": stage(None, 0.10 * size, "eod_trailing", dll=0.03 * size, dll_type="hard_breach"),
               "payout": {"first_min_days": 10, "cycle_days": 10, "min_amount": 15.0, "splits": [0.9],
                          "post_payout": "reset_trail", "processing_days": 2, "consistency": 0.5,
                          "refund_fee_on_first": False},
               "rule_status": {**common_status, "consistency": "VERIFIED", "refund": "VERIFIED"},
               "sources": FTMO_SRC, "checked_on": CHECKED,
               "notes": [f"EUR list fee {eur}" + (f"; displayed deal EUR {FTMO_DEALS[('1step', size)]}"
                                                   if ("1step", size) in FTMO_DEALS else ""),
                         ("Consistency (best day <= 50% of total profit) replaced the Best Day Rule for orders from "
                         "2026-10-12"), "max loss trails end-of-day balance; resets when a Reward is withdrawn"],
               "unmodelled": ["Scaling Plan", "news 2-min rule and weekend close (Standard only)",
                              "forbidden practices / discretionary review", "$400k allocation cap"]})
    for size, eur in FTMO_INSTANT.items():
        write({"id": f"FTMO-INSTANT-GBP-{size // 1000}K", "firm": "FTMO", "name": "FTMO Instant Account (GBP account)",
               "size": size, "currency": "GBP", "fee": round(eur * EURGBP, 2), "category": "instant",
               "evaluation": [],
               "funded": stage(None, 0.10 * size, "closed_trailing", dll=0.03 * size, dll_type="hard_breach"),
               "payout": {"first_min_days": 10, "cycle_days": 10, "min_amount": 15.0, "splits": [0.9],
                          "post_payout": "unchanged", "processing_days": 2, "consistency": 0.3,
                          "refund_fee_on_first": False},
               "rule_status": {**common_status, "consistency": "VERIFIED", "refund": "VERIFIED", "kyc": "VERIFIED"},
               "sources": FTMO_SRC, "checked_on": CHECKED,
               "notes": [f"EUR list fee {eur}", ("max loss trails the highest CLOSED balance in real time and does not "
                         "reset on withdrawal"), "only one active Instant account per trader"],
               "unmodelled": ["news 2-min rule and weekend close", "forbidden practices / discretionary review"]})


def lucid():
    st_unknown = {"price": "UNKNOWN", "reset_fee": "UNKNOWN", "rules": "VERIFIED", "payout_processing_days": "ASSUMED"}
    for size, k in ((25_000, 0.5), (50_000, 1.0)):
        dd, tgt = 1000 * (2 if size == 50_000 else 1), (3000 if size == 50_000 else 1250)
        buf = dd + 100
        common = {"size": size, "currency": "USD", "fee": 0.0, "checked_on": CHECKED, "sources": LUCID_SRC,
                  "rule_status": st_unknown,
                  "notes": ["PRICE UNKNOWN: fee set to 0; the result is the break-even (maximum economic) fee"],
                  "unmodelled": ["inactivity deletion after 30 days without $1 P&L", ("live review after the payout "
                                 "cap"), "household cap 10 accounts / 5 funded"]}
        write({**common, "id": f"LUCID-PRO-{size // 1000}K", "firm": "Lucid Trading", "name": "LucidPro (DLL off)",
               "category": "one_step",
               "evaluation": [stage(tgt, dd, "eod_trailing", lock=100.0)],
               "funded": stage(None, dd, "eod_trailing", lock=100.0),
               "payout": {"first_min_days": 1, "cycle_days": 1, "buffer": buf, "min_amount": 500.0,
                          "max_amounts": [2000.0 * k, 2500.0 * k if size == 50_000 else 1500.0], "splits": [0.9],
                          "consistency": 0.4, "cycle_min_profits": [500.0 * k], "max_payouts": 5,
                          "post_payout": "unchanged", "processing_days": 2}})
        write({**common, "id": f"LUCID-FLEX-{size // 1000}K", "firm": "Lucid Trading", "name": "LucidFlex (no DLL)",
               "category": "one_step",
               "evaluation": [stage(tgt, dd, "eod_trailing", lock=100.0, cons=0.5)],
               "funded": stage(None, dd, "eod_trailing", lock=100.0),
               "payout": {"first_min_days": 1, "cycle_days": 1, "min_qualifying_days": 5,
                          "qualifying_min_profit": 150.0 if size == 50_000 else 100.0, "min_amount": 500.0,
                          "max_amounts": [2000.0 * k], "max_pct": 0.5, "splits": [0.9], "max_payouts": 5,
                          "cycle_min_profits": [0.01], "post_payout": "locks_at_offset", "post_payout_offset": 100.0,
                          "processing_days": 2}})
        write({**common, "id": f"LUCID-DAILY-{size // 1000}K", "firm": "Lucid Trading",
               "name": "LucidDaily (EOD eval, DLL off)", "category": "one_step",
               "evaluation": [stage(tgt, dd, "eod_trailing", lock=100.0, cons=0.5)],
               "funded": stage(None, dd, "intraday_trailing", lock=100.0),
               "payout": {"first_min_days": 1, "cycle_days": 1, "buffer": buf, "min_amount": 500.0, "splits": [0.9],
                          "cycle_min_profits": [0.01], "post_payout": "unchanged", "processing_days": 2},
               "unmodelled": common["unmodelled"] + ["US high-impact news = hard breach in funded",
                                                     "Maximum Daily Profit moves the account live"]})
        write({**common, "id": f"LUCID-DIRECT-{size // 1000}K", "firm": "Lucid Trading",
               "name": "LucidDirect (straight to funded)", "category": "instant", "evaluation": [],
               "funded": stage(None, dd, "eod_trailing", dll=1200.0 * k, dll_type="soft_day_stop", lock=100.0),
               "payout": {"first_min_days": 1, "cycle_days": 1, "min_amount": 500.0,
                          "max_amounts": [2000.0 * k, 2000.0 * k, 2000.0 * k, 2500.0 * k if size == 50_000 else 1000.0],
                          "splits": [0.9], "consistency": 0.2,
                          "cycle_min_profits": [3000.0 * k if size == 50_000 else 1500.0,
                                                2500.0 * k if size == 50_000 else 1250.0],
                          "max_payouts": 5, "post_payout": "unchanged", "processing_days": 2},
               "rule_status": {**st_unknown, "activation_fee": "UNKNOWN"}})


if __name__ == "__main__":
    for f in OUT.glob("*.json"):
        f.unlink()
    ftmo()
    lucid()
    print(len(list(OUT.glob("*.json"))), "product files written")
