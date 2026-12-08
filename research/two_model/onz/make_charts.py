"""ONZ charts (static PNG for the report), drawn AFTER the single run from the frozen outputs in out/.

Palette: three validated categorical slots on a light surface (the green is below 3:1 against the surface, so every
series is direct-labelled and the report carries all numbers in tables). Example events are chosen by rule (first
chronological case of each outcome), never by appearance. No statistic is computed here that is not in out/.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import onz
from onz_data import NS, build

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
S1, S2, S3 = "#2a78d6", "#eb6834", "#1baf7a"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": SURF, "figure.facecolor": SURF,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.6})
HLAB = {15: "15 min", 30: "30 min", 60: "1 h", 120: "2 h", 240: "4 h", 1380: "1 day"}


def chart_funnel(R, E):
    M = E[E.reb_class == "meaningful"]
    rows = [("Meaningful rebounds", len(M)), ("Returned to the zone", int((M.Cv >= 0).sum())),
            ("First confirmed break", int((M.D1 >= 0).sum())), ("First break reclaimed within a day", int((M.F1 >= 0).sum())),
            ("Second confirmed break", int((M.D2 >= 0).sum()))]
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    y = np.arange(len(rows))[::-1]
    v = [r[1] for r in rows]
    ax.set_axisbelow(True)
    ax.barh(y, v, height=0.55, color=S1)
    for yi, n in zip(y, v):
        ax.text(n + 8, yi, f"{n}  ({100 * n / v[0]:.0f}%)", va="center", color=INK, fontsize=9)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], color=INK)
    ax.set_xlim(0, v[0] * 1.18); ax.set_xlabel("Zones, one sequence per zone (percentages are of meaningful rebounds)")
    ax.grid(axis="y", visible=False)
    fig.suptitle("From rebound to second break: event counts, 2017–2021", x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(OUT / "chart_funnel.png", dpi=200); plt.close(fig)


def chart_continuation(R):
    H = list(onz.HORIZONS)
    x = np.arange(len(H))
    m = R["matched"]["first_break"]
    series = [("First break after the full sequence", "Full sequence", [R["continuation"]["first_break"][f"ret{h}_u"] for h in H], S1),
              ("Matched random entries", "Matched random", [m[f"ret{h}_u"]["matched"] for h in H], S2),
              ("Ordinary break after a smaller rebound", "Ordinary break", [R["continuation"]["ordinary_break_small_rebound"][f"ret{h}_u"] for h in H], S3)]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    d = series[0][2]
    ax.fill_between(x, [v["lo"] for v in d], [v["hi"] for v in d], color=S1, alpha=0.12, lw=0,
                    label="Full sequence 95% interval (week-clustered)")
    ends = []
    for name, short, d, col in series:
        est = [v["est"] for v in d]
        ax.plot(x, est, color=col, lw=2, marker="o", ms=5, mec=SURF, mew=1.2, solid_capstyle="round",
                label=f"{name} (n={d[4]['n']} at 4 h)")
        ends.append((est[-1], short))
    ys = [e for e, _ in ends]
    for (e, short), off in zip(ends, np.argsort(np.argsort(ys))):
        ax.annotate(short, (x[-1], e), xytext=(8, 0), textcoords="offset points", color=INK, va="center", fontsize=9)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels([HLAB[h] for h in H])
    ax.set_xlabel("Time after the break bar closes (trading time)")
    ax.set_ylabel("Mean move in the break direction (× U)")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    fig.suptitle("Mean move after a zone break, by horizon", x=0.01, ha="left", color=INK, fontsize=11)
    fig.subplots_adjust(left=0.09, right=0.84, top=0.9, bottom=0.12)
    fig.savefig(OUT / "chart_continuation.png", dpi=200); plt.close(fig)


def chart_policies(R):
    P, mt = R["policies"], R["matched"]
    rows = [("P1  First confirmed break", P["P1_first_break__target_1.5R"]["net_pts"], S1),
            ("P2  Second confirmed break", P["P2_second_break__target_1.5R"]["net_pts"], S1),
            ("P3  Retest confirmation", P["P3_retest_confirmation__target_1.5R"]["net_pts"], S1),
            ("Control: ordinary zone break", P["C_ordinary_break__target_1.5R"]["net_pts"], S2),
            ("Control: matched random entries (P1 stops)", mt["first_break"]["trade_net_pts"]["matched"], S2)]
    fig, ax = plt.subplots(figsize=(9.6, 3.9))
    y = np.arange(len(rows))[::-1]
    for yi, (lab, d, col) in zip(y, rows):
        ax.plot([d["lo"], d["hi"]], [yi, yi], color=col, lw=2, solid_capstyle="round")
        ax.plot([d["est"]], [yi], "o", ms=7, color=col, mec=SURF, mew=1.5)
        ax.text(d["hi"] + 0.4, yi, f"{d['est']:+.2f}  [{d['lo']:+.2f}, {d['hi']:+.2f}]  n={d['n']}", va="center", color=INK, fontsize=9)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], color=INK)
    ax.set_xlim(-9, 19); ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_axisbelow(True)
    ax.set_xlabel("Net points per trade after costs (dot: mean; line: 95% week-clustered interval)")
    ax.grid(axis="y", visible=False)
    ax.plot([], [], "o-", color=S1, label="Entry policies (stop beyond zone, 1.5R target, 1-day limit)")
    ax.plot([], [], "o-", color=S2, label="Controls (same exit rules)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=8)
    fig.suptitle("Net expectancy of the three entry policies and two controls", x=0.01, ha="left", color=INK, fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(OUT / "chart_policies.png", dpi=200); plt.close(fig)


def chart_examples(E, g):
    M = E[E.reb_class == "meaningful"].sort_values("B")
    full = M.D1 + NS <= M.seg_end
    picks = [("First break reclaimed, then a second break", M[(M.F1 >= 0) & (M.D2 >= 0)]),
             ("First break not reclaimed within a day", M[(M.D1 >= 0) & (M.F1 < 0) & full]),
             ("Returned to the zone and held", M[(M.Cv >= 0) & (M.D1 < 0)])]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    chosen = []
    for ax, (title, sub) in zip(axes, picks):
        r = sub.iloc[0]
        chosen.append(dict(case=title, zone=int(r.zone), kind=r.kind, created=r.t_create, touch=r.t_A))
        last = max(int(r[k]) for k in ("A", "B", "Cv", "D1", "F1", "D2"))
        a0, a1 = max(int(r.n_create) - 120, 0), min(last + 240, int(r.seg_end))
        t = np.arange(a0, a1 + 1)
        ax.fill_between(t, g.L[a0:a1 + 1], g.H[a0:a1 + 1], color=S1, alpha=0.2, lw=0)
        ax.plot(t, g.C[a0:a1 + 1], color=S1, lw=1.2)
        ax.axhspan(r.lo, r.hi, color=S2, alpha=0.25, lw=0)
        dem = r.kind == "demand"
        for key, lab in (("A", "A"), ("B", "B"), ("Cv", "C"), ("D1", "D1"), ("F1", "F"), ("D2", "D2")):
            k = int(r[key])
            if k < 0:
                continue
            yv = (g.L[k] if dem else g.H[k]) if key in ("A", "Cv") else g.C[k]
            below = (key in ("A", "Cv", "D1", "D2")) == dem
            ax.annotate(lab, (k, yv), xytext=(0, -14 if below else 8), textcoords="offset points", ha="center",
                        color=INK, fontsize=9, fontweight="bold")
            ax.plot([k], [yv], "o", ms=5, color=INK, mec=SURF, mew=1.5)
        ticks = np.linspace(a0, a1, 4).astype(int)
        ts = pd.to_datetime(g.days[ticks // NS]) - pd.Timedelta(days=1) + pd.to_timedelta(18 * 60 + ticks % NS, unit="min")
        ax.set_xticks(ticks); ax.set_xticklabels([x.strftime("%d %b\n%H:%M") for x in ts], fontsize=8)
        ax.set_title(f"{title}\n{r.kind} zone (shaded), touched {str(r.t_A)[:16]} ET", loc="left", color=INK, fontsize=9.5)
    fig.suptitle("First chronological example of each outcome, chosen by rule. Line: 1-min close; band: 1-min high–low. "
                 "A touch, B rebound, C return, D1 first break, F reclaim, D2 second break", x=0.01, ha="left", color=INK2, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(OUT / "chart_examples.png", dpi=200); plt.close(fig)
    json.dump(chosen, open(OUT / "chart_examples.json", "w"), indent=1)


def main():
    R = json.load(open(OUT / "onz_results.json"))
    E = pd.read_csv(OUT / "events.csv")
    chart_funnel(R, E)
    chart_continuation(R)
    chart_policies(R)
    chart_examples(E, build())
    print("charts ->", OUT)


if __name__ == "__main__":
    main()
