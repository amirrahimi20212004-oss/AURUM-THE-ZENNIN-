"""Early research-feasibility screen (owner Decision C). Runs BEFORE any
implementation and BEFORE any outcome test.

    screen(Candidate(...)) -> Screen(klass, reasons, numbers)

Inputs are declared quantities only: scope, structural frequency (from
signals-only counts or a stated estimate), costs with their measurement
status, data access (guard2 ceiling, unread periods), a declared prior on
the effect, and effort. There is NO outcome field: observed profitability,
even on protected data, cannot advance a candidate (test-enforced).

Classes, assigned by the first rule that fires (order is part of the spec):
  1 NOT_WORTH_FURTHER_WORK            out of Aurum's intraday scope
  2 REQUIRES_BETTER_DATA              required data unavailable or refused
  3 ECONOMICALLY_UNSUITABLE           plausible effect <= measured mid cost, or
                                      <= the LOWEST cost if costs are unmeasured
  4 REQUIRES_COST_MEASUREMENTS        costs unmeasured and the cost band is
                                      wide relative to the plausible effect
  5 REQUIRES_FORWARD_EVIDENCE /       the historical sample cannot detect the
    NOT_WORTH_FURTHER_WORK            plausible effect; forward data can within
                                      the horizon (else: not worth further work)
  6 RESEARCHABLE_NOW                  otherwise; ranked by information gain per
                                      effort day
Every result also states its confirmation route (UNREAD_PERIOD / FORWARD).

Three research permissions (owner Decision B, 2026-10-23), from the same
declared inputs (`permissions()`); each is granted or refused with reasons:
  MECHANISM      predictive relationship, gross units. Needs scope, data and
                 historical power for the plausible effect. COSTS ARE NEVER
                 CONSULTED: unmeasured costs block economic claims only.
  ECONOMIC       needs MECHANISM, MEASURED costs, VERIFIED implementation
                 fidelity, and historical power for the effect NET of the
                 measured mid cost.
  CONFIRMATION   needs MECHANISM and an independent source: an unread or
                 protected period the guard allows (CONFIRMATORY_ELIGIBLE),
                 or forward data that detects the effect within the horizon.
                 It confirms the mechanism; an economic confirmation also
                 needs ECONOMIC.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

Z = 1.959964 + 0.841621  # one-sided alpha 0.025 (Holm first step), 80% power
FORWARD_HORIZON_YEARS = 3.0
COST_BAND_FRACTION = 0.5


@dataclass(frozen=True)
class Candidate:
    name: str
    instrument: str
    intraday_executable: bool  # flat by the session end, Aurum venue exists
    aurum_market: bool  # XAUUSD, US100/US500, major FX, liquid futures/indices
    events_per_year: float  # signals-only count or stated structural estimate
    frequency_source: str  # "signals-only count" | "structural estimate"
    historical_years: float  # reachable years (guard2-allowed)
    cluster_m_star: float  # size-weighted events per cluster (1.0 = none)
    icc: float  # assumed within-cluster correlation
    event_sd: float  # declared per-event SD, in the effect unit (assumption, never observed P&L)
    plausible_effect: float  # declared prior ceiling of the true gross effect
    prior_sd: float  # declared prior SD of the true effect (information gain)
    cost_low: float  # round-trip cost, same unit as the effect
    cost_high: float
    cost_status: str  # MEASURED | ASSUMED | UNKNOWN
    data_available: bool
    guard_ceiling: str  # EXPLORATORY | CONFIRMATORY_ELIGIBLE | DENIED
    unread_period_available: bool  # an independent validation set exists
    effort_days: float
    value_if_fails: str  # what is learned even if it fails
    notes: tuple[str, ...] = field(default_factory=tuple)
    implementation_fidelity: str = "NONE"  # VERIFIED | PROVISIONAL | NONE


@dataclass(frozen=True)
class Screen:
    klass: str
    reasons: tuple[str, ...]
    numbers: dict[str, float]
    confirmation_route: str


def _se(c: Candidate, years: float) -> float:
    n = max(c.events_per_year * years, 1e-9)
    n_eff = n / (1 + (c.cluster_m_star - 1) * c.icc)
    return c.event_sd / math.sqrt(n_eff)


def screen(c: Candidate) -> Screen:
    se_hist = _se(c, c.historical_years) if c.historical_years > 0 else math.inf
    mde_hist = Z * se_hist
    cost_mid = (c.cost_low + c.cost_high) / 2
    # forward years needed for MDE <= plausible effect
    need_n = (Z * c.event_sd / c.plausible_effect) ** 2 * (
        1 + (c.cluster_m_star - 1) * c.icc
    )
    fwd_years = need_n / c.events_per_year if c.events_per_year > 0 else math.inf
    bits = (
        0.5 * math.log2(1 + c.prior_sd**2 / se_hist**2) if se_hist < math.inf else 0.0
    )
    nums = {
        "n_hist": c.events_per_year * c.historical_years,
        "mde_hist": mde_hist,
        "cost_mid": cost_mid,
        "forward_years_to_detect_plausible": fwd_years,
        "info_bits_hist": bits,
        "bits_per_effort_day": bits / c.effort_days if c.effort_days > 0 else 0.0,
    }
    route = (
        "UNREAD_PERIOD"
        if c.unread_period_available and c.guard_ceiling != "DENIED"
        else "FORWARD"
    )
    if not (c.intraday_executable and c.aurum_market):
        return Screen(
            "NOT_WORTH_FURTHER_WORK", ("outside Aurum intraday scope",), nums, route
        )
    if not c.data_available or c.guard_ceiling == "DENIED":
        return Screen(
            "REQUIRES_BETTER_DATA",
            ("required data unavailable or refused by guard2",),
            nums,
            route,
        )
    # with unmeasured costs only the CHEAPEST plausible cost may condemn a
    # candidate; otherwise the verdict would rest on an assumed number
    kill_cost = cost_mid if c.cost_status == "MEASURED" else c.cost_low
    if c.plausible_effect <= kill_cost:
        return Screen(
            "ECONOMICALLY_UNSUITABLE",
            (
                f"plausible effect {c.plausible_effect:g} <= cost {kill_cost:g} "
                f"({'mid, measured' if c.cost_status == 'MEASURED' else 'lowest plausible'})",
                f"value if it fails: {c.value_if_fails}",
            ),
            nums,
            route,
        )
    if (
        c.cost_status != "MEASURED"
        and (c.cost_high - c.cost_low) >= COST_BAND_FRACTION * c.plausible_effect
    ):
        return Screen(
            "REQUIRES_COST_MEASUREMENTS",
            (
                f"cost band {c.cost_low:g}-{c.cost_high:g} ({c.cost_status}) is wide "
                f"relative to the plausible effect {c.plausible_effect:g}",
            ),
            nums,
            route,
        )
    if mde_hist > c.plausible_effect:
        if fwd_years <= FORWARD_HORIZON_YEARS:
            return Screen(
                "REQUIRES_FORWARD_EVIDENCE",
                (
                    f"historical MDE {mde_hist:.3g} > plausible {c.plausible_effect:g}",
                    f"forward data detects it in {fwd_years:.1f} years",
                ),
                nums,
                "FORWARD",
            )
        return Screen(
            "NOT_WORTH_FURTHER_WORK",
            (
                f"historical MDE {mde_hist:.3g} > plausible {c.plausible_effect:g}",
                f"forward needs {fwd_years:.0f} years (> {FORWARD_HORIZON_YEARS:g})",
            ),
            nums,
            route,
        )
    reasons = [f"historical MDE {mde_hist:.3g} <= plausible {c.plausible_effect:g}"]
    if c.guard_ceiling == "EXPLORATORY" and not c.unread_period_available:
        reasons.append(
            "historical evidence capped at EXPLORATORY; confirmation is forward-only"
        )
    return Screen("RESEARCHABLE_NOW", tuple(reasons), nums, route)


@dataclass(frozen=True)
class Permission:
    stage: str  # MECHANISM | ECONOMIC | CONFIRMATION
    granted: bool
    reasons: tuple[str, ...]


def permissions(c: Candidate) -> tuple[Permission, Permission, Permission]:
    se = _se(c, c.historical_years) if c.historical_years > 0 else math.inf
    mde = Z * se
    cost_mid = (c.cost_low + c.cost_high) / 2
    deff = 1 + (c.cluster_m_star - 1) * c.icc
    fwd = (
        (Z * c.event_sd / c.plausible_effect) ** 2 * deff / c.events_per_year
        if c.events_per_year > 0 and c.plausible_effect > 0
        else math.inf
    )
    m_why = []
    if not (c.intraday_executable and c.aurum_market):
        m_why.append("outside Aurum intraday scope")
    if not c.data_available or c.guard_ceiling == "DENIED":
        m_why.append("data unavailable or refused by guard2")
    if mde > c.plausible_effect:
        m_why.append(
            f"historical MDE {mde:.3g} > plausible gross {c.plausible_effect:g}"
        )
    mech = Permission(
        "MECHANISM",
        not m_why,
        tuple(m_why)
        or (
            f"historical MDE {mde:.3g} <= plausible gross "
            f"{c.plausible_effect:g}; costs not consulted",
        ),
    )
    e_why = [] if mech.granted else ["mechanism permission not granted"]
    if c.cost_status != "MEASURED":
        e_why.append(f"costs {c.cost_status}: no economic claim until measured")
    if c.implementation_fidelity != "VERIFIED":
        e_why.append(f"implementation fidelity {c.implementation_fidelity}")
    net = c.plausible_effect - cost_mid
    if net <= 0 or mde > net:
        e_why.append(f"net plausible {net:.3g} not detectable (MDE {mde:.3g})")
    econ = Permission(
        "ECONOMIC", not e_why, tuple(e_why) or ("all economic conditions met",)
    )
    c_why = [] if mech.granted else ["mechanism permission not granted"]
    route = None
    if c.unread_period_available and c.guard_ceiling == "CONFIRMATORY_ELIGIBLE":
        route = "UNREAD_PERIOD"
    elif fwd <= FORWARD_HORIZON_YEARS:
        route = f"FORWARD ({fwd:.1f} years)"
    else:
        c_why.append(f"no unread period; forward needs {fwd:.0f} years")
    conf = Permission(
        "CONFIRMATION",
        not c_why and route is not None,
        tuple(c_why) or (f"route: {route}",),
    )
    return mech, econ, conf
