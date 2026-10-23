"""S02 core: total returns, month-end events, causal signals, HAC regression.

Definitions (frozen by docs/evidence/aree/10-s02-preregistration.md):

* Sessions come from the NYSE rule calendar (s02_data.sessions), so event
  dates are known ex ante. E(m) is the last session of month m. D = E - k,
  and E(m-1) is the previous month's last session.
* Total-return index: TR[t] = TR[t-1] * (close[t] + div[t]) / close[t-1],
  where div[t] is a distribution whose ex-date is t. A value at t is
  available only after the 16:00 ET close of t.
* Signal (primary): x = ln TR_eq[D-1]/TR_eq[E(m-1)] - ln TR_bd[D-1]/TR_bd[E(m-1)].
  Latest input: close of D-1 and ex-dates <= D-1. The decision comes after
  that, and entry is at the close of D: one full session later.
* Outcome: y = ln TR_eq[E]/TR_eq[D] - ln TR_bd[E]/TR_bd[D], the k sessions
  D+1..E.

Every signal function receives a `View` truncated at its last permitted
index. Any later index raises IndexError. Tests poison all later data and
require identical signals.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date


class View:
    """Read access to a total-return index up to and including `upto`."""

    def __init__(self, tr: list[float], upto: int) -> None:
        self._tr, self._upto = tr, upto

    def __getitem__(self, i: int) -> float:
        if i < 0 or i > self._upto:
            raise IndexError(f"index {i} not available at decision index {self._upto}")
        return self._tr[i]


def total_return_index(
    days: list[date], close: dict[date, float], divs: dict[date, float]
) -> list[float]:
    """TR on the calendar `days`. Raises on a missing close (never filled)."""
    tr = [1.0]
    for i in range(1, len(days)):
        c0, c1 = close[days[i - 1]], close[days[i]]
        tr.append(tr[-1] * (c1 + divs.get(days[i], 0.0)) / c0)
    return tr


@dataclass(frozen=True)
class Event:
    month: str  # YYYY-MM
    e_prev: int  # index of the previous month's last session
    d: int  # decision index: entry at the close of d
    e: int  # index of this month's last session
    quarter_end: bool


def month_ends(days: list[date]) -> dict[str, int]:
    out: dict[str, int] = {}
    for i, d in enumerate(days):
        out[f"{d.year}-{d.month:02d}"] = i  # last assignment wins: last session
    return out


def month_starts(days: list[date]) -> dict[str, int]:
    out: dict[str, int] = {}
    for i, d in enumerate(days):
        out.setdefault(f"{d.year}-{d.month:02d}", i)
    return out


def events(
    days: list[date], k: int = 5, anchor: str = "end", anchor_session: int = 8
) -> list[Event]:
    """anchor='end': D = E - k. anchor='mid': a placebo window whose last
    session is session number `anchor_session` + k of the month (1-based),
    so D is session `anchor_session` and the signal ends at session
    `anchor_session` - 1."""
    me, ms = month_ends(days), month_starts(days)
    keys = sorted(me)
    out = []
    for j in range(1, len(keys)):
        m, prev = keys[j], keys[j - 1]
        e_prev = me[prev]
        if anchor == "end":
            e = me[m]
            d = e - k
        else:
            d = ms[m] + anchor_session - 1
            e = d + k
            if e >= me[m] - 5:  # must not overlap the true month-end window
                continue
        if d - 1 <= e_prev:
            continue
        out.append(Event(m, e_prev, d, e, int(m[5:]) in (3, 6, 9, 12)))
    return out


def mtd_signal(eq: View, bd: View, ev: Event) -> float:
    """Primary signal. Reads only indices <= ev.d - 1."""
    a = math.log(eq[ev.d - 1] / eq[ev.e_prev])
    b = math.log(bd[ev.d - 1] / bd[ev.e_prev])
    return a - b


def trailing_signal(eq: View, bd: View, ev: Event, n: int = 21) -> float:
    """Variant V4: trailing n-session relative total return to D-1."""
    lo = ev.d - 1 - n
    return math.log(eq[ev.d - 1] / eq[lo]) - math.log(bd[ev.d - 1] / bd[lo])


def spread_return(eq: list[float], bd: list[float], a: int, b: int) -> float:
    """Outcome from the close of index a to the close of index b (b > a)."""
    return math.log(eq[b] / eq[a]) - math.log(bd[b] / bd[a])


# ------------------------------------------------------------ statistics
def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    m = [[*row, b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c], strict=True)]
    return [m[i][n] / m[i][i] for i in range(n)]


def _inv(a: list[list[float]]) -> list[list[float]]:
    n = len(a)
    cols = [_solve(a, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def ols_hac(
    x_rows: list[list[float]], y: list[float], lag: int = 3
) -> dict[str, list[float]]:
    """OLS with Newey-West (Bartlett) HAC covariance over the time order of
    the rows. Rows are events in calendar order; there is one row per month
    and per group in stacked designs (same-month rows are summed into one
    score before the HAC, so they are treated as one dependent unit)."""
    n, k = len(y), len(x_rows[0])
    xtx = [[sum(r[i] * r[j] for r in x_rows) for j in range(k)] for i in range(k)]
    xty = [sum(r[i] * yy for r, yy in zip(x_rows, y, strict=True)) for i in range(k)]
    beta = _solve(xtx, xty)
    e = [
        yy - sum(b * v for b, v in zip(beta, r, strict=True))
        for r, yy in zip(x_rows, y, strict=True)
    ]
    u = [[r[i] * ee for i in range(k)] for r, ee in zip(x_rows, e, strict=True)]
    meat = [[sum(ut[i] * ut[j] for ut in u) for j in range(k)] for i in range(k)]
    for l_ in range(1, lag + 1):
        w = 1 - l_ / (lag + 1)
        for t in range(l_, n):
            for i in range(k):
                for j in range(k):
                    meat[i][j] += w * (u[t][i] * u[t - l_][j] + u[t - l_][i] * u[t][j])
    bread = _inv(xtx)
    cov = [
        [
            sum(
                bread[i][a] * meat[a][b] * bread[b][j]
                for a in range(k)
                for b in range(k)
            )
            for j in range(k)
        ]
        for i in range(k)
    ]
    adj = n / (n - k)
    se = [math.sqrt(max(cov[i][i] * adj, 0.0)) for i in range(k)]
    return {
        "beta": beta,
        "se": se,
        "t": [b / s if s else 0.0 for b, s in zip(beta, se, strict=True)],
    }


def slope_influence(x: list[float], y: list[float]) -> tuple[float, list[float]]:
    """OLS slope of y on x and each observation's influence on it:
    psi_i = (x_i - mean x) * resid_i / Sxx, so slope - true = sum(psi)."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y, strict=True)) / sxx
    a0 = my - b * mx
    return b, [
        (xi - mx) * (yi - a0 - b * xi) / sxx for xi, yi in zip(x, y, strict=True)
    ]


