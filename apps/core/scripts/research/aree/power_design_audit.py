"""Estimand separation and power-design audit for N1 (gotobi) and N2 (gold AM
auction), owner RESEARCH ALLOCATION GATE items A, B and E; also screens the new
mechanisms of item F. NO PRICE IS READ. Inputs are the civil calendar and
declared assumptions only; nothing here imports a data loader.

    python3 power_design_audit.py   # writes docs/evidence/aree/power_design_audit.json

Units: basis points of the stated window return. Every sigma, effect and cost is
an ASSUMPTION fixed before any outcome (labelled in the JSON), never an estimate
from Aurum data.
"""

from __future__ import annotations

import calendar
import dataclasses
import datetime as dt
import json
import math
from pathlib import Path
from statistics import NormalDist
from typing import Any

import feasibility as fz

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
N = NormalDist()
Z_BETA = N.inv_cdf(0.80)

# Test conventions found in the record (doc 29 used 2.80; prereg doc 31 says one-sided 0.05).
CONVENTIONS = {
    "one_sided_0.05 (prereg 31)": N.inv_cdf(0.95) + Z_BETA,
    "one_sided_0.025 (doc 29, feasibility.Z)": N.inv_cdf(0.975) + Z_BETA,
    "one_sided_0.05/3 (programme Bonferroni, k=3)": N.inv_cdf(1 - 0.05 / 3) + Z_BETA,
}
# Weekday Japanese bank holidays per year (national holidays falling Mon-Fri, substitute
# holidays, 31 Dec, 2-3 Jan). DECLARED RANGE, not a calendar: no primary source was read.
JP_WEEKDAY_HOLIDAYS = {"low": 13, "central": 15, "high": 17}


# --------------------------------------------------------------------------- calendar


def _prev_weekday(d: dt.date) -> dt.date:
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def gotobi_dates(year: int, definition: str) -> set[dt.date]:
    """Gotobi dates moved to the preceding weekday (weekends only; holidays NOT applied).

    A  days divisible by five (5, 10, 15, 20, 25, 30)
    B  A plus the last calendar day of the month (prereg doc 31)
    C  5, 10, 15, 20, 25 and the last calendar day (the 30th replaced by month-end)
    """
    out: set[dt.date] = set()
    for m in range(1, 13):
        last = calendar.monthrange(year, m)[1]
        days = [5, 10, 15, 20, 25]
        if definition in ("A", "B") and last >= 30:
            days.append(30)
        if definition in ("B", "C"):
            days.append(last)
        out.update(_prev_weekday(dt.date(year, m, d)) for d in days)
    return out


def weekdays(year: int) -> list[dt.date]:
    d, out = dt.date(year, 1, 1), []
    while d.year == year:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def counts(years: range, definition: str) -> dict[str, float]:
    g = sum(len(gotobi_dates(y, definition)) for y in years)
    w = sum(len(weekdays(y)) for y in years)
    k = len(years)
    return {
        "years": k,
        "n_g": g,
        "n_c_weekend_only": w - g,
        "n_g_per_year": g / k,
        "n_c_per_year_weekend_only": (w - g) / k,
    }


def indicator_acf(years: range, definition: str, max_lag: int = 10) -> list[float]:
    """Autocorrelation of the gotobi indicator over the weekday sequence (calendar only)."""
    xs: list[float] = []
    for y in years:
        g = gotobi_dates(y, definition)
        xs.extend(1.0 if d in g else 0.0 for d in weekdays(y))
    m = sum(xs) / len(xs)
    v = sum((x - m) ** 2 for x in xs) / len(xs)
    return [
        sum((xs[i] - m) * (xs[i + k] - m) for i in range(len(xs) - k)) / (len(xs) * v)
        for k in range(1, max_lag + 1)
    ]


def vif_ar1(acf_g: list[float], rho: float) -> float:
    """Variance inflation of the OLS slope on a stationary regressor with AR(1) errors:
    1 + 2 * sum_k rho^k * acf_g(k) (first-order approximation)."""
    return 1 + 2 * sum(rho ** (k + 1) * a for k, a in enumerate(acf_g))


# ----------------------------------------------------------------------------- power


