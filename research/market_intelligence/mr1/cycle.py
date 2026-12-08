"""M-R1 decision cycle: OBSERVE -> PRIORITISE (relevance) -> FORECAST -> DECIDE.

Every function receives a StoreView (information known at the decision time) and nothing else.
Reused governed code: aurum_core.intelligence.news (fail-closed calendar context: 'unavailable' != 'clear') and
aurum_core.probability (Beta posterior for P(up)); research/two_model engine Costs (fee / tick conventions).
NOTHING here is a validated predictive model. Weights and thresholds are provisional (marked in every record).
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import numpy as np

import conditions as CND
from pit_store import NS, StoreView

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "apps/core/src", ROOT / "packages/contracts/src", ROOT / "research/two_model/src"):
    sys.path.insert(0, str(p))
from aurum_core.intelligence.news import NewsEvent, evaluate_news_context  # noqa: E402  (governed module reuse)
from aurum_core.probability.bayesian import compute_posterior_mean, compute_posterior_variance  # noqa: E402
from aurum_core.probability.models import BetaPosterior  # noqa: E402
from engine import BASE, TICK  # noqa: E402  (two_model cost conventions: $4.50 RT, 1-tick fills)

POLICY = dict(
    version="mr1-baseline-0.1",
    history_nights=250,          # trailing overnight returns used by the baseline
    min_history=120,
    z_entry=0.5,                 # PROVISIONAL, NOT VALIDATED: trade only if |E[net]| - 0.5*SE > 0
    fomc_min_events=20,          # a context-specific variance ratio is used only with >= 20 past events
    contract="NQ (1 contract; P&L also shown per MNQ = 1/10)",
    hypothetical_max_loss_usd=2000.0,    # UNVERIFIED prop-firm assumption
    mode="frozen",
    relevance_version="0.2 (adds B_horizon_length; added AFTER viewing run-1 outcomes - see M-R1 report)",
    observation_version=("0.3 (adds the descriptive market-conditions block and research-knowledge advisories; "
                         "added 2026-11-11; neither is read by the forecast or the decision rule)"),
)
DECISION_TAGS = ["overnight_hold", "unconditional_overnight_drift_baseline"]     # what kind of decision this cycle makes
PROBE_POLICY = dict(POLICY, version="mr1-mechanics-probe", mode="mechanics_probe",
                    note="ALWAYS trades sign(E[gross]) regardless of cost/uncertainty: exercises execution, P&L and "
                         "attribution paths only. NOT a strategy, no economic rationale, never to be traded.")
STRESS_EXTRA_TICKS = 1.0


def _spread_ticks_by_year() -> dict[int, float]:
    o = json.load(open(ROOT / "research/two_model/mech/stage_a_measurement.json"))
    acc: dict[int, list[float]] = {}
    for d, v in o["sessions"].items():
        acc.setdefault(int(d[:4]), []).append(v["spread_ticks_at_decision"]["mean"])
    return {y: float(np.mean(v)) for y, v in acc.items()}


SPREAD_TICKS = _spread_ticks_by_year()   # measurement-only Stage A values (RTH decision times)


def ts_dt(ns: int) -> datetime:
    return datetime.fromtimestamp(ns / NS, tz=timezone.utc)


# ------------------------------------------------------------------ OBSERVE
@dataclass
class Observation:
    t: int
    session: str
    data: dict
    unavailable: list
    used_fact_ids: list


def observe(v: StoreView, session: str) -> Observation:
    sess = v.latest("cme.rth_session")
    f = sess[session]
    pay = json.loads(f.payload)
    t0 = int(f.value)
    b = v.bars
    close_i = v.bar_index(t0 + 389 * 60 * NS)            # 15:59 bar; raises if not yet available
    open_i = v.bar_index(t0)
    data = dict(session=session, tradeable=pay["tradeable"], overnight_valid=pay["overnight_valid"],
                next_session=pay["next_session"], next_t0=pay["next_t0"])
    if close_i < 0 or open_i < 0:
        data["bars_ok"] = False
        return Observation(v.as_of, session, data, ["rth_bars_missing"], [f.fact_id])
    data["bars_ok"] = True
    data["close"] = float(b.close[close_i])
    data["session_ret"] = math.log(b.close[close_i] / b.open[open_i])
    data["instrument_id"] = int(b.instrument_id[close_i])
    # trailing overnight returns, each one fully observed before now (next open bar available)
    hist, dates, closes = [], [], []
    for d, fs in sorted(sess.items()):
        if d >= session:
            break
        p = json.loads(fs.payload)
        if not p["overnight_valid"] or p["next_t0"] is None:
            continue
        ci = int(np.searchsorted(b.ts_start, int(fs.value) + 389 * 60 * NS))
        oi = int(np.searchsorted(b.ts_start, p["next_t0"]))
        if ci >= len(b.ts_start) or oi >= len(b.ts_start) or b.ts_start[ci] != int(fs.value) + 389 * 60 * NS \
                or b.ts_start[oi] != p["next_t0"] or b.instrument_id[ci] != b.instrument_id[oi]:
            continue
        hist.append(math.log(b.open[oi] / b.close[ci])); dates.append(d); closes.append(b.close[ci])
    data["horizon_hours"] = round((pay["next_t0"] - (t0 + 390 * 60 * NS)) / 3600e9, 2) if pay["next_t0"] else None
    data["overnight_history"] = hist[-POLICY["history_nights"]:]
    data["overnight_history_dates"] = dates[-POLICY["history_nights"]:]
    cc = np.diff(np.log(np.array(closes[-21:] + [data["close"]]))) if len(closes) >= 21 else np.array([])
    data["rv20_daily"] = float(cc.std(ddof=1)) if len(cc) >= 20 else None
    data["conditions"] = CND.describe(v, session)        # descriptive only; not read by forecast() or decide()
    # ---- calendar context (governed aurum_core semantics)
    T = ts_dt(v.as_of)
    exit_t = pay["next_t0"]
    fomc = [x for x in v.facts("fomc.statement_scheduled")]
    events = tuple(NewsEvent(event_id=f"FOMC:{x.event_time}", event_class="FOMC_STATEMENT", severity="high",
                             scheduled_at=ts_dt(int(x.value)), blackout_before=__import__("datetime").timedelta(0),
                             blackout_after=__import__("datetime").timedelta(0)) for x in fomc)
    ctx = evaluate_news_context(evaluation_time=T, calendar=events)
    data["fomc_calendar_status"] = ctx.calendar_status
    data["fomc_minutes_until_next"] = ctx.minutes_until_next_event
    horizon_min = (exit_t - v.as_of) / 60e9 if exit_t else None
    data["fomc_in_overnight_horizon"] = bool(ctx.minutes_until_next_event is not None and horizon_min is not None
                                             and ctx.minutes_until_next_event <= horizon_min)
    data["fomc_next_session"] = bool(ctx.minutes_until_next_event is not None and horizon_min is not None
                                     and ctx.minutes_until_next_event <= horizon_min + 390)
    macro_ctx = evaluate_news_context(evaluation_time=T, calendar=None)        # BLS schedule blocked -> unavailable
    data["macro_calendar_status"] = macro_ctx.calendar_status
    data["macro_release_in_horizon"] = "UNKNOWN" if macro_ctx.calendar_status == "unavailable" else None
    # ---- latest macro releases known now (first-release values and revisions, as published)
    macro = {}
    used = [f.fact_id]
    for s in ("CPIAUCSL", "PAYEMS", "UNRATE"):
        lat = v.latest(f"alfred.{s}")
        if not lat:
            continue
        months = sorted(lat)
        last, prev = lat[months[-1]], lat[months[-2]] if len(months) > 1 else None
        rel = max(x.available_at for x in v.facts(f"alfred.{s}"))
        macro[s] = dict(latest_period=months[-1], value=last.value, prior_value=prev.value if prev else None,
                        change=(last.value - prev.value) if prev else None, vintage=last.vintage,
                        hours_since_latest_vintage=round((v.as_of - rel) / 3600e9, 1))
        used += [last.fact_id] + ([prev.fact_id] if prev else [])
    data["macro_latest"] = macro
    unavailable = sorted(x.series.replace("source_status.", "") for x in v.facts(prefix="source_status.")
                         if x.quality != "OK")
    return Observation(v.as_of, session, data, unavailable, used)


def knowledge_context(obs: Observation) -> dict:
    """What the research knowledge base is asked about for this decision."""
    return dict(instrument="NQ", pattern_tags=[], decision_tags=DECISION_TAGS,
                conditions=CND.labels(obs.data.get("conditions", {})))


# ------------------------------------------------------------------ PRIORITISE (provisional relevance)
def relevance(v: StoreView, obs: Observation) -> list[dict]:
    """Which information blocks APPLY now, with provisional, unvalidated weights.
    Weight = historical (pre-now) variance ratio of overnight returns in the current context vs all nights, used only
    to scale risk, never direction, and only when >= POLICY['fomc_min_events'] past events exist."""
    d = obs.data
    out = [dict(block="B_price", status="APPLICABLE", weight=None, note="trailing overnight distribution"),
           dict(block="B_volatility", status="APPLICABLE", weight=None, note="rv20 / trailing dispersion")]
    hist = np.array(d.get("overnight_history", []))
    if d.get("fomc_next_session") or d.get("fomc_in_overnight_horizon"):
        sched = {x.event_time for x in v.facts("fomc.statement_scheduled")}
        nxt = {dd: n for dd, n in zip(d.get("overnight_history_dates", []), range(len(hist)))}
        sess = v.latest("cme.rth_session")
        ev = [i for dd, i in nxt.items() if json.loads(sess[dd].payload)["next_session"] in sched]
        n_ev = len(ev)
        if n_ev >= POLICY["fomc_min_events"]:
            ratio = float(np.var(hist[ev], ddof=1) / np.var(hist, ddof=1))
            out.append(dict(block="B_fomc", status="APPLICABLE", weight=ratio, n_events=n_ev,
                            note="PROVISIONAL variance ratio (pre-FOMC nights / all)"))
        else:
            out.append(dict(block="B_fomc", status="APPLICABLE_INSUFFICIENT_HISTORY", weight=None, n_events=n_ev,
                            note=f"FOMC next session; only {n_ev} past pre-FOMC nights in history (< "
                                 f"{POLICY['fomc_min_events']}): no adjustment"))
    else:
        out.append(dict(block="B_fomc", status="NOT_APPLICABLE", weight=None))
    hh = d.get("horizon_hours")
    out.append(dict(block="B_horizon_length", status="APPLICABLE" if hh and hh > 24 else "NOT_APPLICABLE",
                    weight=None, horizon_hours=hh,
                    note="horizon spans a weekend/holiday; baseline pools all overnights (no adjustment)"))
    if d.get("macro_calendar_status") == "unavailable":
        out.append(dict(block="B_macro_release", status="UNKNOWN_SCHEDULE_UNAVAILABLE", weight=None,
                        note="cannot know whether a BLS release falls in the horizon (schedule source blocked)"))
    recent = {s: m for s, m in d.get("macro_latest", {}).items() if m["hours_since_latest_vintage"] <= 24}
    out.append(dict(block="B_macro_recent", status="APPLICABLE" if recent else "NOT_APPLICABLE", weight=None,
                    releases=sorted(recent), note="release in the last 24 h (first-release values; no consensus)"))
    for blk, src in (("B_positioning", "cftc:cot_history"), ("B_cross_asset", "databento:cross_asset_bars"),
                     ("B_consensus_surprise", "consensus_expectations"), ("B_options", "options_positioning")):
        out.append(dict(block=blk, status="UNAVAILABLE", weight=None, source=src))
    return out


# ------------------------------------------------------------------ FORECAST
def cost_points(year: int, stress: bool = False) -> dict:
    half = SPREAD_TICKS.get(year, max(SPREAD_TICKS.values())) * TICK / 2
    slip = (BASE.entry_ticks + (STRESS_EXTRA_TICKS if stress else 0)) * TICK
    fee = (BASE.commission_usd + (1.0 if stress else 0.0)) / BASE.point_value
    return dict(half_spread_pts=half, slippage_pts_per_fill=slip, fee_pts=fee,
                round_trip_pts=2 * (half + slip) + fee,
                assumption="bars hold no bid/ask: spread = Stage A RTH mean for the year; 1 tick slippage per fill")


def forecast(obs: Observation, rel: list[dict]) -> dict:
    d = obs.data
    h = np.array(d.get("overnight_history", []))
    n = len(h)
    if n < POLICY["min_history"]:
        return dict(status="INSUFFICIENT_HISTORY", n=n)
    mu, sd = float(h.mean()), float(h.std(ddof=1))
    se = sd / math.sqrt(n)
    scale = 1.0
    fomc = next(r for r in rel if r["block"] == "B_fomc")
    if fomc["status"] == "APPLICABLE" and fomc["weight"]:
        scale = math.sqrt(fomc["weight"])
    q = np.quantile(h, [0.05, 0.5, 0.95])
    q05, q50, q95 = float(mu + (q[0] - mu) * scale), float(q[1]), float(mu + (q[2] - mu) * scale)
    ups = int((h > 0).sum())
    post = BetaPosterior(alpha=Decimal(1 + ups), beta=Decimal(1 + n - ups))       # aurum_core.probability
    p_up, p_var = float(compute_posterior_mean(post)), float(compute_posterior_variance(post))
    year = int(obs.session[:4])
    c = cost_points(year)
    px = d["close"]
    return dict(status="OK", model=POLICY["version"], n=n, mu_logret=mu, sd_logret=sd * scale, se_mu=se,
                sigma_scale=scale, q05=q05, q50=q50, q95=q95, p_up=p_up, p_up_sd=math.sqrt(p_var),
                exp_gross_pts=mu * px, se_pts=se * px, cost=c, exp_net_pts=mu * px - c["round_trip_pts"],
                downside_q05_pts=q05 * px, p99_abs_gap_pts=float(np.quantile(np.abs(h), 0.99) * px),
                uncertainty_flags=(["macro schedule unavailable: dispersion on release nights may be understated"]
                                   if d.get("macro_calendar_status") == "unavailable" else [])
                + ([fomc["note"]] if fomc["status"].startswith("APPLICABLE") else []),
                skill_claim="NONE (baseline; not validated)")


# ------------------------------------------------------------------ DECIDE
CONSUMED_BLOCKS = {"B_price", "B_volatility"}      # blocks the baseline forecast actually uses (B_fomc only if weighted)


def decide(obs: Observation, fc: dict, policy: dict = POLICY) -> dict:
    d = obs.data
    gates = []
    if not d.get("bars_ok"):
        gates.append("rth_bars_missing")
    if not d.get("tradeable"):
        gates.append("session_not_tradeable (roll window / data quality)")
    if not d.get("overnight_valid"):
        gates.append("next_session_not_contiguous (holiday/early close/roll)")
    if fc.get("status") != "OK":
        gates.append(f"forecast_{fc.get('status')}")
    if gates:
        return dict(action="WAIT", reason="DATA_GATE: " + "; ".join(gates), direction=0, size=0, prop_action="WAIT")
    if policy.get("mode") == "mechanics_probe":
        direction = 1 if fc["exp_gross_pts"] >= 0 else -1
        return dict(action="BUY" if direction > 0 else "SELL", direction=direction, size=1,
                    reason="MECHANICS PROBE: always trade sign(E[gross]); not an economic decision",
                    risk=dict(stop="none (scheduled exit at next RTH open)", downside_q05_pts=fc["downside_q05_pts"],
                              p99_gap_pts=fc["p99_abs_gap_pts"], prop_rules="UNVERIFIED"),
                    prop_action="WAIT", prop_reason="probe; overnight holding not verified")
    lcb = fc["exp_net_pts"] - POLICY["z_entry"] * fc["se_pts"]
    ucb = -fc["exp_gross_pts"] - fc["cost"]["round_trip_pts"] - POLICY["z_entry"] * fc["se_pts"]   # short side net
    if lcb > 0:
        action, direction, reason = "BUY", 1, f"E[net]={fc['exp_net_pts']:.2f} pts, lcb(z={POLICY['z_entry']})={lcb:.2f} > 0"
    elif ucb > 0:
        action, direction, reason = "SELL", -1, f"short E[net] lcb={ucb:.2f} > 0"
    else:
        action, direction, reason = "WAIT", 0, (f"ABSTAIN: E[net]={fc['exp_net_pts']:.2f} pts does not clear "
                                                f"{POLICY['z_entry']}*SE={POLICY['z_entry'] * fc['se_pts']:.2f}")
    risk = dict(stop="none (scheduled exit at next RTH open; gap risk accepted)",
                downside_q05_pts=fc["downside_q05_pts"], p99_gap_pts=fc["p99_abs_gap_pts"],
                p99_gap_usd_per_MNQ=fc["p99_abs_gap_pts"] * 2.0,
                within_hypothetical_max_loss=bool(fc["p99_abs_gap_pts"] * 2.0 < POLICY["hypothetical_max_loss_usd"]),
                prop_rules="UNVERIFIED (overnight holding not confirmed for any firm)")
    return dict(action=action, direction=direction, size=1 if direction else 0, reason=reason, risk=risk,
                prop_action="WAIT", prop_reason="overnight holding not verified for any prop product")
