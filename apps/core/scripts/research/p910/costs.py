"""P910 Phase 2 — the instrument cost ledger, from frozen raw inputs only.

Categories are kept apart (01-preregistration.md):
    A  published by FTMO (commission, swap rates)       -> PUBLISHED
       observed on a trading account (spread, slippage,
       charged swap, fills)                             -> UNOBSERVED here
    B  A divided by a reference initial risk (1 x ATR20) -> formula only
    C  account rules                                    -> 06 / 00 docs

Conventions (ASSUMED where marked, see 03-measurement-methodology.md)
    points swap: USD/lot/night = swap x 10^-digits x contractSize x fx
                 (MT5 "swap in points"; ASSUMED)
    percentage swap: annual % of notional
    annual rate = USD per night x 365 / notional (triple-swap day covers
                  the weekend)
    symmetric markup m = -(L + S) / 2, benchmark-free under any
                  "rate differential +/- markup" swap model
    commission: usdCommission = USD round turn per lot (checked against
                FTMO's $2.50/side FX announcement and BTC spot)
    long enters at ask and exits at bid: a round trip pays ONE full spread
                relative to mid; never two.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve()
EV = HERE.parents[5] / "docs" / "evidence" / "p910"
RAW = EV / "raw"
NIGHTS = 365
THRESHOLDS_R = (0.03, 0.06)          # P909 figures, audited not endorsed
UNOBS = "UNOBSERVED"
P908_RULE = ((0.005, "fund trend replication"),
             (0.010, "fund only daily index mean reversion"),
             (math.inf, "terminate trend and all multi-week FTMO families"))
P908_KILL = {"+0.02R_median_world_20mkts": 0.000665, "zero_median_world_20mkts": 0.021154}


# ------------------------------------------------------------ pure pieces
def swap_usd_per_night(swap, swap_type, digits, contract, fx, price):
    """USD per lot per night (negative = a charge)."""
    if swap_type == "points":
        return swap * 10 ** (-digits) * contract * fx
    if swap_type == "percentage":
        return swap / 100.0 * contract * price * fx / NIGHTS
    raise ValueError(swap_type)


def annual_rate(usd_night, notional_usd):
    return usd_night * NIGHTS / notional_usd


def markup(long_rate, short_rate):
    """Benchmark-free symmetric financing markup (annual fraction)."""
    return -(long_rate + short_rate) / 2.0


def weighted_markup(rows, weight):
    w = [weight(r) for r in rows]
    return sum(r["markup"] * x for r, x in zip(rows, w, strict=True)) / sum(w)


def financing_drag(rows, rho=0.10):
    """P908's identity: annual Sharpe lost to markup by an equal-risk book of
    N positions at average pairwise correlation rho, and the notional per
    unit of volatility G it rests on."""
    den = math.sqrt(len(rows) * (1 + (len(rows) - 1) * rho))
    return {"N": len(rows), "rho": rho,
            "G": sum(1 / r["vol_ann"] for r in rows) / den,
            "drag_sharpe": sum(r["markup"] / r["vol_ann"] for r in rows) / den,
            "p908_median_pre_financing_sharpe_20mkts": 0.32780}


def p908_decision(m):
    for cut, label in P908_RULE:
        if m <= cut:
            return label
    raise AssertionError


def cost_r(cost_usd, risk_usd):
    """A dollar cost in R, where R is the trade's initial monetary risk."""
    return cost_usd / risk_usd


def breakeven_spread(target_r, comm_r, atr):
    """Round-trip spread (price units) at which commission + spread = target
    R for a stop of 1 ATR; negative means commission alone exceeds it."""
    return (target_r - comm_r) * atr


def vol_atr(closes, highs, lows, ann):
    rets = [math.log(b / a) for a, b in itertools.pairwise(closes)]
    m = sum(rets) / len(rets)
    vol = math.sqrt(sum((x - m) ** 2 for x in rets) / (len(rets) - 1)) * math.sqrt(ann)
    trs = [max(h, pc) - min(lo, pc)
           for h, lo, pc in zip(highs[1:], lows[1:], closes, strict=False)]
    return vol, sum(trs[-20:]) / 20, len(rets)


# ------------------------------------------------------------ raw readers
def load_yahoo(path):
    d = json.loads(Path(path).read_text())["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    rows = [(t, c, h, lo) for t, c, h, lo in zip(d["timestamp"], q["close"], q["high"],
                                                 q["low"], strict=True)
            if None not in (c, h, lo)]
    return {"t": [r[0] for r in rows], "close": [r[1] for r in rows],
            "high": [r[2] for r in rows], "low": [r[3] for r in rows]}


