"""P810 adversarial review — try to destroy confidence in the edge.

The rule was published in 2023 on a window running 2016-01-01 to
2023-02-17. Everything before that window and everything after it is out
of sample with respect to the publication, and that split is the single
most informative durability test available here: it is the only one
where the authors' own choices could not have reached.

The rest of this module attacks the same number from every other angle
the brief names - sample, era, instrument, concentration, convention and
tail - and keeps only what survives.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p809"))

import edge as ed
import meta as mt
import stability as st
from data import api_key, full_sessions, load, sessions
from intrabar import census, resolve

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p810"
ONE_MIN = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p809/cache"
)
SEED = 20260930
PRIMARY = "QQQ"

# The published paper's own sample. Everything outside it is out of
# sample with respect to the publication.
PAPER_START = "2016-01-01"
PAPER_END = "2023-02-17"


def summarise(rows, value, label, *, seed=SEED):
    v = [value(r) for r in rows]
    if len(v) < 30:
        return {"label": label, "trades": len(v), "testable": False}
    d = ed.describe(v, seed=seed)
    d["label"] = label
    return d


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = ed.build_cached()
    q = [r for r in rows if r.symbol == PRIMARY]
    gross = lambda r: r.gross_r  # noqa: E731
    paper_cost = lambda r: r.net_r_per_share(ed.PAPER_COST)  # noqa: E731
    result: dict[str, object] = {}

    # ---- 1. the publication split -------------------------------------
    print("publication split", flush=True)
    pub: dict[str, object] = {}
    for label, value in (("gross", gross), ("at_paper_cost", paper_cost)):
        before = [r for r in q if r.day < PAPER_START]
        inside = [r for r in q if PAPER_START <= r.day <= PAPER_END]
        after = [r for r in q if r.day > PAPER_END]
        pub[label] = {
            "before_the_paper_window": summarise(before, value, f"< {PAPER_START}"),
            "the_paper_window": summarise(inside, value, f"{PAPER_START}..{PAPER_END}"),
            "after_the_paper_window": summarise(after, value, f"> {PAPER_END}"),
        }
        # pooled across all fifteen instruments, same split
        pub[label]["all_instruments_after"] = summarise(
            [r for r in rows if r.day > PAPER_END], value, "pooled, post-publication")
        pub[label]["all_instruments_before"] = summarise(
            [r for r in rows if r.day < PAPER_START], value, "pooled, pre-publication")
    pub["note"] = (
        "Zarattini and Aziz published in 2023 on 2016-01-01 to 2023-02-17. "
        "The window before it is out of sample because the authors did not "
        "use it; the window after it is out of sample in the stronger sense "
        "that it had not happened yet, and is the only stretch in which the "
        "rule could have been competed away by its own publication."
    )
    result["publication_split"] = pub
    a = pub["gross"]["after_the_paper_window"]
    i = pub["gross"]["the_paper_window"]
    print(f"  in-window {i['mean']:+.4f}  post-publication {a['mean']:+.4f} "
          f"(n={a['trades'] if 'trades' in a else a['n']})", flush=True)

    # ---- 2. era, sample and instrument dependence ----------------------
    print("dependence attacks", flush=True)
    attacks = []
    vals = [gross(r) for r in q]
    base = st.mean(vals)
    attacks.append({"attack": "nothing removed", "mean": round(base, 6),
                    "trades": len(vals)})
    ranked = sorted(q, key=lambda r: -r.gross_r)
    for k, name in ((1, "the single best trade"), (10, "the best ten trades"),
                    (43, "the best 1% of trades")):
        drop = {id(x) for x in ranked[:k]}
        v = [gross(r) for r in q if id(r) not in drop]
        attacks.append({"attack": f"without {name}", "mean": round(st.mean(v), 6),
                        "trades": len(v)})
    by_year = st.buckets(q, lambda r: r.year)
    best_year = max(by_year, key=lambda y: sum(gross(r) for r in by_year[y]))
    v = [gross(r) for r in q if str(r.year) != best_year]
    attacks.append({"attack": f"without the best year ({best_year})",
                    "mean": round(st.mean(v), 6), "trades": len(v)})
    v = [gross(r) for r in q if r.exit_reason != "target"]
    attacks.append({"attack": "without every ten-R target hit",
                    "mean": round(st.mean(v), 6), "trades": len(v)})
    for cut in (2013, 2016, 2020):
        v = [gross(r) for r in q if r.year >= cut]
        attacks.append({"attack": f"{cut} onward only", "mean": round(st.mean(v), 6),
                        "trades": len(v)})
    pooled = [gross(r) for r in rows]
    attacks.append({"attack": "all fifteen instruments pooled",
                    "mean": round(st.mean(pooled), 6), "trades": len(pooled)})
    for cls in sorted({r.asset_class for r in rows}):
        v = [gross(r) for r in rows if r.asset_class != cls]
        attacks.append({"attack": f"pooled without {cls}", "mean": round(st.mean(v), 6),
                        "trades": len(v)})
    v = [gross(r) for r in rows if r.symbol != PRIMARY]
    attacks.append({"attack": f"pooled without {PRIMARY}", "mean": round(st.mean(v), 6),
                    "trades": len(v)})
    result["dependence"] = {"rows": attacks}

    # ---- 3. the intrabar convention, on the published rule -------------
    print("intrabar convention", flush=True)
    key = api_key(ed.REPO / "apps" / "core" / ".env")
    raw = load(key, PRIMARY, ed.YEARS, ed.CACHE)
    built = {s.day: s for s in full_sessions(sessions(PRIMARY, raw),
                                             expected=ed.BARS_PER_SESSION)}
    fine: dict[str, object] = {}
    for year in sorted({r.day[:4] for r in q}):
        p = ONE_MIN / f"QQQ-1m-{year}.json"
        if p.exists():
            import tape
            fine.update(tape.to_sessions("QQQ", json.loads(p.read_text())))
    five_s, five_t, one_s, one_t = [], [], [], []
    amb5 = amb1 = covered = 0
    for r in q:
        s = built.get(r.day)
        if s is None:
            continue
        target = r.entry + r.direction * 10.0 * r.risk_per_share
        stop = r.entry - r.direction * r.risk_per_share
        args = (r.entry, stop, target, r.direction)
        cb = s.bars[1:]
        five_s.append(resolve(cb, *args, order="stop_first").gross_r)
        five_t.append(resolve(cb, *args, order="target_first").gross_r)
        if census(cb, *args)["ambiguous"]:
            amb5 += 1
        f = fine.get(r.day)
        if f is None:
            continue
        fb = [b for b in f.bars if b.ts >= s.bars[1].ts]
        if not fb:
            continue
        covered += 1
        one_s.append(resolve(fb, *args, order="stop_first").gross_r)
        one_t.append(resolve(fb, *args, order="target_first").gross_r)
        if census(fb, *args)["ambiguous"]:
            amb1 += 1
    result["convention"] = {
        "five_minute_stop_first": round(st.mean(five_s), 6),
        "five_minute_target_first": round(st.mean(five_t), 6),
        "five_minute_width": round(st.mean(five_t) - st.mean(five_s), 6),
        "five_minute_ambiguous_trades": amb5,
        "one_minute_sessions_covered": covered,
        "one_minute_stop_first": round(st.mean(one_s), 6) if one_s else None,
        "one_minute_target_first": round(st.mean(one_t), 6) if one_t else None,
        "one_minute_width": round(st.mean(one_t) - st.mean(one_s), 6) if one_t else None,
        "one_minute_ambiguous_trades": amb1,
        "note": (
            "P809 measured this for the wide and narrow sides of a forced "
            "pair. Here it is measured for the published rule itself: how "
            "much of its expectancy rests on the choice P804 had to make "
            "when one candle spans both barriers."
        ),
    }
    print(f"  convention width {result['convention']['five_minute_width']:+.4f} R at 5m, "
          f"{result['convention']['one_minute_width']:+.4f} R at 1m", flush=True)

    # ---- 4. statistical fragility --------------------------------------
    print("fragility", flush=True)
    ys = sorted({r.year for r in q})
    yearly = [st.mean([gross(r) for r in q if r.year == y]) for y in ys]
    pos = sum(1 for x in yearly if x > 0)
    k = len(yearly)
    sign_p = 2 * sum(math.comb(k, i) for i in range(pos, k + 1)) / (2 ** k)
    winsor = sorted(vals)
    lo, hi = winsor[int(0.01 * len(winsor))], winsor[int(0.99 * len(winsor)) - 1]
    wins = [min(max(v, lo), hi) for v in vals]
    rng = random.Random(SEED)
    boot = sorted(st.mean(rng.choices(vals, k=len(vals))) for _ in range(4000))
    result["fragility"] = {
        "years": k,
        "years_positive": pos,
        "sign_test_p": round(min(1.0, sign_p), 5),
        "winsorised_1pct_mean": round(st.mean(wins), 6),
        "raw_mean": round(base, 6),
        "share_of_mean_surviving_winsorisation": round(st.mean(wins) / base, 4)
        if base else None,
        "bootstrap_share_positive": round(sum(1 for b in boot if b > 0) / len(boot), 4),
        "note": (
            "Nineteen years is the whole sample and the sign test treats "
            "each as one observation, which is the most conservative "
            "reading available. Winsorising at 1% caps the ten-R hits and "
            "shows how much of the mean is the tail."
        ),
    }

    # ---- 5. what a new market would return -----------------------------
    per_class: dict[str, list] = {}
    for r in rows:
        per_class.setdefault(r.asset_class, []).append(r)
    cls_eff, cls_var, cls_names = [], [], []
    for cls, g in sorted(per_class.items()):
        v = [gross(r) for r in g]
        cls_names.append(cls)
        cls_eff.append(st.mean(v))
        cls_var.append((st.stdev(v) ** 2) / len(v))
    across = mt.random_effects(cls_eff, cls_var)
    result["new_market"] = {
        "classes": cls_names,
        "effects": [round(x, 6) for x in cls_eff],
        "random_effects": across.to_dict(),
    }

    (OUT / "adversarial.json").write_text(json.dumps(result, indent=2))
    print("written", OUT / "adversarial.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
