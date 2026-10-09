"""P911 runner — the preregistered experiments, in two locked stages.

    python3 run.py audit       data-quality audit (no returns)       -> data_audit.json
    python3 run.py prehold     discovery + validation, all controls  -> results_prehold.json
    python3 run.py holdout     primary rules on the holdout, ONCE    -> results_holdout.json

`prehold` refuses to load any session on or after HOLDOUT_START (checked
on every session it receives). `holdout` refuses to run unless
results_prehold.json exists and the preregistration file's sha256 equals
the value frozen in PREREG_SHA (set when 03-preregistration.md was
committed); it writes holdout_lock.json first, so a second run is
visible. Nothing in `holdout` reads a perturbation, a threshold or a
cost choice from prehold results: the rules and parameters are the
module constants below.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import rules as RL  # noqa: N812
import sim as S  # noqa: N812
import stats as ST  # noqa: N812
import tape as T  # noqa: N812

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p911"
PERIODS = {"discovery": (date(2015, 1, 1), date(2019, 12, 31)),
           "validation": (date(2020, 1, 1), date(2022, 12, 31)),
           "holdout": (date(2023, 1, 1), date(2026, 9, 30))}
HOLDOUT_START = PERIODS["holdout"][0]
PRIMARY = ("SPXUSD", "NSXUSD")           # US500, US100: primary universe
TRANSFER = ("GRXEUR",)                   # GER40: instrument transfer
COSTS = ("gross", "optimistic", "base", "conservative")
RAND_DRAWS = 1000
PREREG = EV / "03-preregistration.md"
PREREG_SHA = "1823f7ce79055fff50996d6ace6d82b4f007210683ad8c5c7c7fbd1ffd54d430"  # sha256 of 03-preregistration.md at commit


def load(pair, period):
    a, b = PERIODS[period]
    ss = T.hd_sessions(pair, a, b)
    if period != "holdout":
        assert all(s.day < HOLDOUT_START for s in ss), "holdout leak"
    return ss


def flip(t, s, d_new):
    """The same trade geometry in direction d_new (mirrored about the
    entry bar's open)."""
    if d_new == t.direction:
        return t
    ref = s.o[t.entry_bar]
    stop = None if t.stop is None else 2 * ref - t.stop
    tgt = None if t.target is None else 2 * ref - t.target
    return S.Trade(d_new, t.entry_bar, stop, tgt, t.exit_bar, t.stop_dist)


def run_rule(fn, sessions, params, costs=COSTS):
    out = []
    for s in sessions:
        t = fn(s, **params)
        if t is None:
            continue
        rec = {"date": s.day.isoformat(), "inst": s.inst, "d": t.direction,
               "entry_bar": t.entry_bar}
        for c in costs:
            half, slip = S.cost_px(S.SCENARIOS[c], s.o[t.entry_bar], s.inst)
            res = S.resolve(s, t, half, slip)
            if res is None:
                rec = None
                break
            rec["r_" + c] = res["r"]
            if c == "base":
                rec.update(reason=res["reason"], bars=res["bars"], risk=res["risk"])
                half_b, slip_b = half, slip
        if rec is None:
            continue
        fl = S.resolve(s, flip(t, s, -t.direction), half_b, slip_b)
        rec["r_flip_base"] = fl["r"] if fl else None
        out.append(rec)
    return out


def shifted(fn, sessions, params):
    """Day-shifted direction: today's geometry, yesterday's direction."""
    out, prev_dir = [], {}
    for s in sessions:
        t = fn(s, **params)
        if t is None:
            continue
        pd = prev_dir.get(s.inst)
        prev_dir[s.inst] = t.direction
        if pd is None or s.prev is None or (s.day - s.prev.day).days > 4:
            continue
        tt = flip(t, s, pd)
        half, slip = S.cost_px(S.SCENARIOS["base"], s.o[t.entry_bar], s.inst)
        r = S.resolve(s, tt, half, slip)
        if r:
            out.append({"date": s.day.isoformat(), "inst": s.inst, "r_base": r["r"],
                        "bars": r["bars"]})
    return out


def random_direction_p(trades, draws=RAND_DRAWS, seed=911):
    obs = sum(t["r_base"] for t in trades) / len(trades)
    pairs = [(t["r_base"], t["r_flip_base"]) for t in trades if t["r_flip_base"] is not None]
    rng = random.Random(seed)
    ge = 0
    null = []
    for _ in range(draws):
        m = sum(a if rng.random() < 0.5 else b for a, b in pairs) / len(pairs)
        null.append(m)
        ge += m >= obs
    null.sort()
    return {"obs": obs, "p": (ge + 1) / (draws + 1), "null_mean": sum(null) / draws,
            "null_p95": null[int(0.95 * draws)]}


def summarise(trades):
    out = {c: ST.clustered(trades, "r_" + c) for c in COSTS}
    out["boot_base"] = ST.block_bootstrap(trades, "r_base")
    out["describe_base"] = ST.describe(trades, "r_base")
    out["describe_gross"] = ST.describe(trades, "r_gross")
    return out


def prehold():
    data = {p: {pair: load(pair, p) for pair in PRIMARY + TRANSFER}
            for p in ("discovery", "validation")}
    res = {"periods": {k: [str(a), str(b)] for k, (a, b) in PERIODS.items()},
           "hypotheses": {}}
    for h, fn in RL.RULES.items():
        r = {}
        prim = {p: [t for pair in PRIMARY for t in run_rule(fn, data[p][pair], {})]
                for p in data}
        r["discovery"] = summarise(prim["discovery"])
        r["validation"] = summarise(prim["validation"])
        dv = prim["discovery"] + prim["validation"]
        r["disc_val"] = summarise(dv)
        r["by_instrument_dv"] = {
            T.HD_NAME[pair]: ST.clustered([t for t in dv if t["inst"] == T.HD_NAME[pair]], "r_base")
            for pair in PRIMARY}
        r["by_year_base"] = {}
        for t in dv:
            r["by_year_base"].setdefault(t["date"][:4], []).append(t)
        r["by_year_base"] = {y: ST.clustered(v, "r_base") for y, v in sorted(r["by_year_base"].items())}
        r["transfer_GER40_dv"] = summarise(
            [t for p in data for t in run_rule(fn, data[p]["GRXEUR"], {})])
        r["random_direction"] = random_direction_p(dv)
        sh = [t for p in data for pair in PRIMARY for t in shifted(fn, data[p][pair], {})]
        r["day_shift"] = ST.clustered(sh, "r_base")
        if h == "H1_OPEN_DRIFT":
            pc = [t for p in data for pair in PRIMARY
                  for t in run_rule(fn, data[p][pair], {"anchor": 180}, ("base",))]
            r["placebo_clock_1230"] = ST.clustered(pc, "r_base")
        cells = []
        for params in RL.PERTURB[h]:
            tr = [t for p in data for pair in PRIMARY
                  for t in run_rule(fn, data[p][pair], params, ("base",))]
            cells.append({"params": params, **ST.clustered(tr, "r_base")})
        r["perturbation"] = cells
        r["trades_dv"] = dv
        res["hypotheses"][h] = r
        print(h, "disc", round(r["discovery"]["base"]["mean"] or 0, 4),
              "val", round(r["validation"]["base"]["mean"] or 0, 4), flush=True)
    pv = {p: {h: res["hypotheses"][h][p]["base"]["p"] for h in RL.RULES}
          for p in ("discovery", "validation")}
    res["holm"] = {p: ST.holm(v) for p, v in pv.items()}
    res["n_sessions"] = {p: {T.HD_NAME[k]: len(v) for k, v in d.items()} for p, d in data.items()}
    (EV / "results_prehold.json").write_text(json.dumps(res, indent=0, default=str))


def holdout():
    pre = EV / "results_prehold.json"
    if not pre.exists():
        raise SystemExit("prehold results missing: the holdout is run last")
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    if PREREG_SHA is None or sha != PREREG_SHA:
        raise SystemExit("preregistration hash mismatch: refusing the holdout")
    lock = EV / "holdout_lock.json"
    prior = json.loads(lock.read_text())["runs"] if lock.exists() else []
    lock.write_text(json.dumps({"runs": [*prior, datetime.now(UTC).isoformat()],
                                "prereg_sha256": sha}, indent=1))
    data = {pair: load(pair, "holdout") for pair in PRIMARY + TRANSFER}
    res = {"hypotheses": {}}
    for h, fn in RL.RULES.items():
        prim = [t for pair in PRIMARY for t in run_rule(fn, data[pair], {})]
        res["hypotheses"][h] = {
            "holdout": summarise(prim),
            "by_instrument": {T.HD_NAME[p]: ST.clustered([t for t in prim if t["inst"] == T.HD_NAME[p]], "r_base")
                              for p in PRIMARY},
            "transfer_GER40": summarise(run_rule(fn, data["GRXEUR"], {})),
            "random_direction": random_direction_p(prim) if prim else None,
            "trades": prim,
        }
        print(h, "holdout base", round(res["hypotheses"][h]["holdout"]["base"]["mean"] or 0, 4), flush=True)
    res["n_sessions"] = {T.HD_NAME[k]: len(v) for k, v in data.items()}
    (EV / "results_holdout.json").write_text(json.dumps(res, indent=0, default=str))


def audit():
    """Coverage and quality only: no rule, no return is computed."""
    out = {}
    for pair in PRIMARY + TRANSFER:
        per = {}
        for p in PERIODS:
            a, b = PERIODS[p]
            ss = T.hd_sessions(pair, a, b)
            wd = sum(1 for k in range((b - a).days + 1)
                     if date.fromordinal(a.toordinal() + k).weekday() < 5)
            per[p] = {"weekdays": wd, "valid_sessions": len(ss),
                      "share_valid": len(ss) / wd,
                      "first": str(ss[0].day) if ss else None,
                      "last": str(ss[-1].day) if ss else None,
                      "minutes_filled_mean": sum(s.filled for s in ss) / max(1, len(ss)),
                      "zero_range_bars_share": sum(sum(1 for i in range(len(s))
                                                       if s.h[i] == s.l[i]) for s in ss)
                      / max(1, sum(len(s) for s in ss))}
        out[T.HD_NAME[pair]] = per
    (EV / "data_audit.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def _corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    return cov / (vx * vy) ** 0.5


def clock():
    """Which wall clock HistData stamps its bars in, MEASURED: the minute
    changes of a HistData session against Dukascopy (UTC-stamped bid) on
    the same days, under each candidate clock, at lags -60..+60 minutes.
    Uses only the 2015-16 Dukascopy cache (discovery period)."""
    from zoneinfo import ZoneInfo
    pairs = {"SPXUSD": "USA500IDXUSD", "NSXUSD": "USATECHIDXUSD", "GRXEUR": "DEUIDXEUR"}
    clocks = {"America/New_York": ZoneInfo("America/New_York"), "EST_fixed": "EST",
              "EST_EU (London - 5h)": "EST_EU", "MEASURED (adopted)": "MEASURED"}
    windows = {"winter_2015": (date(2015, 1, 5), date(2015, 2, 27)),
               "us_eu_gap_2015": (date(2015, 3, 9), date(2015, 3, 27)),
               "summer_2015": (date(2015, 4, 1), date(2015, 6, 30))}
    out = {}
    for hp, dp in pairs.items():
        dk = {s.day: s for s in T.sessions(dp, date(2015, 1, 1), date(2015, 7, 31))}
        for cl, tz in clocks.items():
            for w, (a, b) in windows.items():
                hd = {s.day: s for s in T.hd_sessions(hp, a, b, tz=tz)}
                days = sorted(set(hd) & set(dk))[:25]
                res = {}
                for lag in (-60, 0, 60):
                    xs, ys = [], []
                    for d in days:
                        x, y = hd[d], dk[d]
                        for i in range(61, len(x) - 61):
                            xs.append(x.c[i] - x.c[i - 1])
                            ys.append(y.bc[i + lag] - y.bc[i + lag - 1])
                    res[lag] = round(_corr(xs, ys), 3) if xs else None
                out[f"{T.HD_NAME[hp]}|{cl}|{w}"] = {"days": len(days), "corr_by_lag": res}
                print(T.HD_NAME[hp], cl, w, len(days), res, flush=True)
    (EV / "clock_audit.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    {"audit": audit, "clock": clock, "prehold": prehold,
     "holdout": holdout}[sys.argv[1]]()
