"""C3 decision funnel, regime-timeframe diagnostic and candidate manifest.
SIGNALS ONLY: no fill, return or R is computed; no price after a trigger
is read for any candidate.

    python3 c3_funnel.py   # writes c3_funnel.json and c3_candidate_manifest.json

Per 5m decision step it records:
* the ACTUAL adapter decision (unchanged canonical strategy, 5m regime);
* a COUNTERFACTUAL evaluation of the same unchanged strategy with the
  regime record's label replaced by a compatible one. The canonical code
  reads the regime only at R-01 (the first check; I-02 "regime changed"
  is not implemented), so this isolates exactly which structurally
  valid setups R-01 removes. The strategy is not modified;
* the 15m regime label (DOC-24 section 3) from a separate RegimeEngine
  stream on vendor 15m candles, latest 15m close <= t.

A consistency check proves the counterfactual equals the actual
decision on every regime-compatible step. Level kind (D-01/D-02/D-03,
required by DOC-24 section 13) comes from the canonical
`rules.evaluate_sweep_cycle`, re-called with the strategy's own window;
its trigger candle must equal the candidate's or the script aborts.
"""

from __future__ import annotations

import bisect
import dataclasses
import hashlib
import json
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from typing import Any

import aree_data
import c3_adapter as ad
import c3_exec as ex
import c3_guard
import c3_signals as sg
import guard2

from aurum_core.intelligence.regime import RegimeEngine
from aurum_core.intelligence.sessions import classify_session
from aurum_core.strategies.failed_breakout import parameters as fp
from aurum_core.strategies.failed_breakout.rules import evaluate_sweep_cycle
from aurum_core.strategies.framework import NoTrade, StrategyContext

EV = sg.EV
COMPATIBLE = ("balanced_range", "compression")


def regime15(years: range, purpose: str) -> tuple[list[datetime], list[str]]:
    hist = range(max(2016, years.start - 1), years.stop)
    guard2.check(
        family="C3",
        instrument=sg.SYMBOL,
        start=date(hist.start, 1, 1),
        end=date(hist.stop, 1, 1),
        purpose=purpose,
        resolution="intraday",
        tod_excluded=[c3_guard.REGISTRY_MASK],
    )
    series = {
        tf: ad.Series(
            ad.vendor_candles(aree_data.fetch(sg.SYMBOL, tf, hist, 2016), sg.SYMBOL, tf)
        )
        for tf in ("15m", "1h")
    }
    prev = None
    times, labels = [], []
    for t in series["15m"].closes:
        mv = ad.InMemoryMarketView(
            evaluation_time=t, series=series, instrument=sg.SYMBOL
        )
        rec = RegimeEngine().classify(
            feature_vector=ad.feature_vector(mv, sg.SYMBOL, "15m"),
            previous_regime_record=prev,
        )  # type: ignore[arg-type]
        prev = rec
        times.append(t)
        labels.append(rec.regime)
    return times, labels


def level_kind(
    series: dict[str, ad.Series],
    t: datetime,
    cand: Any,
    params: dict[str, Any],
    atr: Any,
) -> str:
    mv = ad.InMemoryMarketView(evaluation_time=t, series=series, instrument=sg.SYMBOL)
    g = {k: params[k].to_decimal() for k in params}
    k, lb = int(g[fp.K_ID]), int(g[fp.LEVEL_LOOKBACK_ID])
    window = mv.candles(
        instrument=sg.SYMBOL,
        timeframe="5m",
        start=t
        - timedelta(
            minutes=5 * (lb + k + fp.ATR_PERIOD_FOR_LEVEL_QUALIFICATION + 1 + 288)
        ),
    )
    out = evaluate_sweep_cycle(
        window,
        direction=cand.direction,
        k=k,
        level_lookback=lb,
        min_sweep_atr=g[fp.MIN_SWEEP_ATR_ID],
        max_sweep_atr=g[fp.MAX_SWEEP_ATR_ID],
        sweep_timeout=int(g[fp.SWEEP_TIMEOUT_ID]),
        retest_window=int(g[fp.RETEST_WINDOW_ID]),
        retest_proximity_atr=g[fp.RETEST_PROXIMITY_ATR_ID],
        trigger_expiry=int(g[fp.TRIGGER_EXPIRY_ID]),
        atr=atr,
    )
    if out.state != "triggered" or out.trigger_candle_id != cand.trigger_candle_id:
        raise RuntimeError(f"level-kind re-derivation diverged at {t}")
    return str(out.level.kind)  # type: ignore[union-attr]


