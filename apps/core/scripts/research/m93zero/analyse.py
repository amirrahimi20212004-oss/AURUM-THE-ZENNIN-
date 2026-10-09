"""M93-Zero: can accessible information survive actual trading costs?

THE DECISIVE METRIC IS THE PERFECT-FORESIGHT BOUND.

A taker who predicts the direction of the next h seconds PERFECTLY captures
E[|Δmid(h)|] gross and pays a round-trip fee. If

    E[|Δmid(h)|]  <  round-trip cost

then NO signal at horizon h can be profitable as a taker -- not a weak one, not
a strong one, not a perfect one. The bound is set by the fee schedule and the
volatility of the instrument, and no amount of information changes it.

Inverting it gives the MINIMUM VIABLE HORIZON: the shortest h at which perfect
foresight would clear the fee. If that horizon is far longer than the horizon at
which order-book information lives, order-book research is structurally
irrelevant to this venue regardless of what M93 would find.

Also measured, for completeness:
  - aggressor markout (the real informational content of trade flow), signed by
    the M92-corrected maker-side mapping
  - maker economics: spread earned minus adverse selection
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from bisect import bisect_right
from pathlib import Path

RAW = Path(sys.argv[1])
OUT = Path(sys.argv[2])

HORIZONS = (0.5, 1, 2, 5, 10, 30, 60, 300)

# Published Coinbase Exchange taker/maker fees by volume tier, in bps.
# ASSUMPTION: exact tiers require verification; the order of magnitude does not.
FEE_TIERS = {
    "retail (tier 1)": (60.0, 40.0),
    "mid volume": (25.0, 15.0),
    "best published": (5.0, 0.0),
}


def load(path: Path):
    """Return (mid_times, mids, spreads_bps, trades)."""
    mt: list[float] = []
    mids: list[float] = []
    spr: list[float] = []
    trades: list[tuple[float, float, float, str]] = []
    with path.open() as fh:
        for line in fh:
            m = json.loads(line)
            t = m["_recv"]
            if m["type"] == "ticker" and m.get("best_bid") and m.get("best_ask"):
                b, a = float(m["best_bid"]), float(m["best_ask"])
                if a <= b:
                    continue
                mt.append(t)
                mids.append((a + b) / 2)
                spr.append((a - b) / ((a + b) / 2) * 1e4)
            elif m["type"] == "match":
                trades.append((t, float(m["price"]), float(m["size"]), str(m["side"])))
    return mt, mids, spr, trades


def mid_at(mt, mids, t):
    """Last mid at or before t. None if outside the recorded window."""
    i = bisect_right(mt, t) - 1
    return mids[i] if i >= 0 else None


def analyse(path: Path) -> dict | None:
    mt, mids, spr, trades = load(path)
    if len(mt) < 100 or len(trades) < 50:
        return None
    span = mt[-1] - mt[0]

    out: dict = {
        "product": path.stem,
        "window_seconds": span,
        "ticker_updates": len(mt),
        "trades": len(trades),
        "trade_rate_per_s": len(trades) / span,
        "spread_bps": {
            "median": statistics.median(spr),
            "mean": statistics.fmean(spr),
            "p95": sorted(spr)[int(0.95 * len(spr))],
        },
        "horizons": {},
    }

    for h in HORIZONS:
        # --- perfect-foresight bound: mean |move| over h, sampled on the grid
        moves = []
        for i, t in enumerate(mt):
            m0 = mids[i]
            m1 = mid_at(mt, mids, t + h)
            if m1 is None or t + h > mt[-1]:
                continue
            moves.append(abs(m1 - m0) / m0 * 1e4)
        if len(moves) < 30:
            continue

        # --- aggressor markout: side is the MAKER's (M92). sell => buyer lifted.
        mo = []
        for t, _px, _sz, side in trades:
            m0 = mid_at(mt, mids, t)
            m1 = mid_at(mt, mids, t + h)
            if m0 is None or m1 is None or t + h > mt[-1]:
                continue
            s = 1.0 if side == "sell" else -1.0
            mo.append(s * (m1 - m0) / m0 * 1e4)

        pf = statistics.fmean(moves)
        entry = {
            "n_move_samples": len(moves),
            "perfect_foresight_bps": pf,
            "median_abs_move_bps": statistics.median(moves),
            "n_markout_samples": len(mo),
            "aggressor_markout_bps": statistics.fmean(mo) if mo else None,
            "markout_stderr_bps": (
                statistics.stdev(mo) / math.sqrt(len(mo)) if len(mo) > 2 else None
            ),
            "cost_comparison": {},
        }
        for tier, (taker, _maker) in FEE_TIERS.items():
            rt = 2 * taker
            entry["cost_comparison"][tier] = {
                "round_trip_bps": rt,
                "perfect_foresight_over_cost": pf / rt,
                "viable": pf > rt,
            }
        out["horizons"][h] = entry

    # --- minimum viable horizon per fee tier -----------------------------
    out["minimum_viable_horizon_s"] = {}
    for tier, (taker, _maker) in FEE_TIERS.items():
        rt = 2 * taker
        hit = next(
            (
                h
                for h in HORIZONS
                if h in out["horizons"]
                and out["horizons"][h]["perfect_foresight_bps"] > rt
            ),
            None,
        )
        out["minimum_viable_horizon_s"][tier] = hit

    # --- extrapolated minimum viable horizon ------------------------------
    # Fit |move| ~ a * h^b on the measured horizons (diffusive b ~ 0.5), then
    # solve for the h at which perfect foresight equals the round-trip fee.
    # This converts a measured range of seconds into the structural bound.
    hs = [h for h in HORIZONS if h in out["horizons"]]
    if len(hs) >= 4:
        xs = [math.log(h) for h in hs]
        ys = [math.log(out["horizons"][h]["perfect_foresight_bps"]) for h in hs]
        mx, my = statistics.fmean(xs), statistics.fmean(ys)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
        sxx = sum((x - mx) ** 2 for x in xs)
        b = sxy / sxx
        a = math.exp(my - b * mx)
        out["volatility_scaling"] = {
            "form": "E[|move|] = a * h^b, bps",
            "a": a,
            "b_exponent": b,
            "note": "b ~ 0.5 is diffusive; the fit is over the measured range",
        }
        out["extrapolated_min_viable_horizon"] = {}
        for tier, (taker, _m) in FEE_TIERS.items():
            rt = 2 * taker
            h_star = (rt / a) ** (1 / b)
            out["extrapolated_min_viable_horizon"][tier] = {
                "round_trip_bps": rt,
                "horizon_seconds": h_star,
                "horizon_human": (
                    f"{h_star/86400:.1f} days"
                    if h_star > 86400
                    else (
                        f"{h_star/3600:.1f} hours"
                        if h_star > 3600
                        else f"{h_star/60:.1f} min"
                    )
                ),
            }

    # --- maker economics: earn half-spread, pay adverse selection ---------
    med_spread = statistics.median(spr)
    out["maker_economics_bps"] = {}
    for h in (1, 10, 60):
        if h not in out["horizons"]:
            continue
        adv = out["horizons"][h]["aggressor_markout_bps"]
        if adv is None:
            continue
        # A maker is on the opposite side of the aggressor, so adverse
        # selection is the aggressor's markout working against them.
        for tier, (_taker, maker) in FEE_TIERS.items():
            out["maker_economics_bps"][f"h={h}s / {tier}"] = {
                "half_spread_earned": med_spread / 2,
                "adverse_selection": adv,
                "maker_fee": maker,
                "net": med_spread / 2 - adv - maker,
            }
    return out


def main() -> None:
    results = {}
    for f in sorted(RAW.glob("*.jsonl")):
        r = analyse(f)
        if r:
            results[r["product"]] = r
    OUT.write_text(json.dumps(results, indent=1, default=float))

    for p, r in results.items():
        print(
            f"\n{'='*72}\n{p}   window {r['window_seconds']:.0f}s   "
            f"{r['trades']:,} trades ({r['trade_rate_per_s']:.2f}/s)   "
            f"median spread {r['spread_bps']['median']:.4f} bps"
        )
        print(
            f"{'h (s)':>7} {'perfect fore.':>14} {'aggr markout':>14} "
            f"{'±SE':>8} {'PF / RT cost @5bps':>20}"
        )
        for h, e in r["horizons"].items():
            c = e["cost_comparison"]["best published"]
            mo = e["aggressor_markout_bps"]
            se = e["markout_stderr_bps"]
            print(
                f"{h:>7} {e['perfect_foresight_bps']:>14.4f} "
                f"{(f'{mo:+.4f}' if mo is not None else 'n/a'):>14} "
                f"{(f'{se:.4f}' if se else '—'):>8} "
                f"{c['perfect_foresight_over_cost']:>19.4f}x"
            )
        print("  minimum viable horizon (perfect foresight clears round trip):")
        for tier, h in r["minimum_viable_horizon_s"].items():
            print(f"    {tier:<18} {h if h else '> 300 s (none in measured range)'}")
        ex = r.get("extrapolated_min_viable_horizon")
        if ex:
            vs = r["volatility_scaling"]
            print(
                f"  scaling: E[|move|] = {vs['a']:.4f} * h^{vs['b_exponent']:.3f} bps"
            )
            print("  EXTRAPOLATED minimum viable horizon:")
            for tier, d in ex.items():
                print(
                    f"    {tier:<18} {d['horizon_human']:>14}  "
                    f"(vs {d['round_trip_bps']:.0f} bps round trip)"
                )
        me = r.get("maker_economics_bps", {})
        if me:
            print("  maker economics (half-spread earned - adverse selection - fee):")
            for k, v in me.items():
                if "best published" in k:
                    print(
                        f"    {k:<28} half-spread {v['half_spread_earned']:+.4f}  "
                        f"adv sel {v['adverse_selection']:+.4f}  "
                        f"NET {v['net']:+.4f} bps"
                    )
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
