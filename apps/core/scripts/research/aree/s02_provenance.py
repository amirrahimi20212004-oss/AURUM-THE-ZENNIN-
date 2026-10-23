"""S02 data provenance: what the vendor actually serves, verified, not assumed.

    python3 s02_provenance.py     # writes docs/evidence/aree/s02_provenance.json

It computes NO month-end signal and NO month-end outcome. Disclosed
exposure: the dividend-adjustment test reads close-to-open gaps on
distribution ex-dates. TLT's ex-dates fall on the first session of each
month, inside S02's signal window. That is the only price statistic here
that touches the S02 domain, and it is a data property (adjusted or not),
not an effect estimate.

Checks:
1. Coverage: vendor daily dates vs the NYSE rule calendar (s02_data).
2. Integrity: duplicates, OHLC consistency, zero or missing volume.
3. Timestamp convention: the daily bar's label, and whether its open and
   close equal the 09:30 open and 15:59 close of the 1m RTH bars (SPY: all
   2008-2022 days from the S01 cache; TLT and GLD: June 2008, 2015, 2022).
4. Adjustment: on every ex-date, -(open - prior close) / dividend.
   About 1 means unadjusted prices (the drop is in the bars); about 0
   means dividend-adjusted. Non-ex-date gaps give the noise reference.
5. Splits, and the distribution calendar's position relative to S02's
   windows (calendar arithmetic only, no prices).
"""

from __future__ import annotations

import json
import statistics as st
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import lse
import s02_data as D  # noqa: N812

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
ET = ZoneInfo("America/New_York")


def _day(r: dict[str, object]) -> str:
    return str(r["ts"])[:10]


