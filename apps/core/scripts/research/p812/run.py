"""P812 driver — the Edge Concentration Atlas, end to end.

Ten phases, in the brief's order, with the discipline that decides
whether any of it means anything: **candidates may only be found on the
discovery years**. Validation is read once a candidate exists, and the
holdout is read once, at the end, with nothing chosen while it is in
view. Every selection function in this file takes discovery rows and
nothing else, and the split is a property of the row rather than an
argument, so a slip would have to be deliberate.
"""

from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import concentration
import crossasset
import features
import gates
import holdout
import interactions
import nulls
import panel
import partition
import score

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p812"
SCRATCH = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad"
)
ROWS = SCRATCH / "p812-rows.pickle"

# The friction the atlas is judged at. Zero is the gross reading; one
# basis point is about a penny on a fifty-dollar share; three is what
# P810 measured as a realistic retail round trip. A condition that only
# works at zero has not been found.
COST_RUNGS = (0.0, 1.0, 3.0, 5.0)
DECIDING_COST = 3.0


def load_rows(*, rebuild=False) -> list[dict]:
    if ROWS.exists() and not rebuild:
        return pickle.loads(ROWS.read_bytes())
    built = panel.build_cached()
    nights = crossasset.build_cached()
    rows = features.assemble(built, nights)
    ROWS.write_bytes(pickle.dumps(rows, protocol=5))
    return rows


def split(rows, name):
    return [r for r in rows if r["_split"] == name]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    report: dict = {}

    print("building the panel and the feature layer", flush=True)
    built = panel.build_cached()
    rows = load_rows()
    names = features.feature_names(rows)
    disc, val, hold = (split(rows, s) for s in ("discovery", "validation", "holdout"))
    report["population"] = {
        "instruments": len(built),
        "trades": len(rows),
        "features": len(names),
        "window": [rows[0]["_day"], rows[-1]["_day"]],
        "splits": {"discovery": len(disc), "validation": len(val), "holdout": len(hold)},
        "split_years": {
            "discovery": [features.DISCOVERY.start, features.DISCOVERY.stop - 1],
            "validation": [features.VALIDATION.start, features.VALIDATION.stop - 1],
            "holdout": [features.HOLDOUT.start, features.HOLDOUT.stop - 1],
        },
        "feature_names": names,
    }
    print(f"  {len(rows):,} trades, {len(names)} features", flush=True)

    print("running the leakage gates", flush=True)
    report["leakage_gates"] = gates.run_all(built)
    if not report["leakage_gates"]["all_pass"]:
        print("  LEAKAGE GATE FAILED - stopping", flush=True)
        (OUT / "atlas.json").write_text(json.dumps(report, indent=1))
        return 1
    print("  all pass", flush=True)

    # ---- phase 2-4: decomposition and concentration ---------------------
    print("phase 2: decomposing every feature (discovery)", flush=True)
    report["phase2_ladders"] = partition.survey(disc, names)
    print("phase 3-4: loss and winner concentration", flush=True)
    report["phase3_4_concentration"] = concentration.analyse(disc, names)
    report["payout_channels"] = {
        s: concentration.payout_channels(g)
        for s, g in (("discovery", disc), ("validation", val),
                     ("holdout", hold), ("all", rows))
    }

    # ---- phase 5: information content -----------------------------------
    print("phase 5: information content of each feature", flush=True)
    report["phase5_information"] = score.rank_features(disc, names)

    # ---- phase 6: interactions ------------------------------------------
    print("phase 6: declared interaction pairs", flush=True)
    report["phase6_interactions"] = {
        f"{c:g}bps": interactions.survey(disc, cost_bps=c)
        for c in (0.0, DECIDING_COST)
    }

    # ---- phase 8: multiple testing --------------------------------------
    print("phase 8: family-wise permutation (this is the slow one)", flush=True)
    report["phase8_multiplicity"] = {}
    for c in (0.0, DECIDING_COST):
        t1 = time.time()
        res = nulls.run(disc, names, cost_bps=c)
        res["bh_t"] = nulls.benjamini_hochberg(res["results"], "p_permutation_t")
        res["bh_spearman"] = nulls.benjamini_hochberg(
            res["results"], "p_permutation_spearman")
        report["phase8_multiplicity"][f"{c:g}bps"] = res
        print(f"  {c:g}bps: max-t p95 {res['null_max_t_p95']}, "
              f"BH discoveries {res['bh_t']['discoveries']} "
              f"({time.time() - t1:.0f}s)", flush=True)

    # ---- phase 7 + 9: the gauntlet, on candidates found in discovery ----
    print("phase 7+9: holdouts, walk-forward and friction", flush=True)
    survivors = candidates(disc, report["phase8_multiplicity"][f"{DECIDING_COST:g}bps"])
    report["candidates"] = {"declared": [c["name"] for c in survivors]}
    tested = {}
    for cand in survivors:
        keep = cand["keep"]
        g = holdout.gauntlet(rows, keep, cand.get("chooser"), cost_bps=DECIDING_COST)
        g["ladder"] = {
            f"{c:g}bps": holdout.contrast(rows, keep, cost_bps=c) for c in COST_RUNGS
        }
        g["source"] = cand["source"]
        tested[cand["name"]] = g
    report["phase7_9_gauntlet"] = tested
    report["survivors"] = [k for k, v in tested.items() if v["verdict"]["survives"]]
    print(f"  {len(tested)} candidates tested, "
          f"{len(report['survivors'])} survive every holdout", flush=True)

    # ---- phase 5 continued: the score, built on discovery only ----------
    print("phase 5: quality score, evaluated out of sample", flush=True)
    chosen = chosen_features(report["phase8_multiplicity"][f"{DECIDING_COST:g}bps"],
                             report["phase5_information"])
    report["quality_score"] = {"features": chosen}
    if chosen:
        model = score.Score([(f, d) for f, d, _ in chosen])
        report["quality_score"]["evaluation"] = {
            name: score.evaluate(g, model, cost_bps=COST_RUNGS)
            for name, g in (("discovery", disc), ("validation", val),
                            ("holdout", hold))
        }
    else:
        report["quality_score"]["evaluation"] = None
        report["quality_score"]["note"] = (
            "No feature cleared the family-wise permutation at the deciding "
            "friction, so no score was built. Building one from features "
            "that failed the correction would be fitting noise."
        )

    (OUT / "atlas.json").write_text(json.dumps(report, indent=1))
    print(f"\nwritten {OUT / 'atlas.json'} in {time.time() - t0:.0f}s", flush=True)
    return 0


