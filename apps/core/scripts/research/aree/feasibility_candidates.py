"""Apply the feasibility screen to the current intraday candidates.

    python3 feasibility_candidates.py   # writes docs/evidence/aree/feasibility_screen.json

Every input is a DECLARED value with its source in `notes`. No outcome of
any not-yet-run test is used. Prior SEEN evidence (already consumed, not
protected) may bound `plausible_effect`, and is labelled where it does.
Units are per candidate (R per trade, or correlation rho); the screen
only compares quantities within one candidate.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import feasibility as fz

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"

CANDIDATES = [
    fz.Candidate(
        name="C3 gold failed breakout (DOC-24, 5m as implemented)",
        instrument="XAUUSD",
        intraday_executable=True,
        aurum_market=True,
        events_per_year=38.0,
        frequency_source="signals-only count (c3_funnel.json)",
        historical_years=7.0,
        cluster_m_star=1.27,
        icc=0.1,
        event_sd=1.25,
        plausible_effect=0.15,
        prior_sd=0.10,
        cost_low=0.034,
        cost_high=0.22,
        cost_status="ASSUMED",
        data_available=True,
        guard_ceiling="EXPLORATORY",
        unread_period_available=False,
        effort_days=10.0,
        value_if_fails="bounds a canonical Aurum strategy; tests the regime gate",
        notes=(
            "unit: R per trade",
            "costs from planned geometry (doc 18 sec. 3.3)",
            "ARCHIVED (doc 23): result shown for calibration only",
        ),
    ),
    fz.Candidate(
        name="C4 market intraday momentum (ES last 30 min on day return)",
        instrument="ES.F",
        intraday_executable=True,
        aurum_market=True,
        events_per_year=250.0,
        frequency_source="structural: one event per session",
        historical_years=6.6,
        cluster_m_star=1.0,
        icc=0.0,
        event_sd=1.0,
        plausible_effect=0.03,
        prior_sd=0.03,
        cost_low=0.0,
        cost_high=0.0,
        cost_status="ASSUMED",
        data_available=True,
        guard_ceiling="EXPLORATORY",
        unread_period_available=False,
        effort_days=4.0,
        value_if_fails="little: P904 A1 already answers the neighbouring form",
        notes=(
            "unit: correlation rho; costs are not expressible in rho, set to 0 so the "
            "screen judges power alone (favourable to the candidate)",
            "plausible_effect bounded by SEEN P904 A1: ES close-window slope t +0.71 "
            "on 2,545 days (rho ~ 0.014); 0.03 is a generous ceiling",
        ),
    ),
    fz.Candidate(
        name="C5 OPEN_DRIFT (US500/US100 opening direction, FTMO .cash)",
        instrument="US500.cash/US100.cash",
        intraday_executable=True,
        aurum_market=True,
        events_per_year=250.0,
        frequency_source="structural: one event per session",
        historical_years=0.0,
        cluster_m_star=1.0,
        icc=0.0,
        event_sd=1.0,
        plausible_effect=0.05,
        prior_sd=0.03,
        cost_low=0.02,
        cost_high=0.12,
        cost_status="UNKNOWN",
        data_available=True,
        guard_ceiling="EXPLORATORY",
        unread_period_available=False,
        effort_days=3.0,
        value_if_fails="terminates the only remaining drift family via P912's frozen cost gate",
        notes=(
            "unit: R per trade",
            "plausible gross ~ S01 unconditional +0.046 R (SEEN)",
            "historical_years 0: 2008-2022 SEEN and 2023-2026-09 CONSUMED; only forward",
            "cost band ASSUMED pending Decision D measurement",
        ),
    ),
    fz.Candidate(
        name="C1 FX month-end 4pm fix",
        instrument="EUR/USD",
        intraday_executable=True,
        aurum_market=True,
        events_per_year=12.0,
        frequency_source="structural: one event per month",
        historical_years=7.0,
        cluster_m_star=1.0,
        icc=0.0,
        event_sd=1.0,
        plausible_effect=0.2,
        prior_sd=0.1,
        cost_low=0.0,
        cost_high=0.0,
        cost_status="ASSUMED",
        data_available=False,
        guard_ceiling="DENIED",
        unread_period_available=False,
        effort_days=5.0,
        value_if_fails="n/a: PEI-Q1 owns this window",
        notes=("registry C10 PROTECTED; coordination-blocked",),
    ),
    fz.Candidate(
        name="Unread-period candidates (FX non-fix 2008-15; EU/JP indices pre-2016)",
        instrument="(to be listed)",
        intraday_executable=True,
        aurum_market=True,
        events_per_year=250.0,
        frequency_source="structural estimate",
        historical_years=7.0,
        cluster_m_star=1.0,
        icc=0.0,
        event_sd=1.0,
        plausible_effect=0.05,
        prior_sd=0.05,
        cost_low=0.0,
        cost_high=0.0,
        cost_status="UNKNOWN",
        data_available=False,
        guard_ceiling="CONFIRMATORY_ELIGIBLE",
        unread_period_available=True,
        effort_days=3.0,
        value_if_fails="the only route to historical discovery AND validation both unseen",
        notes=(
            "vendor intraday coverage for these periods is unverified: the unread-data "
            "audit decides data_available",
        ),
    ),
]


def main() -> None:
    out = []
    for c in CANDIDATES:
        s = fz.screen(c)
        out.append(
            {
                "candidate": dataclasses.asdict(c),
                "class": s.klass,
                "reasons": list(s.reasons),
                "numbers": s.numbers,
                "confirmation_route": s.confirmation_route,
            }
        )
        print(f"{s.klass:28s} {c.name}  {list(s.reasons)}")
    (EV / "feasibility_screen.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