def _rth_minutes(
    rows: list[dict[str, object]]
) -> dict[str, dict[int, tuple[float, float]]]:
    out: dict[str, dict[int, tuple[float, float]]] = {}
    for r in rows:
        t = (
            datetime.strptime(str(r["ts"])[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")
            .replace(tzinfo=UTC)
            .astimezone(ET)
        )
        k = t.hour * 60 + t.minute - 570
        if 0 <= k < 390:
            out.setdefault(t.date().isoformat(), {})[k] = (
                float(r["open"]),  # type: ignore[arg-type]
                float(r["close"]),
            )  # type: ignore[arg-type]
    return out


def _match(
    daily: dict[str, dict[str, object]],
    minutes: dict[str, dict[int, tuple[float, float]]],
) -> dict[str, object]:
    n = o_eq = c_eq = c_full = 0
    worst_c = 0.0
    for d, bars in minutes.items():
        if d not in daily or 0 not in bars or 389 not in bars:
            continue
        n += 1
        b = daily[d]
        o_eq += abs(float(b["open"]) - bars[0][0]) <= 0.011  # type: ignore[arg-type]
        dc = abs(float(b["close"]) - bars[389][1])  # type: ignore[arg-type]
        c_eq += dc <= 0.011
        worst_c = max(worst_c, dc / bars[389][1] * 1e4)
        c_full += len(bars) == 390
    return {
        "days_compared": n,
        "open_eq_0930_open": o_eq / n if n else None,
        "close_eq_1559_close": c_eq / n if n else None,
        "worst_close_diff_bp": worst_c,
        "complete_rth_days": c_full,
    }


def main() -> None:
    cal = D.sessions(D.FIRST, D.LAST)
    cal_set = {d.isoformat() for d in cal}
    out: dict[str, object] = {
        "window": [D.FIRST.isoformat(), D.LAST.isoformat()],
        "nyse_rule_sessions": len(cal),
    }
    spy_min = _rth_minutes(
        [r for y in range(2008, 2023) for r in lse.load("SPY", range(y, y + 1))]
    )
    for sym in D.SYMBOLS:
        try:
            rows = D.candles_1d(sym)
        except Exception as exc:  # vendor has no candles for the symbol
            out[sym] = {"available": False, "error": str(exc)[:200]}
            continue
        days = [_day(r) for r in rows]
        daily = {_day(r): r for r in rows}
        dv = D.reference("dividends", sym)
        sp = D.reference("stock_splits", sym)
        info: dict[str, object] = {
            "available": True,
            "rows": len(rows),
            "first": days[0],
            "last": days[-1],
            "duplicate_days": len(days) - len(set(days)),
            "missing_vs_nyse": sorted(cal_set - set(days)),
            "extra_vs_nyse": sorted(set(days) - cal_set),
            "bad_ohlc": sum(
                1
                for r in rows
                if not (
                    float(r["low"]) <= min(float(r["open"]), float(r["close"]))  # type: ignore[arg-type]
                    and float(r["high"]) >= max(float(r["open"]), float(r["close"]))
                )
            ),  # type: ignore[arg-type]
            "zero_or_null_volume": sum(1 for r in rows if not r.get("volume")),
            "ts_labels": sorted({str(r["ts"])[11:] for r in rows}),
            "splits_in_window": sp,
            "dividends_in_window": len(dv),
            "dividends_per_year": {
                y: sum(1 for x in dv if str(x["effective_date"]).startswith(str(y)))
                for y in range(2008, 2023)
            },
        }
        # 3. timestamp convention
        if sym == "SPY":
            info["daily_vs_1m"] = _match(daily, spy_min)
        else:
            mins = _rth_minutes(
                [r for y in (2008, 2015, 2022) for r in D.minute_sample(sym, y, 6)]
            )
            info["daily_vs_1m"] = _match(daily, mins)
        # 4. adjustment test on ex-dates
        idx = {d: i for i, d in enumerate(days)}
        ratios, ex_days = [], set()
        for x in dv:
            d = str(x["effective_date"])[:10]
            amt = float(x["dividend_amount"])  # type: ignore[arg-type]
            if d in idx and idx[d] > 0 and amt > 0:
                prev = rows[idx[d] - 1]
                gap = float(rows[idx[d]]["open"]) - float(prev["close"])  # type: ignore[arg-type]
                ratios.append(-gap / amt)
                ex_days.add(d)
        if ratios:
            typical = st.median(float(x["dividend_amount"]) for x in dv)  # type: ignore[arg-type]
            ctrl = [
                -(float(rows[i]["open"]) - float(rows[i - 1]["close"])) / typical  # type: ignore[arg-type]
                for i in range(1, len(rows))
                if days[i] not in ex_days
            ]
            # Mean-difference test with SE: unadjusted predicts ~1, adjusted ~0.
            gaps_ex = [r * 1.0 for r in ratios]
            m_ex, m_c = st.fmean(gaps_ex), st.fmean(ctrl)
            se = (
                st.variance(gaps_ex) / len(gaps_ex) + st.variance(ctrl) / len(ctrl)
            ) ** 0.5
            q = st.quantiles(ratios, n=4)
            qc = st.quantiles(ctrl, n=4)
            info["adjustment_test"] = {
                "ex_dates_tested": len(ratios),
                "median_ratio": st.median(ratios),
                "iqr": [q[0], q[2]],
                "control_median": st.median(ctrl),
                "control_iqr": [qc[0], qc[2]],
                "mean_ex_minus_control_in_dividends": m_ex - m_c,
                "se": se,
                "z_vs_adjusted_0": (m_ex - m_c) / se,
                "z_vs_unadjusted_1": (m_ex - m_c - 1) / se,
                "reading": (
                    "UNADJUSTED: ex-date drop present in the bars"
                    if abs(m_ex - m_c - 1) < 2 * se and (m_ex - m_c) / se > 2
                    else (
                        "ADJUSTED: no ex-date drop"
                        if abs(m_ex - m_c) < 2 * se and (m_ex - m_c - 1) / se < -2
                        else "INCONCLUSIVE"
                    )
                ),
            }
        # 5. where distributions fall relative to S02 windows (calendar only)
        if dv:
            pos = {"first_session_of_month": 0, "in_last_5_sessions": 0, "other": 0}
            for x in dv:
                d = date.fromisoformat(str(x["effective_date"])[:10])
                month = [s for s in cal if (s.year, s.month) == (d.year, d.month)]
                if not month or d not in month:
                    pos["other"] += 1
                elif d == month[0]:
                    pos["first_session_of_month"] += 1
                elif d in month[-5:]:
                    pos["in_last_5_sessions"] += 1
                else:
                    pos["other"] += 1
            info["ex_date_position"] = pos
        out[sym] = info
    (EV / "s02_provenance.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
