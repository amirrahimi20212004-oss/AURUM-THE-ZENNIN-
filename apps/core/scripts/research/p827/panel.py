"""P827 — joining the intermarket table to the trade panel.

Shared by every phase so that the universe, the cost model, the
normalisation and the split are defined once and cannot drift between
scripts. Four earlier milestones each re-derived their own and two of
them disagreed; this is the fix.
"""

from __future__ import annotations

import importlib.util
import json
import pickle
from pathlib import Path

L = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
         "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")

# P824's corrected cost: one HALF spread in and one half out is the
# floor (P823 proved P822 double-counted it), plus measured entry
# slippage and measured stop slippage.
ENTRY_SLIP, STOP_SLIP = 0.00407, 0.00122

# P826's deployable universe: everything whose opening range is wider
# than thirty basis points of price. That rule selects exactly the
# sixteen non-FX instruments and its threshold sits in a 1.60x gap
# with nothing inside it, so it is a structural choice, not a fitted
# one.
FX = ("AUD/JPY", "AUD/USD", "EUR/CHF", "EUR/GBP", "EUR/JPY", "EUR/USD",
      "GBP/JPY", "GBP/USD", "NZD/USD", "USD/CAD", "USD/CHF", "USD/JPY")

SPLIT = 0.70            # fit on the first 70% of sessions
ZWIN = 120              # trailing window for the causal z-score
ZMIN = 40               # minimum history before a z-score is emitted

# Features whose scale drifts with the volatility regime are carried
# as trailing z-scores; the already-dimensionless ones are carried
# raw. The choice is by feature TYPE and is made here, before any
# content is measured, so it cannot be a selection.
ZSCORE_SUFFIXES = ("_ret_prev", "_ret_ow", "_ret_on", "_rng_prev",
                   "_rng_ow", "_rng_on", "_gap")
RAW_SUFFIXES = ("_clv_prev", "_clv_ow", "_clv_on", "_rvol_ow")


def asset_class() -> dict[str, str]:
    spec = importlib.util.spec_from_file_location(
        "inv", "apps/core/scripts/research/p817/inventory.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ASSET_CLASS


def trades(deployable: bool = True) -> list[dict]:
    """The P822 trade panel with P824 costs applied.

    deployable=True applies P826's finding: drop FX, drop FOMC days.
    That is the only universe with an out-of-sample edge to improve
    on, so it is the default; the full panel stays available because
    "does this information rescue FX" is a question worth asking.
    """
    with open(L / "p822" / "identity_panel.pkl", "rb") as fh:
        raw = pickle.load(fh)["rows"]
    cls = asset_class()
    out = []
    for r in raw:
        if r.get("_actual") is None or r.get("_spread_r") is None:
            continue
        if deployable and (r["_symbol"] in FX or r.get("cal_fomc")):
            continue
        r["_cls"] = cls.get(r["_symbol"], "unknown")
        r["_c2"] = 0.5 * r["_spread_r"] + ENTRY_SLIP + STOP_SLIP
        r["_n2"] = r["_actual"] - r["_c2"]
        out.append(r)
    return out


def intermarket() -> tuple[dict[str, dict[str, float]], dict]:
    blob = json.loads((L / "p827" / "intermarket.json").read_text())
    return blob["table"], blob


def normalise(table: dict[str, dict[str, float]]) -> dict[str, dict]:
    """Causal trailing z-scores, strictly prior sessions only.

    The window never includes the session being scored. That is the
    whole point: a z-score computed over a window containing today
    knows today's value, and a feature that knows its own value is
    not a forecast.
    """
    dates = sorted(table)
    names = sorted({k for r in table.values() for k in r})
    hist: dict[str, list[float]] = {n: [] for n in names}
    out: dict[str, dict[str, float]] = {d: {} for d in dates}

    for d in dates:
        row = table[d]
        for n in names:
            v = row.get(n)
            if n.endswith(RAW_SUFFIXES):
                if v is not None:
                    out[d][n] = v
                continue
            if not n.endswith(ZSCORE_SUFFIXES):
                continue
            h = hist[n]
            if v is not None and len(h) >= ZMIN:
                w = h[-ZWIN:]
                m = sum(w) / len(w)
                var = sum((x - m) ** 2 for x in w) / (len(w) - 1)
                if var > 0:
                    out[d][n] = (v - m) / var ** 0.5
            if v is not None:
                h.append(v)
    return out


def join(rows: list[dict], feats: dict[str, dict[str, float]]) -> list[dict]:
    """Attach the session's intermarket features to each trade."""
    hit = 0
    for r in rows:
        f = feats.get(str(r["_day"]))
        if f:
            r["_im"] = f
            hit += 1
        else:
            r["_im"] = {}
    return [r for r in rows if r["_im"]]


def split_dates(rows: list[dict]) -> tuple[str, list[str]]:
    days = sorted({str(r["_day"]) for r in rows})
    return days[int(SPLIT * len(days))], days