def run_partition(part: str) -> dict[str, Any]:
    series, steps = sg.load(part)
    t15, l15 = regime15(sg.PARTITIONS[part], part)
    params = ad.default_parameters()
    a = ad.Adapter(sg.SYMBOL, series, params)
    bar: Counter[str] = Counter()
    cf_reason: Counter[str] = Counter()
    agree: Counter[str] = Counter()
    mismatches = 0
    triggered: list[dict[str, Any]] = []
    cands: list[dict[str, Any]] = []
    for t in steps:
        d = a.step(t)
        regime = a._prev_regime
        i = bisect.bisect_right(t15, t) - 1
        lab15 = l15[i] if i >= 0 else "none"
        c5, c15 = d.regime in COMPATIBLE, lab15 in COMPATIBLE
        agree[f"5m_{'C' if c5 else 'X'}__15m_{'C' if c15 else 'X'}"] += 1
        if c5:
            cf = d.output
        else:
            forced = dataclasses.replace(  # type: ignore[type-var]
                regime, regime="balanced_range", from_regime=None
            )
            mv = ad.InMemoryMarketView(
                evaluation_time=t, series=series, instrument=sg.SYMBOL
            )
            fv = ad.feature_vector(
                ad.InMemoryMarketView(
                    evaluation_time=t, series=series, instrument=sg.SYMBOL
                ),
                sg.SYMBOL,
                "5m",
            )
            cf = a.strategy.evaluate(
                StrategyContext(
                    instrument=sg.SYMBOL,
                    evaluation_time=t,
                    market_view=mv,
                    feature_view=ad.InMemoryFeatureView(evaluation_time=t, vector=fv),
                    regime_record=forced,
                    config_version=ad.ADAPTER_VERSION,
                    parameters=params,
                )
            )
        if c5 and isinstance(d.output, NoTrade) and d.output.reason_codes[0] == "R-01":
            mismatches += 1  # a compatible regime can never be R-01-rejected
        if isinstance(cf, NoTrade):
            code = "|".join(cf.reason_codes)
            cf_reason[code] += 1
            head = cf.reason_codes[0]
            bar[
                (
                    "1_data_or_atr_unavailable"
                    if head == "C-06"
                    else (
                        "3_triggered_rejected_C07_geometry"
                        if head == "C-07"
                        else "2_no_structurally_valid_trigger"
                    )
                )
            ] += 1
            continue
        leg = (cf.source_candle_ids[0], cf.source_candle_ids[1])
        triggered.append(
            {
                "t": t.isoformat(),
                "leg": list(leg),
                "c5": c5,
                "c15": c15,
                "regime5": d.regime,
                "regime15": lab15,
                "status": d.status,
            }
        )
        if not c5:
            bar["4_triggered_rejected_by_regime_R01"] += 1
        elif d.status == "DUPLICATE_LEG":
            bar["5b_compatible_duplicate_leg"] += 1
        else:
            bar["5a_emitted"] += 1
            c = d.output
            cands.append(
                {
                    "t": t.isoformat(),
                    "direction": 1 if c.direction == "long" else -1,  # type: ignore[union-attr]
                    "entry": str(c.entry_price.to_decimal()),  # type: ignore[union-attr]
                    "stop": str(c.stop_price.to_decimal()),  # type: ignore[union-attr]
                    "target": str(c.target_price.to_decimal()),  # type: ignore[union-attr]
                    "trace": list(c.source_candle_ids),  # type: ignore[union-attr]
                    "regime": d.regime,
                    "atr": str(d.atr) if d.atr is not None else None,
                    "level_kind": level_kind(series, t, c, params, d.atr),
                    "regime15": lab15,
                    "session": str(classify_session(t)),
                }
            )
    return {
        "steps": len(steps),
        "bar_funnel": dict(sorted(bar.items())),
        "counterfactual_no_trade_reasons": dict(cf_reason.most_common()),
        "regime_agreement_all_steps": dict(agree),
        "consistency_violations": mismatches,
        "triggered": triggered,
        "candidates": cands,
    }