def nw_var(psi: list[float], lag: int) -> float:
    """Newey-West (Bartlett) variance of sum(psi) over a time-ordered series."""
    v = sum(p * p for p in psi)
    for l_ in range(1, lag + 1):
        w = 1 - l_ / (lag + 1)
        v += 2 * w * sum(psi[t] * psi[t - l_] for t in range(l_, len(psi)))
    return v * len(psi) / (len(psi) - 2)


def corr(a: list[float], b: list[float]) -> float:
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b, strict=True))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else 0.0


def spearman(a: list[float], b: list[float]) -> float:
    def rank(v: list[float]) -> list[float]:
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for pos, i in enumerate(o):
            r[i] = float(pos)
        return r

    return corr(rank(a), rank(b))


# ------------------------------------------------------------ falsifiers
# A falsifier fires only on SIGNIFICANT contrary evidence: |t| >= T_FALSIFY,
# about one-sided 0.05/7 (Bonferroni over the battery). Point-estimate
# sign rules were rejected before freezing because, on synthetic data with
# a true effect (rho 0.15), they killed the true mechanism about 67% of
# the time (docs/evidence/aree/s02_power.json, design history).
T_FALSIFY = 2.45
MIN_VARIANTS_NEGATIVE = 5  # of 6


def falsifier_verdicts(s: dict[str, float]) -> dict[str, bool]:
    """True = the falsifier FIRES (the evidence contradicts the mechanism).

    Keys of s: lag_t, placebo_t, beta_excl, variants_negative, t_pos_side,
    t_neg_side, extreme_contrast_t, equity_leg_t, bond_leg_t, gamma_t."""
    return {
        "F1_lagged_signal_predicts": abs(s["lag_t"]) >= T_FALSIFY,
        "F2_placebo_window_same_effect": s["placebo_t"] <= -T_FALSIFY,
        "F3_episode_exclusion_reverses_sign": s["beta_excl"] >= 0,
        "F4_alt_definitions_disagree": s["variants_negative"] < MIN_VARIANTS_NEGATIVE,
        "F5a_one_side_contrary": max(s["t_pos_side"], s["t_neg_side"]) >= T_FALSIFY,
        "F5b_dose_reversed": s["extreme_contrast_t"] >= T_FALSIFY,
        "F6_leg_contrary": s["equity_leg_t"] >= T_FALSIFY
        or s["bond_leg_t"] <= -T_FALSIFY,
        "F9_quarter_end_weaker": s["gamma_t"] >= T_FALSIFY,
    }