def se_contrast(
    sig_g: float,
    sig_c: float,
    n_g: float,
    n_c: float,
    vif: float = 1.0,
    tau_year: float = 0.0,
    years: float = 1.0,
) -> float:
    """SE of mean(G) - mean(C). tau_year: SD of the true contrast across years (regime
    variation); the estimand is then the across-year mean and gains 1/years, not 1/n."""
    return math.sqrt(vif * (sig_g**2 / n_g + sig_c**2 / n_c) + tau_year**2 / years)


def se_one_sample(
    sig: float, n: float, vif: float = 1.0, tau_year: float = 0.0, years: float = 1.0
) -> float:
    return math.sqrt(vif * sig**2 / n + tau_year**2 / years)


def years_to_detect(
    z: float,
    effect: float,
    per_year_var: float,
    tau_year: float = 0.0,
    inflation: float = 1.0,
) -> float:
    """Smallest T with z*sqrt(per_year_var/T + tau^2/T) <= effect, times a sequential
    sample-size inflation factor. per_year_var is the sampling variance from one year.
    """
    if effect <= 0:
        return math.inf
    return inflation * (z / effect) ** 2 * (per_year_var + tau_year**2)


def power(effect: float, se: float, z_alpha: float) -> float:
    return 1 - N.cdf(z_alpha - effect / se)


# ---------------------------------------------- group-sequential (Lan-DeMets O'Brien-Fleming)

_H = 0.02
_LO = -9.0


