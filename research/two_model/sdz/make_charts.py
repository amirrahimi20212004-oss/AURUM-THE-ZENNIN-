"""SDZ representative charts (static PNG for the report). Palette: dataviz reference slots 1-3 (validated all-pairs,
light surface); aqua is below 3:1, so every series is direct-labelled and the report carries the numbers in tables.
Run after run_sdz.py (both variants). Example events are chosen by rule (first chronological of each outcome type),
never by appearance.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import run_sdz as RS
import sdz

HERE = Path(__file__).resolve().parent
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
S1, S2, S3 = "#2a78d6", "#eb6834", "#1baf7a"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.facecolor": SURF, "figure.facecolor": SURF,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.6})


def paths_after_break(m, rows, horizon=120):
    """Mean cumulative return (ATR) in the break direction, minute by minute after the entry reference."""
    P = []
    for _, r in rows.iterrows():
        kd = int(r.D_5m)
        z = sdz.Zone(r.kind, r.zone_lo, r.zone_hi, r.s, 0, r.atr, 0, 0)
        zl, zh, O, H, L, C = sdz.mirror(z, m.O[r.s], m.H[r.s], m.L[r.s], m.C[r.s])
        if kd + 1 >= 390:
            continue
        e = O[kd + 1]
        p = np.full(horizon + 1, np.nan)
        j = np.arange(horizon + 1)
        ok = kd + 1 + j < 390
        p[ok] = (e - C[kd + 1 + j[ok]]) / r.atr
        P.append(p)
    return np.array(P)


def matched_paths(m, atr_min, rows, per=20, horizon=120):
    ok = np.flatnonzero(m.tradeable & (m.split == "DEV"))
    pool = [(s, k, m.days[s].year, atr_min[s, k], m.C[s, k] - m.C[s, k - 60], int(9 + (k + 30) // 60))
            for s in ok for k in range(60, 325, 5)]
    Pool = pd.DataFrame(pool, columns=["s", "k", "year", "atr", "mv60", "hour"]).dropna()
    cuts = {y: np.nanquantile(g.atr, [1 / 3, 2 / 3]) for y, g in Pool.groupby("year")}
    Pool["at"] = [int(np.searchsorted(cuts[y], a)) for y, a in zip(Pool.year, Pool.atr)]
    groups = {key: g for key, g in Pool.groupby(["year", "at", "hour"])}
    rng = np.random.default_rng(RS.SEED)
    out = []
    for _, r in rows.iterrows():
        kd = int(r.D_5m)
        if kd + 1 >= 385:
            continue
        d = -1 if r.kind == "demand" else 1
        sgn = np.sign(d * (m.C[r.s, kd] - m.C[r.s, max(0, kd - 60)]))
        g = groups.get((r.year, int(np.searchsorted(cuts[r.year], r.atr)), int(9 + (kd + 30) // 60)))
        if g is None:
            continue
        g = g[(g.s != r.s) & (np.sign(d * g.mv60) == sgn)]
        if len(g) == 0:
            continue
        for _, c in g.iloc[rng.integers(0, len(g), per)].iterrows():
            s, k = int(c.s), int(c.k)
            e = m.O[s, k + 1]
            j = np.arange(horizon + 1)
            p = np.full(horizon + 1, np.nan)
            okj = k + 1 + j < 390
            p[okj] = d * (m.C[s, k + 1 + j[okj]] - e) / atr_min[s, k]
            out.append(p)
    return np.array(out)


def _complete(P):
    """Keep only paths with the full 0..120 window, so the averaged composition is constant across minutes."""
    return P[~np.isnan(P).any(1)] if len(P) else P


def _band(P, groups, b=1000, seed=RS.SEED):
    u, inv = np.unique(groups, return_inverse=True)
    idx = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(seed)
    bs = np.array([P[np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])].mean(0) for _ in range(b)])
    return np.quantile(bs, 0.025, 0), np.quantile(bs, 0.975, 0)


def chart_paths(m, atr_min, outdir, label):
    sd_ = pd.read_csv(outdir / "primary_breaks.csv")
    allE = pd.read_csv(outdir / "interactions_all.csv")
    sw = RS.dedupe_breaks(allE[(allE.source == "swing") & (allE.reb_class == "meaningful") & (allE.Cv >= 0)])
    Pp = paths_after_break(m, sd_)
    keep = ~np.isnan(Pp).any(1)
    groups = sd_[[int(k) + 1 < 390 for k in sd_.D_5m]].s.values[keep]
    series = [("Rejection → revisit → break", "Pattern", _complete(Pp), S1),
              ("Matched random entries (same year, ATR tercile, trend sign, hour)", "Matched random",
               _complete(matched_paths(m, atr_min, sd_)), S2),
              ("Same sequence at ordinary swing levels", "Swing levels", _complete(paths_after_break(m, sw)), S3)]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = np.arange(121)
    if len(series[0][2]) >= 5:
        lo, hi = _band(series[0][2], groups)
        ax.fill_between(x, lo, hi, color=S1, alpha=0.12, lw=0, label="Pattern 95% CI (session-clustered)")
    for name, short, P, col in series:
        mu = P.mean(0)
        ax.plot(x, mu, color=col, lw=2, solid_capstyle="round", label=f"{name} (n={len(P)})")
        ax.annotate(short, (x[-1], mu[-1]), xytext=(6, 0), textcoords="offset points", color=INK, va="center",
                    fontsize=9)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_xlim(0, 120)
    ax.set_xlabel("Minutes after the break-confirmation entry (events with a complete 120-min window)")
    ax.set_ylabel("Mean move in break direction (× ATR15)")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    fig.suptitle(f"Mean move after the zone break vs controls ({label})", x=0.01, ha="left", color=INK, fontsize=11)
    fig.subplots_adjust(left=0.09, right=0.86, top=0.9, bottom=0.12)
    fig.savefig(outdir / "chart_continuation_paths.png", dpi=200)
    plt.close(fig)


def chart_q1(outdir, label):
    E = pd.read_csv(outdir / "interactions_all.csv")
    sd_ = E[E.source == "sd"]
    cls = [("No substantial rebound (<0.25 ATR)", "none"), ("Smaller rebound (0.25–1 ATR)", "small"),
           ("Meaningful rebound (≥1 ATR)", "meaningful")]
    vals, los, his, ns = [], [], [], []
    for _, c in cls:
        g = sd_[sd_.reb_class == c]
        b = RS.cboot((g.D_5m >= 0).astype(float), g.s)
        vals.append(b["est"]); los.append(b["lo"]); his.append(b["hi"]); ns.append(b["n"])
    fig, ax = plt.subplots(figsize=(8, 3.2))
    y = np.arange(3)[::-1]
    ax.barh(y, vals, height=0.5, color=S1)
    ax.errorbar(vals, y, xerr=[np.array(vals) - los, np.array(his) - vals], fmt="none", ecolor=INK2, lw=1, capsize=3)
    for yi, v, h_, n_ in zip(y, vals, his, ns):
        ax.text(h_ + 0.02, yi, f"{100 * v:.0f}%  (n={n_})", va="center", color=INK, fontsize=9)
    ax.set_yticks(y); ax.set_yticklabels([c[0] for c in cls])
    ax.set_xlim(0, 1.15); ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlabel("Zone broken by the session close (5-min close beyond the far boundary)\n"
                  "whiskers: 95% session-clustered CI")
    fig.suptitle(f"Same-session zone failure by size of the initial rebound ({label})", x=0.01, ha="left",
                 color=INK, fontsize=11)
    ax.grid(axis="y", visible=False)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(outdir / "chart_q1_by_rebound.png", dpi=200)
    plt.close(fig)


def chart_examples(m, outdir, label):
    E = pd.read_csv(outdir / "interactions_all.csv")
    M = E[(E.source == "sd") & (E.reb_class == "meaningful")].sort_values(["s", "A"])
    picks = [("Demand zone fails", M[(M.kind == "demand") & (M.D_5m >= 0) & (M.Cv >= 0)]),
             ("Supply zone fails", M[(M.kind == "supply") & (M.D_5m >= 0) & (M.Cv >= 0)]),
             ("Zone revisited but holds", M[(M.Cv >= 0) & (M.D_5m < 0)])]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, (title, g) in zip(axes, picks):
        if not len(g):
            ax.set_visible(False); continue
        r = g.iloc[0]
        s = int(r.s)
        a0 = max(0, int(r.A) - 30)
        a1 = min(389, (int(r.D_5m) if r.D_5m >= 0 else int(r.Cv)) + 90)
        t = np.arange(a0, a1 + 1)
        ax.fill_between(t, m.L[s, a0:a1 + 1], m.H[s, a0:a1 + 1], color=S1, alpha=0.2, lw=0)
        ax.plot(t, m.C[s, a0:a1 + 1], color=S1, lw=1.5)
        ax.axhspan(r.zone_lo, r.zone_hi, color=S2, alpha=0.25, lw=0)
        for key, lab in (("A", "A"), ("B", "B"), ("Cv", "C"), ("D_5m", "D")):
            k = int(r[key])
            if k >= 0:
                # A and C are defined by the bar's extreme reaching the zone; B and D by closes
                yv = (m.L[s, k] if r.kind == "demand" else m.H[s, k]) if key in ("A", "Cv") else m.C[s, k]
                off = -14 if (key in ("A", "Cv")) == (r.kind == "demand") else 8
                ax.annotate(lab, (k, yv), xytext=(0, off), textcoords="offset points", ha="center",
                            color=INK, fontsize=9, fontweight="bold")
                ax.plot([k], [yv], "o", ms=5, color=INK, mec=SURF, mew=1.5)
        hh = lambda k: f"{9 + (k + 30) // 60:02d}:{(k + 30) % 60:02d}"
        ticks = np.linspace(a0, a1, 4).astype(int)
        ax.set_xticks(ticks); ax.set_xticklabels([hh(k) for k in ticks])
        ax.set_title(f"{title}\n{r.date} ({r.kind} zone shaded)", loc="left", color=INK, fontsize=10)
    fig.suptitle(f"First chronological example of each outcome ({label}). Line: 1-min close; light band: 1-min "
                 "high-low; A interaction, B rebound confirmed, C revisit, D 5-min close break", x=0.01, ha="left",
                 color=INK2, fontsize=9)
    fig.tight_layout()
    fig.savefig(outdir / "chart_examples.png", dpi=200)
    plt.close(fig)


def main():
    m = RS.load()
    atr_min, _ = sdz.atr15_by_minute(m.O, m.H, m.L, m.C)
    for outdir, label in ((HERE / "out_loose_posthoc", "post-hoc looser zones"), (HERE / "out", "primary frozen zones")):
        chart_q1(outdir, label)
        chart_paths(m, atr_min, outdir, label)
        chart_examples(m, outdir, label)
        print("charts ->", outdir)


if __name__ == "__main__":
    main()
