"""M-R1 market-conditions block: a deterministic, point-in-time description of the market state at a decision time.

DESCRIPTIVE ONLY. No predictive claim and no trading threshold. The frozen baseline forecast and decision rule do not
read this block. It exists so that (a) every decision record says what kind of market it was made in and (b) research
findings can state which conditions their evidence covers.

Everything is computed from regular-hours session bars visible at `view.as_of` and nothing else.

Reused governed code (not re-implemented):
* the ten-regime taxonomy and the DOC-10 condition table with its research-default thresholds
  (`aurum_core.intelligence.regime._classify_raw`);
* the feature definitions it consumes (`aurum_core.intelligence.features`: true_range, average_true_range,
  rolling_range, ema_close).
Those were written for intraday XAU/USD candles. Here they are applied to SESSION-scale candles, which is an M-R1
adaptation, so the label carries its own config tag and is UNVALIDATED. Differences from the governed engine:
* EMA burn-in is 5 x 50 sessions (about one trading year) instead of 12 x 50 one-hour candles;
* no hysteresis or minimum dwell (the label is a stateless function of bars up to now);
* Tier-B regimes are never assigned.
`uncertain` / `insufficient_history` is returned whenever history is too short. A label is never invented.

Contract rolls: the bars are a front-contract series, so the price level jumps when the contract changes. History is
ratio back-adjusted at each change (the overnight move across the change is set to zero), using only data up to that
change.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import numpy as np

from pit_store import NS, StoreView

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "apps/core/src", ROOT / "packages/contracts/src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
from aurum_contracts import Price  # noqa: E402
from aurum_core.intelligence import features as GF  # noqa: E402  (governed feature definitions)
from aurum_core.intelligence import regime as GR  # noqa: E402  (governed regime taxonomy and condition table)
from aurum_core.marketdata.market_view import ServedCandle  # noqa: E402

VERSION = "mr1-conditions-0.1"
MAX_SESSIONS = 320
ATR_PERIOD, RANGE_LOOKBACK, EMA_PERIOD = 14, 20, 50      # governed defaults FP-0002, FP-0001, FP-0003
EMA_BURN_IN = 5                                           # M-R1 adaptation (governed value is 12, for 1-hour candles)
LONG_N, VOL_N = 252, 20
RTH_MIN = 390
GOVERNED_CONFIG = (f"taxonomy {GR.CURRENT_TAXONOMY_VERSION}; condition table {GR.CURRENT_REGIME_CONFIG_VERSION}; "
                   "applied to session-scale candles (M-R1 adaptation, unvalidated); no hysteresis")


def session_series(v: StoreView, session: str) -> dict:
    """Roll-adjusted regular-hours OHLC for the sessions up to and including `session`, from bars visible now.
    The current session must already have its 15:59 bar; earlier sessions use their own first and last bars."""
    sess = v.latest("cme.rth_session")
    dates = [d for d in sorted(sess) if d <= session][-MAX_SESSIONS:]
    b = v.bars
    ts = b.ts_start
    d_, o_, h_, l_, c_, i_ = [], [], [], [], [], []
    for d in dates:
        t0 = int(sess[d].value)
        lo = int(np.searchsorted(ts, t0, "left"))
        hi = int(np.searchsorted(ts, t0 + RTH_MIN * 60 * NS, "left"))
        if hi <= lo:
            continue
        if d == session and ts[hi - 1] != t0 + (RTH_MIN - 1) * 60 * NS:
            continue                                          # the current session is not complete yet
        d_.append(d); o_.append(b.open[lo]); c_.append(b.close[hi - 1])
        h_.append(b.high[lo:hi].max()); l_.append(b.low[lo:hi].min()); i_.append(b.instrument_id[hi - 1])
    o, h, l, c = (np.array(x, dtype=float) for x in (o_, h_, l_, c_))
    inst = np.array(i_)
    adj = np.ones(len(c))
    switches = 0
    for k in range(1, len(c)):
        if inst[k] != inst[k - 1]:
            adj[:k] *= o[k] / c[k - 1]
            switches += 1
    return dict(dates=d_, open=o * adj, high=h * adj, low=l * adj, close=c * adj, contract_changes=switches,
                instrument=[int(x) for x in inst], raw_close=c, raw_open=o)


def _px(x: float) -> Price:
    return Price(mantissa=int(round(x * 1_000_000)), scale=6)


def _governed_regime(s: dict) -> dict:
    """The governed DOC-10 condition table on session-scale candles; `uncertain` on insufficient history."""
    n = len(s["dates"])
    need = EMA_PERIOD * EMA_BURN_IN
    k = min(n, need)
    t0 = datetime(2000, 1, 1, tzinfo=timezone.utc)
    cs = [ServedCandle(candle_id=s["dates"][i], instrument="NQ", timeframe="rth_session", open=_px(s["open"][i]),
                       high=_px(s["high"][i]), low=_px(s["low"][i]), close=_px(s["close"][i]), open_time=t0, close_time=t0)
          for i in range(n - k, n)]
    feats = dict(true_range=GF.true_range(cs), atr=GF.average_true_range(cs, period=ATR_PERIOD),
                 rolling_range=GF.rolling_range(cs, lookback=RANGE_LOOKBACK),
                 ema_close=GF.ema_close(cs, period=EMA_PERIOD, burn_in_multiple=EMA_BURN_IN))
    bad = [f"INSUFFICIENT_DATA:{name}:{f.status}" for name, f in feats.items() if f.status != "OK"]
    base = dict(config=GOVERNED_CONFIG, sessions_available=n, sessions_required=need)
    if bad or not cs:
        return dict(base, regime="uncertain", reason_codes=bad or ["INSUFFICIENT_DATA:no_sessions"])
    dec = {name: f.value.to_decimal() for name, f in feats.items()}
    if dec["atr"] <= 0:
        return dict(base, regime="uncertain", reason_codes=["INSUFFICIENT_DATA:atr:NON_POSITIVE"])
    raw = GR._classify_raw(GR._Inputs(close_price=GF._price_to_decimal(cs[-1].close), atr=dec["atr"],
                                      true_range=dec["true_range"], rolling_range=dec["rolling_range"],
                                      ema_close_1h=dec["ema_close"], rolling_data_availability=Decimal(1)))
    return dict(base, regime=raw.regime, reason_codes=list(raw.reason_codes) + list(GR._margin_reason(raw)),
                expansion_ratio=float(raw.expansion_ratio), compression_ratio=float(raw.compression_ratio),
                trend_strength=float(raw.trend_strength))


def describe(v: StoreView, session: str) -> dict:
    """Conditions at the close of `session`, from information visible at v.as_of."""
    s = session_series(v, session)
    n = len(s["dates"])
    out = dict(version=VERSION, as_of_session=session, sessions_used=n, contract_changes_adjusted=s["contract_changes"],
               note="descriptive only; not used by the baseline forecast or decision rule")
    if n == 0 or s["dates"][-1] != session:
        return dict(out, status="UNAVAILABLE", long_trend="insufficient_history", vol_state="insufficient_history",
                    governed_regime=dict(regime="uncertain", reason_codes=["INSUFFICIENT_DATA:current_session"]))
    c = s["close"]
    r = np.diff(np.log(c))
    trail = lambda k: float(np.log(c[-1] / c[-1 - k])) if n > k else None
    rv = lambda k: float(r[-k:].std(ddof=1)) if len(r) >= k else None
    out.update(status="OK", ret_20=trail(20), ret_60=trail(60), ret_252=trail(LONG_N),
               rv20_daily=rv(VOL_N), rv60_daily=rv(60), rv252_daily=rv(LONG_N))
    out["vol_ratio_20_252"] = (out["rv20_daily"] / out["rv252_daily"]) if out["rv252_daily"] else None
    out["drawdown_from_252_high"] = float(c[-1] / s["high"][-LONG_N:].max() - 1) if n >= LONG_N else None
    pct = None
    if len(r) >= LONG_N + VOL_N - 1:                          # 252 trailing values of the 20-session volatility
        w = np.lib.stride_tricks.sliding_window_view(r, VOL_N)[-LONG_N:].std(axis=1, ddof=1)
        pct = float((w <= w[-1]).mean())
    out["rv20_percentile_252"] = pct
    out["long_trend"] = "insufficient_history" if out["ret_252"] is None else ("up" if out["ret_252"] > 0 else "down")
    out["vol_state"] = ("insufficient_history" if pct is None else "low" if pct < 1 / 3 else "high" if pct > 2 / 3
                        else "normal")
    out["governed_regime"] = _governed_regime(s)
    return out


def labels(cond: dict) -> dict:
    """The three labels research findings use to state what their evidence covers."""
    return dict(long_trend=cond.get("long_trend", "insufficient_history"),
                vol_state=cond.get("vol_state", "insufficient_history"),
                governed_regime=cond.get("governed_regime", {}).get("regime", "uncertain"))


if __name__ == "__main__":
    import sources as S
    store = S.build_store()
    sess = store.view(1_640_000_000 * NS).latest("cme.rth_session")
    d = "2019-07-30"
    T = int(sess[d].value) + RTH_MIN * 60 * NS + 2 * NS
    print(json.dumps(describe(store.view(T), d), indent=1))