def fx_to_usd(ccy, last):
    return {"USD": 1.0, "EUR": last["EUR/USD"], "GBP": last["GBP/USD"],
            "AUD": last["AUD/USD"], "JPY": 1 / last["USD/JPY"],
            "CAD": 1 / last["USD/CAD"], "CHF": 1 / last["USD/CHF"]}[ccy]


def build():
    man = json.loads((RAW / "manifest.json").read_text())
    syms = {s["code"]: s for s in json.loads(
        (RAW / man["ftmo"]["file"]).read_text())["data"]["symbols"]}
    px = {k: load_yahoo(RAW / v["file"]) for k, v in man["yahoo"].items()}
    last = {k: v["close"][-1] for k, v in px.items()}
    rows = []
    for k, y in man["yahoo"].items():
        s = syms[k]
        crypto = s["assetClass"].startswith("Crypto")
        fx = fx_to_usd(s["profitCurrency"], last)
        p = last[k]
        notional = s["contractSize"] * p * fx
        sl = swap_usd_per_night(s["swapLong"], s["swapType"], s["digits"],
                                s["contractSize"], fx, p)
        ss = swap_usd_per_night(s["swapShort"], s["swapType"], s["digits"],
                                s["contractSize"], fx, p)
        lr, sr = annual_rate(sl, notional), annual_rate(ss, notional)
        vol, atr, n = vol_atr(px[k]["close"], px[k]["high"], px[k]["low"],
                              365 if crypto else 252)
        risk = atr * s["contractSize"] * fx          # USD per lot at a 1-ATR stop
        comm = s["usdCommission"]
        comm_r = cost_r(comm, risk)
        rows.append({
            "symbol": k, "asset_class": s["assetClass"],
            "contract_size": s["contractSize"], "digits": s["digits"],
            "profit_ccy": s["profitCurrency"],
            "leverage_standard": s["leverageStandard"],
            "leverage_swing": s["leverageSwing"],
            "commission_field": s["commission"],
            "commission_type": s["commissionType"],
            "commission_rt_usd_per_lot": comm,
            "swap_type": s["swapType"], "swap_long_raw": s["swapLong"],
            "swap_short_raw": s["swapShort"],
            "swap_long_usd_lot_night": sl, "swap_short_usd_lot_night": ss,
            "ref_ticker": y["ticker"], "ref_price": p,
            "ref_date_utc": px[k]["t"][-1], "fx_to_usd": fx,
            "notional_usd_per_lot": notional,
            "swap_long_pct_yr": 100 * lr, "swap_short_pct_yr": 100 * sr,
            "markup": markup(lr, sr), "markup_pct_yr": 100 * markup(lr, sr),
            "vol_ann": vol, "n_returns": n, "atr20": atr,
            "risk_usd_per_lot_1atr": risk,
            "commission_R_1atr": comm_r,
            "commission_pct_notional_rt": 100 * comm / notional,
            "swap_long_R_night_1atr": cost_r(sl, risk),
            "swap_short_R_night_1atr": cost_r(ss, risk),
            "be_spread_0.03R": breakeven_spread(0.03, comm_r, atr),
            "be_spread_0.06R": breakeven_spread(0.06, comm_r, atr),
            "be_spread_0.03R_frac_atr": 0.03 - comm_r,
            "be_spread_0.06R_frac_atr": 0.06 - comm_r,
            "crypto": crypto,
        })
    return man, rows


LEDGER_FIELDS = [
    # identity and provenance
    "record_id", "record_type", "symbol", "asset_class", "source_spec",
    "spec_fetched_utc", "ref_source", "ref_ticker", "ref_date_utc",
    # instrument spec (category A, published)
    "contract_size", "digits", "profit_ccy", "leverage_standard",
    "leverage_swing", "commission_field", "commission_type",
    "commission_rt_usd_per_lot", "swap_type", "swap_long_raw",
    "swap_short_raw",
    # derived from published + reference price
    "ref_price", "fx_to_usd", "notional_usd_per_lot",
    "swap_long_usd_lot_night", "swap_short_usd_lot_night",
    "swap_long_pct_yr", "swap_short_pct_yr", "markup_pct_yr",
    "commission_pct_notional_rt", "vol_ann", "atr20",
    # category B at the reference stop (1 x ATR20)
    "risk_usd_per_lot_1atr", "commission_R_1atr",
    "swap_long_R_night_1atr", "swap_short_R_night_1atr",
    "be_spread_0.03R", "be_spread_0.06R",
    # per-trade observation fields (free trial) -- all unobserved
    "obs_timestamp_utc", "obs_platform", "obs_account_type", "obs_side",
    "obs_volume_lots", "obs_bid", "obs_ask", "obs_spread",
    "obs_intended_price", "obs_fill_price", "obs_slippage",
    "obs_commission_charged", "obs_swap_charged", "obs_stop_distance",
    "obs_initial_risk_ccy", "obs_total_cost_ccy", "obs_total_cost_R",
    "status_published", "status_observed", "blocker",
]