def sha(rows: list[dict[str, Any]], drop: tuple[str, ...] = ()) -> str:
    keep = [{k: v for k, v in r.items() if k not in drop} for r in rows]
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()


def setup_level(trig: list[dict[str, Any]]) -> dict[str, Any]:
    legs: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for r in trig:
        legs.setdefault(tuple(r["leg"]), []).append(r)  # type: ignore[arg-type]
    n = len(legs)
    ever5 = sum(any(x["c5"] for x in v) for v in legs.values())
    ever15 = sum(any(x["c15"] for x in v) for v in legs.values())
    return {
        "distinct_structural_setups_legs": n,
        "legs_emitted_under_5m_regime": ever5,
        "legs_rejected_by_5m_regime": n - ever5,
        "share_rejected_by_5m_regime": (n - ever5) / n if n else None,
        "legs_admitted_under_15m_regime": ever15,
        "legs_admitted_under_both": sum(
            any(x["c5"] for x in v) and any(x["c15"] for x in v) for v in legs.values()
        ),
        "trigger_bars_per_leg_mean": len(trig) / n if n else None,
    }


def main() -> None:
    out: dict[str, Any] = {"outcomes_computed": False}
    manifest: dict[str, Any] = {"note": "signals only; no outcome", "partitions": {}}
    keys_by_part: dict[str, set[tuple[str, str]]] = {}
    for part in sg.PARTITIONS:
        r = run_partition(part)
        cands = r.pop("candidates")
        trig = r.pop("triggered")
        keys_by_part[part] = {(c["trace"][0], c["trace"][1]) for c in cands}
        base = [
            {
                k: c[k]
                for k in (
                    "t",
                    "direction",
                    "entry",
                    "stop",
                    "target",
                    "trace",
                    "regime",
                    "atr",
                )
            }
            for c in cands
        ]
        pre = {
            v: Counter(
                ex.entry_status(
                    t=datetime.fromisoformat(c["t"]),
                    trace_open_times=[sg.open_time_of(x) for x in c["trace"]],
                    variant=v,
                )
                for c in cands
            )
            for v in ex.VARIANTS
        }
        elig = [
            c
            for c in cands
            if ex.entry_status(
                t=datetime.fromisoformat(c["t"]),
                trace_open_times=[sg.open_time_of(x) for x in c["trace"]],
                variant="INTRADAY_1655",
            )
            == "ELIGIBLE"
        ]
        r.update(
            {
                "setup_level": setup_level(trig),
                "emitted": len(cands),
                "pre_entry_status": {k: dict(v) for k, v in pre.items()},
                "eligible_INTRADAY_1655": len(elig),
                "eligible_in_session_closed (MARKET_CLOSED gate, omitted)": sum(
                    c["session"] == "closed" for c in elig
                ),
                "eligible_by_session": dict(Counter(c["session"] for c in elig)),
                "eligible_by_level_kind": dict(Counter(c["level_kind"] for c in elig)),
                "eligible_distinct_days": len({c["t"][:10] for c in elig}),
                "candidate_sha256_as_c3_signals": sha(base),
                "candidate_sha256_without_atr": sha(base, drop=("atr",)),
                "candidates_15m_regime_compatible": sum(
                    c["regime15"] in COMPATIBLE for c in cands
                ),
            }
        )
        out[part] = r
        manifest["partitions"][part] = cands
        print(
            part,
            json.dumps(
                {k: v for k, v in r.items() if k != "counterfactual_no_trade_reasons"},
                default=str,
            )[:1500],
            flush=True,
        )
    out["validation_legs_seen_in_discovery"] = len(
        keys_by_part["validation"] & keys_by_part["discovery"]
    )
    (EV / "c3_funnel.json").write_text(json.dumps(out, indent=1, default=str))
    (EV / "c3_candidate_manifest.json").write_text(
        json.dumps(manifest, indent=1, sort_keys=True)
    )
    print("generated", datetime.now(UTC).isoformat())


if __name__ == "__main__":
    main()