def _phi(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def _grid(b: float) -> tuple[list[float], list[float]]:
    """Points on [_LO, b] ending exactly at b, with trapezoid weights."""
    n = max(int((b - _LO) / _H), 2)
    h = (b - _LO) / n
    xs = [_LO + i * h for i in range(n + 1)]
    ws = [h] * (n + 1)
    ws[0] = ws[-1] = h / 2
    return xs, ws


def _step(
    grid: list[float],
    wdens: list[float],
    drift: float,
    dt_: float,
    new_grid: list[float],
) -> list[float]:
    s = math.sqrt(dt_)
    return [
        sum(
            f * _phi((y - x - drift * dt_) / s)
            for x, f in zip(grid, wdens, strict=True)
        )
        / s
        for y in new_grid
    ]


def _cross_prob(
    grid: list[float], wdens: list[float], drift: float, dt_: float, b: float
) -> float:
    s = math.sqrt(dt_)
    return sum(
        f * (1 - N.cdf((b - x - drift * dt_) / s))
        for x, f in zip(grid, wdens, strict=True)
    )


def obf_design(k_looks: int, alpha: float = 0.05) -> dict[str, Any]:
    """One-sided efficacy boundaries on the score scale S(t) = B(t) + theta*t, equally
    spaced looks t_k = k/K, Lan-DeMets O'Brien-Fleming spending
    a(t) = 2 - 2*Phi(z_{1-alpha/2}/sqrt(t)). Returns boundaries and the max-information
    inflation relative to a fixed-sample test at 80% power. Pure numerical integration.
    """
    za2 = N.inv_cdf(1 - alpha / 2)
    ts = [(i + 1) / k_looks for i in range(k_looks)]
    spend = [2 - 2 * N.cdf(za2 / math.sqrt(t)) for t in ts]
    bounds: list[float] = []
    grid: list[float] = []
    dens: list[float] = []
    prev_t, prev_a = 0.0, 0.0
    for t, a in zip(ts, spend, strict=True):
        target = a - prev_a
        dt_ = t - prev_t
        lo, hi = 0.0, 12.0
        for _ in range(40):
            mid = (lo + hi) / 2
            p = (
                (1 - N.cdf(mid / math.sqrt(dt_)))
                if not grid
                else _cross_prob(grid, dens, 0.0, dt_, mid)
            )
            lo, hi = (mid, hi) if p > target else (lo, mid)
        b = (lo + hi) / 2
        bounds.append(b)
        new_grid, ws = _grid(b)
        dens = (
            [_phi(y / math.sqrt(dt_)) / math.sqrt(dt_) for y in new_grid]
            if not grid
            else _step(grid, dens, 0.0, dt_, new_grid)
        )
        dens = [f * w for f, w in zip(dens, ws, strict=True)]
        grid, prev_t, prev_a = new_grid, t, a

    def pw(theta: float) -> float:
        g: list[float] = []
        f: list[float] = []
        tot, pt = 0.0, 0.0
        for t, b in zip(ts, bounds, strict=True):
            d = t - pt
            if not g:
                tot += 1 - N.cdf((b - theta * d) / math.sqrt(d))
            else:
                tot += _cross_prob(g, f, theta, d, b)
            ng, ws = _grid(b)
            f = (
                [_phi((y - theta * d) / math.sqrt(d)) / math.sqrt(d) for y in ng]
                if not g
                else _step(g, f, theta, d, ng)
            )
            f = [v * w for v, w in zip(f, ws, strict=True)]
            g, pt = ng, t
        return tot

    lo, hi = 0.0, 6.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pw(mid) < 0.8 else (lo, mid)
    theta_seq = (lo + hi) / 2
    theta_fix = N.inv_cdf(1 - alpha) + Z_BETA
    return {
        "looks": k_looks,
        "alpha_one_sided": alpha,
        "z_boundaries": [b / math.sqrt(t) for b, t in zip(bounds, ts, strict=True)],
        "size_check": pw(0.0),
        "inflation": (theta_seq / theta_fix) ** 2,
    }


# ------------------------------------------------------------------------------- N1


def n1_audit() -> dict[str, Any]:
    hist = range(2008, 2016)
    fwd = range(2027, 2033)
    cal = {
        d: {"2008-2015": counts(hist, d), "2027-2032": counts(fwd, d)} for d in "ABC"
    }
    b = cal["B"]["2008-2015"]
    g_y, c_y_w = b["n_g_per_year"], b["n_c_per_year_weekend_only"]
    # each weekday holiday removes about one control day: a holiday on a control date
    # removes it; a holiday on a gotobi date moves the gotobi onto a control date
    hol = {k: {"n_g": g_y, "n_c": c_y_w - h} for k, h in JP_WEEKDAY_HOLIDAYS.items()}
    acf = indicator_acf(hist, "B")
    vifs = {str(r): vif_ar1(acf, r) for r in (-0.1, 0.0, 0.1, 0.2)}
    obf = {k: obf_design(k) for k in (3, 5, 6, 8)}

    # 1. reconstruction of the 5.4-year figure (doc 29 section 4)
    z29 = CONVENTIONS["one_sided_0.025 (doc 29, feasibility.Z)"]
    recon = {
        "formula": "T = (z/beta)^2 * sigma^2 * (1/g + 1/c)",
        "inputs_doc29": {
            "z": z29,
            "sigma": 12,
            "beta": 2,
            "g_per_year": 73,
            "c_per_year": 188,
        },
        "T_doc29_inputs": (z29 / 2) ** 2 * 144 * (1 / 73 + 1 / 188),
        "T_calendar_weekend_only": (z29 / 2) ** 2 * 144 * (1 / g_y + 1 / c_y_w),
        "T_calendar_holidays_central": (z29 / 2) ** 2
        * 144
        * (1 / g_y + 1 / hol["central"]["n_c"]),
        "finding": "73/188 sums to all weekdays but does not match the calendar split "
        "(about 77/184 weekend-only); neither applied holidays; the screen's 5.2 years "
        "used 77/184. RE-42",
    }

    sigmas = (8.0, 12.0, 16.0)
    ratios = (1.0, 1.25)  # sigma_G / sigma_C: gotobi days may be more volatile (flow)
    taus = (0.0, 0.5, 1.0)  # across-year SD of the true contrast (regime dependence)
    betas = (1.0, 2.0, 3.0)

    def per_year_var(sig_c: float, r: float, h: str, vif: float = 1.0) -> float:
        n = hol[h]
        return vif * ((r * sig_c) ** 2 / n["n_g"] + sig_c**2 / n["n_c"])

    # 2. contrast (mechanism) grid: forward years to MDE <= beta
    contrast = []
    for cname, z in CONVENTIONS.items():
        for s in sigmas:
            for r in ratios:
                for tau in taus:
                    for be in betas:
                        contrast.append(
                            {
                                "convention": cname,
                                "sigma_c": s,
                                "ratio": r,
                                "tau_year": tau,
                                "beta": be,
                                "years_fixed": years_to_detect(
                                    z, be, per_year_var(s, r, "central"), tau
                                ),
                                "years_obf_6_looks": years_to_detect(
                                    z,
                                    be,
                                    per_year_var(s, r, "central"),
                                    tau,
                                    float(obf[6]["inflation"]),
                                ),
                            }
                        )
    # 3. one-factor-at-a-time sensitivity around the central case
    zc = CONVENTIONS["one_sided_0.05 (prereg 31)"]
    base = years_to_detect(zc, 2.0, per_year_var(12, 1.0, "central"))
    sens = {
        "central (one-sided 0.05, sigma 12, r 1, tau 0, holidays 15, vif 1, fixed)": base,
        "convention one-sided 0.025": years_to_detect(
            z29, 2.0, per_year_var(12, 1.0, "central")
        ),
        "convention Bonferroni k=3": years_to_detect(
            CONVENTIONS["one_sided_0.05/3 (programme Bonferroni, k=3)"],
            2.0,
            per_year_var(12, 1.0, "central"),
        ),
        "sigma 8": years_to_detect(zc, 2.0, per_year_var(8, 1.0, "central")),
        "sigma 16": years_to_detect(zc, 2.0, per_year_var(16, 1.0, "central")),
        "ratio 1.25": years_to_detect(zc, 2.0, per_year_var(12, 1.25, "central")),
        "holidays 13": years_to_detect(zc, 2.0, per_year_var(12, 1.0, "low")),
        "holidays 17": years_to_detect(zc, 2.0, per_year_var(12, 1.0, "high")),
        "no holidays (doc 29 basis)": (zc / 2) ** 2 * 144 * (1 / g_y + 1 / c_y_w),
        "AR(1) rho +0.2": years_to_detect(
            zc, 2.0, per_year_var(12, 1.0, "central", vifs["0.2"])
        ),
        "AR(1) rho -0.1": years_to_detect(
            zc, 2.0, per_year_var(12, 1.0, "central", vifs["-0.1"])
        ),
        "tau_year 0.5": years_to_detect(zc, 2.0, per_year_var(12, 1.0, "central"), 0.5),
        "tau_year 1.0": years_to_detect(zc, 2.0, per_year_var(12, 1.0, "central"), 1.0),
        "O'Brien-Fleming 6 looks": years_to_detect(
            zc, 2.0, per_year_var(12, 1.0, "central"), 0.0, float(obf[6]["inflation"])
        ),
        "beta 1": years_to_detect(zc, 1.0, per_year_var(12, 1.0, "central")),
        "beta 3": years_to_detect(zc, 3.0, per_year_var(12, 1.0, "central")),
        "definition A (no month-end)": (zc / 2) ** 2
        * 144
        * (
            1 / cal["A"]["2008-2015"]["n_g_per_year"]
            + 1
            / (
                cal["A"]["2008-2015"]["n_c_per_year_weekend_only"]
                - JP_WEEKDAY_HOLIDAYS["central"]
            )
        ),
        "definition C (30th replaced)": (zc / 2) ** 2
        * 144
        * (
            1 / cal["C"]["2008-2015"]["n_g_per_year"]
            + 1
            / (
                cal["C"]["2008-2015"]["n_c_per_year_weekend_only"]
                - JP_WEEKDAY_HOLIDAYS["central"]
            )
        ),
    }
    # the gotobi indicator is negatively autocorrelated at lags 1-2, so POSITIVE error
    # autocorrelation shrinks the slope variance (vif < 1) and negative inflates it
    worst = years_to_detect(
        CONVENTIONS["one_sided_0.05/3 (programme Bonferroni, k=3)"],
        2.0,
        per_year_var(16, 1.25, "high", vifs["-0.1"]),
        1.0,
        float(obf[6]["inflation"]),
    )
    best = years_to_detect(zc, 2.0, per_year_var(8, 1.0, "low", vifs["0.2"]))

    # historical partitions (VALIDATION 2012-2015, 4 years), central holidays
    hv = {}
    for s in sigmas:
        se = se_contrast(s, s, 4 * g_y, 4 * hol["central"]["n_c"])
        se_tau = se_contrast(s, s, 4 * g_y, 4 * hol["central"]["n_c"], 1.0, 1.0, 4)
        hv[str(s)] = {
            "se": se,
            "mde_one_sided_0.05": zc * se,
            "power_beta2": power(2.0, se, N.inv_cdf(0.95)),
            "se_tau1": se_tau,
            "power_beta2_tau1": power(2.0, se_tau, N.inv_cdf(0.95)),
        }

    # 4. the directional trade: long USD/JPY 09:00-09:55 JST on gotobi days only.
    # Its estimand is mu_G (absolute), not the contrast; net = mu_G - cost.
    trade = []
    for mu_c in (
        -1.0,
        0.0,
        1.0,
    ):  # general Tokyo-morning drift on control days: UNKNOWN
        for delta in betas:
            for cost in (0.3, 0.5, 1.0, 1.5):
                for s in sigmas:
                    net = mu_c + delta - cost
                    gross = mu_c + delta
                    trade.append(
                        {
                            "mu_c": mu_c,
                            "delta": delta,
                            "cost_round_trip": cost,
                            "sigma_g": s,
                            "gross_mu_g": gross,
                            "net": net,
                            "years_gross_gt_0": years_to_detect(zc, gross, s**2 / g_y),
                            "years_net_gt_0": years_to_detect(zc, net, s**2 / g_y),
                        }
                    )
    return {
        "calendar_counts": cal,
        "holiday_adjusted_per_year": hol,
        "indicator_acf_lag1_10": acf,
        "vif_by_ar1_rho": vifs,
        "obrien_fleming": obf,
        "reconstruction_5_4_years": recon,
        "contrast_grid": contrast,
        "sensitivity_one_factor": sens,
        "range_years_beta2": {"best": best, "worst": worst},
        "historical_validation_2012_2015": hv,
        "directional_trade_grid": trade,
    }


# ------------------------------------------------------------------------------- N2


def n2_audit() -> dict[str, object]:
    """Gold LBMA AM auction (10:30 London). Every London business day has an auction, so
    there are no comparable non-auction days (UK holidays close the market itself). The
    possible estimands are therefore within-day."""
    n_y = 252.0
    hist_years = 7.0  # 2016-2022, C05 SEEN: EXPLORATORY only; 2009-2015 C06 RESERVED
    zc = CONVENTIONS["one_sided_0.05 (prereg 31)"]
    sig = 8.0  # declared SD of a 30-minute XAU window return, bp (doc 28)
    rows: dict[str, object] = {}
    n = n_y * hist_years
    # E-a absolute pre-auction drift: no sign is fixed before entry, so the signed mean is
    # not a hypothesis; the one-sample 0.54 bp of doc 28 tests a drift whose direction is
    # undefined
    rows["E-a absolute drift 10:00-10:30, one-sample"] = {
        "se": sig / math.sqrt(n),
        "mde": zc * sig / math.sqrt(n),
        "status": "NOT AN ESTIMAND as written: no pre-entry sign",
    }
    # E-b auction-window vs same-day control window (e.g. 09:00-09:30), paired difference
    se_b = math.sqrt(2) * sig / math.sqrt(n)
    rows["E-b auction minus control window, paired"] = {"se": se_b, "mde": zc * se_b}
    # E-c post-auction reversal: slope b of post on pre (sign known at entry)
    reversal = {}
    for b_true in (0.05, 0.10, 0.15):
        se_slope = 1 / math.sqrt(n)  # sigma_post = sigma_pre
        gross = b_true * sig * math.sqrt(2 / math.pi)  # E[-sign(pre)*post] = |b| E|pre|
        reversal[str(b_true)] = {
            "slope_se": se_slope,
            "slope_mde": zc * se_slope,
            "power_hist": power(b_true, se_slope, N.inv_cdf(0.95)),
            "forward_years_slope": years_to_detect(zc, b_true, 1 / n_y),
            "gross_trade_bp": gross,
            "net_by_cost": {str(c): gross - c for c in (0.3, 0.5, 1.0, 1.5)},
            "forward_years_net_gt_0_at_cost_0.5": years_to_detect(
                zc, gross - 0.5, sig**2 / n_y
            ),
        }
    rows["E-c post-auction reversal slope"] = reversal
    # E-d reversal at the auction minus reversal at a control hour (difference of slopes)
    rows["E-d reversal difference vs control hour"] = {
        "slope_diff_se": math.sqrt(2 / n),
        "slope_diff_mde": zc * math.sqrt(2 / n),
    }
    # mechanical bias: bid/ask (or last-price) bounce between adjacent windows gives
    # cov(pre, post) = -s^2/4 for a spread s, i.e. a spurious slope -s^2/(4 sigma^2)
    rows["bounce_bias_slope"] = {
        str(s): -(s**2) / (4 * sig**2) for s in (1.0, 2.0, 3.0)
    }
    return {
        "n_per_year": n_y,
        "historical_years": hist_years,
        "sigma_declared": sig,
        "estimands": rows,
    }


# ---------------------------------------------------------------------- new mechanisms


def new_mechanisms() -> list[fz.Candidate]:
    return [
        fz.Candidate(
            name="M1 FX round-number order clustering (stop-loss cascades through, "
            "take-profit reversals at, round levels)",
            instrument="EUR/USD, USD/JPY, GBP/USD",
            intraday_executable=True,
            aurum_market=True,
            events_per_year=750.0,
            frequency_source="structural estimate: about 1 first touch of a 50-pip level "
            "per pair-day, 3 pairs (ASSUMPTION)",
            historical_years=7.0,
            cluster_m_star=2.0,
            icc=0.3,
            event_sd=5.0,
            plausible_effect=1.0,
            prior_sd=0.7,
            cost_low=0.2,
            cost_high=0.8,
            cost_status="ASSUMED",
            data_available=True,
            guard_ceiling="EXPLORATORY",
            unread_period_available=False,
            effort_days=5.0,
            value_if_fails="a bound on order-clustering effects at round levels in modern "
            "electronic FX",
            notes=(
                "unit: bp over the 15 minutes after a first touch",
                "FX 2016-2022 C08 SEEN: exploratory; forward is the only independent route",
                "high forking-path risk (level grid, touch rule, horizon): every choice must "
                "be fixed from the literature before any data",
                "literature claims (Osler 2003, 2005) NOT VERIFIED this session",
            ),
        ),
        fz.Candidate(
            name="M2 FX 17:00 New York rollover: thin-liquidity dislocation and reversal",
            instrument="EUR/USD, USD/JPY, GBP/USD",
            intraday_executable=True,
            aurum_market=True,
            events_per_year=150.0,
            frequency_source="structural estimate: 3 pairs x 250 days x about 20% of days "
            "with a dislocation beyond a fixed threshold (ASSUMPTION)",
            historical_years=7.0,
            cluster_m_star=2.0,
            icc=0.4,
            event_sd=4.0,
            plausible_effect=1.0,
            prior_sd=0.7,
            cost_low=1.0,
            cost_high=3.0,
            cost_status="ASSUMED",
            data_available=True,
            guard_ceiling="EXPLORATORY",
            unread_period_available=False,
            effort_days=4.0,
            value_if_fails="none economically: spreads are widest of the day at rollover",
            notes=("unit: bp over the 30 minutes after 17:05 ET",),
        ),
        fz.Candidate(
            name="M3 FX option-expiry pinning at the 10:00 New York cut",
            instrument="EUR/USD, USD/JPY",
            intraday_executable=True,
            aurum_market=True,
            events_per_year=500.0,
            frequency_source="structural: daily expiries x 2 pairs",
            historical_years=7.0,
            cluster_m_star=1.0,
            icc=0.0,
            event_sd=6.0,
            plausible_effect=1.0,
            prior_sd=0.7,
            cost_low=0.2,
            cost_high=0.8,
            cost_status="ASSUMED",
            data_available=False,
            guard_ceiling="EXPLORATORY",
            unread_period_available=False,
            effort_days=6.0,
            value_if_fails="-",
            notes=(
                "blocked: no option open-interest or strike data; a round-number proxy "
                "would duplicate M1",
            ),
        ),
    ]


def main() -> None:
    n1 = n1_audit()
    mech = []
    for c in new_mechanisms():
        s = fz.screen(c)
        mech.append(
            {
                "candidate": dataclasses.asdict(c),
                "class": s.klass,
                "reasons": list(s.reasons),
                "numbers": s.numbers,
                "permissions": {
                    p.stage: {"granted": p.granted, "reasons": list(p.reasons)}
                    for p in fz.permissions(c)
                },
            }
        )
    out = {
        "note": "calendar and declared assumptions only; no price read",
        "conventions_z_alpha_plus_z_beta": CONVENTIONS,
        "jp_weekday_holidays_declared": JP_WEEKDAY_HOLIDAYS,
        "n1": n1,
        "n2": n2_audit(),
        "new_mechanisms": mech,
    }
    (EV / "power_design_audit.json").write_text(json.dumps(out, indent=1, default=str))
    keys = ("reconstruction_5_4_years", "sensitivity_one_factor", "range_years_beta2")
    print(json.dumps({k: n1[k] for k in keys}, indent=1))


if __name__ == "__main__":
    main()