def write_ledger(man, rows):
    blocker = ("FTMO free trial needs a personal sign-up and an MT5/cTrader/"
               "web terminal session; not possible from this container")
    with (EV / "02-instrument-cost-ledger.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
        w.writeheader()
        for i, r in enumerate(rows, 1):
            out = {k: r.get(k) for k in LEDGER_FIELDS}
            out.update({
                "record_id": f"P910-{i:02d}", "record_type": "published_spec",
                "source_spec": man["ftmo"]["url"],
                "spec_fetched_utc": man["ftmo"]["fetched_utc"],
                "ref_source": "Yahoo Finance chart API (AGGREGATOR)",
                "status_published": "PUBLISHED: commission, swap rates, contract",
                "status_observed": UNOBS, "blocker": blocker,
            })
            for k in LEDGER_FIELDS:
                if k.startswith("obs_"):
                    out[k] = UNOBS
            for k, v in out.items():
                if isinstance(v, float):
                    out[k] = f"{v:.6g}"
            w.writerow(out)


def summarise(rows):
    core = [r for r in rows if not r["crypto"]]
    inv_vol = lambda r: 1 / r["vol_ann"]  # noqa: E731
    one = lambda r: 1.0  # noqa: E731
    primary = weighted_markup(core, inv_vol)
    by_class = {}
    for r in rows:
        by_class.setdefault(r["asset_class"], []).append(r["markup"])
    exo = [r for r in core if "OIL" not in r["symbol"]]
    fx = [r for r in core if r["asset_class"] == "Forex"]
    return {
        "n_instruments": len(rows),
        "p908_identity_rho_0.10": financing_drag(core),
        "robustness": {
            "inv_vol_ex_crypto_ex_oil": weighted_markup(exo, inv_vol),
            "inv_vol_fx_only": weighted_markup(fx, inv_vol),
            "decision_ex_oil": p908_decision(weighted_markup(exo, inv_vol)),
            "decision_fx_only": p908_decision(weighted_markup(fx, inv_vol)),
            "every_instrument_above_1pct": all(r["markup"] > 0.01 for r in core),
        },
        "primary_markup_inv_vol_ex_crypto": primary,
        "decision_p908": p908_decision(primary),
        "secondary": {
            "equal_weight_ex_crypto": weighted_markup(core, one),
            "inv_vol_with_crypto": weighted_markup(rows, inv_vol),
            "median_ex_crypto": sorted(r["markup"] for r in core)[len(core) // 2],
            "min_ex_crypto": min(r["markup"] for r in core),
        },
        "markup_by_class": {k: sum(v) / len(v) for k, v in by_class.items()},
        "p908_kill_reference": P908_KILL,
        "markup_over_p908_zero_kill": primary / P908_KILL["zero_median_world_20mkts"],
        "commission_R_1atr": {r["symbol"]: r["commission_R_1atr"] for r in rows},
        "instruments_where_commission_alone_exceeds_0.03R":
            [r["symbol"] for r in rows if r["commission_R_1atr"] > 0.03],
    }


def main():
    man, rows = build()
    write_ledger(man, rows)
    s = summarise(rows)
    (EV / "cost_analysis.json").write_text(json.dumps(
        {"summary": s, "rows": rows}, indent=1, default=str))
    for r in rows:
        print(f"{r['symbol']:12s} L{r['swap_long_pct_yr']:+7.2f}% S{r['swap_short_pct_yr']:+7.2f}% "
              f"m{r['markup_pct_yr']:6.2f}% vol{r['vol_ann']:.3f} commR{r['commission_R_1atr']:.4f} "
              f"swapR L{r['swap_long_R_night_1atr']:+.4f} S{r['swap_short_R_night_1atr']:+.4f}")
    print(json.dumps({k: v for k, v in s.items() if k != "commission_R_1atr"}, indent=1))


if __name__ == "__main__":
    main()