def chosen_features(multiplicity, information, *, cap=5):
    """Features admitted to the score: pre-declared rule, applied once.

    A feature must clear Benjamini-Hochberg at the deciding friction on
    the discovery years. Among those, the most informative by mutual
    information are taken, at most five, so that the score cannot become
    a model with more parameters than convictions. The sign is the
    direction the feature had in discovery, and it is never revisited.
    """
    ok = set(multiplicity["bh_t"]["features"]) | set(
        multiplicity["bh_spearman"]["features"])
    ranked = [d for d in information if d["feature"] in ok]
    return [(d["feature"], d["direction"], d["mutual_information_bits"])
            for d in ranked[:cap]]


def candidates(disc, multiplicity):
    """Conditions to put through the gauntlet, derived from discovery only.

    Each surviving feature becomes one condition: keep the better half of
    it, where "better" is the direction it had in the discovery years.
    Halves rather than deciles, because a decile condition that trades
    one day in ten is not a strategy anyone can run and because the half
    is the least selective cut that could show an effect.
    """
    ok = sorted(set(multiplicity["bh_t"]["features"]) |
                set(multiplicity["bh_spearman"]["features"]))
    out = []
    for f in ok:
        sign = score.direction(disc, f)
        if sign == 0:
            continue
        # The cut value is fixed from discovery and then applied
        # everywhere, rather than recomputed per period, so the condition
        # is a real rule and not a moving target.
        cuts = {}
        by_sym: dict[str, list] = {}
        for r in disc:
            v = r.get(f)
            if isinstance(v, (int, float)) and v == v:
                by_sym.setdefault(r["_symbol"], []).append(v)
        for sym, vals in by_sym.items():
            vals.sort()
            cuts[sym] = vals[len(vals) // 2]

        def keep(r, f=f, sign=sign, cuts=cuts):
            v = r.get(f)
            c = cuts.get(r["_symbol"])
            if c is None or not isinstance(v, (int, float)) or v != v:
                return False
            return (v >= c) if sign > 0 else (v <= c)

        def chooser(past, f=f):
            by: dict[str, list] = {}
            for r in past:
                v = r.get(f)
                if isinstance(v, (int, float)) and v == v:
                    by.setdefault(r["_symbol"], []).append(v)
            if not by:
                return None
            live = {s: sorted(v)[len(v) // 2] for s, v in by.items() if len(v) > 20}
            sgn = score.direction(past, f)
            if sgn == 0 or not live:
                return None

            def pick(r, live=live, sgn=sgn, f=f):
                v = r.get(f)
                c = live.get(r["_symbol"])
                if c is None or not isinstance(v, (int, float)) or v != v:
                    return False
                return (v >= c) if sgn > 0 else (v <= c)
            return pick

        out.append({
            "name": f"{f}_{'high' if sign > 0 else 'low'}_half",
            "source": {"feature": f, "direction": sign, "cut": "instrument median"},
            "keep": keep,
            "chooser": chooser,
        })
    return out


if __name__ == "__main__":
    raise SystemExit(main())
