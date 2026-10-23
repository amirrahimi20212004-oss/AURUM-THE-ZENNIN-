"""Screen the new intraday mechanism hypotheses (owner Decision E).
NO OUTCOME IS COMPUTED; every input is declared, labelled, and sourced.

    python3 hypotheses_screen.py   # writes docs/evidence/aree/hypotheses_screen.json

`data_available` for FX comes from `coverage_audit.json` (bar presence
only): the first 1m bar in 2008-2015, and June-week density >= 95% in
every year. Effect sizes, per-event SDs and cost bands are ASSUMPTIONS,
labelled as such, set before any outcome. They are not estimates from
Aurum data.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import feasibility as fz

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
# No primary-source Japanese holiday calendar is available (Cabinet Office CSV blocked by
# the network policy; no vetted package installed). Business-day adjustment is part of
# the N1 event definition, so N1's data are not available until this is resolved.
JP_HOLIDAY_CALENDAR_AVAILABLE = False


def fx_available(symbol: str) -> bool:
    cov = json.loads((EV / "coverage_audit.json").read_text())
    for p in cov["probes"]:
        if p["symbol"] == symbol and p.get("first_1m_bar_2008_2015"):
            dens = p["june_week_1m_bars_00_14utc_by_year (max 4200)"]
            return bool(dens) and min(dens.values()) >= 0.95 * 4200
    return False


def candidates() -> list[fz.Candidate]:
    return [
        fz.Candidate(
            name="N1 Gotobi: USD/JPY into the Tokyo 9:55 JST fix on 5/10-day settlement dates",
            instrument="USD/JPY",
            intraday_executable=True,
            aurum_market=True,
            events_per_year=77.0,
            frequency_source="structural: gotobi dates (5,10,15,20,25,30, month-end) moved to the preceding weekday; Japanese holidays not yet applied (upper bound)",
            historical_years=8.0,
            cluster_m_star=1.0,
            icc=0.0,
            event_sd=14.3,
            plausible_effect=2.0,
            prior_sd=2.0,
            cost_low=0.3,
            cost_high=1.0,
            cost_status="ASSUMED",
            data_available=fx_available("USD/JPY") and JP_HOLIDAY_CALENDAR_AVAILABLE,
            guard_ceiling="EXPLORATORY",
            unread_period_available=False,
            effort_days=6.0,
            value_if_fails="a clean null on a published, mechanism-backed fix anomaly on "
            "unread data: the programme's first independent result",
            notes=(
                "unit: bp over 00:00-00:55 UTC (09:00-09:55 JST); no DST in Japan",
                "CORRECTED 2026-10-23 (doc 29, RE-41): event_sd 14.3 = 12 bp window SD x "
                "sqrt(1 + n_g/n_ng) for the gotobi-minus-non-gotobi contrast; plausible 2 bp is "
                "the centre of a 1-3 bp range; 77 events/yr, 2008-2015",
                "plausible 3 bp and SD 10 bp are ASSUMPTIONS (published order of "
                "magnitude; to be fixed in the preregistration before any outcome)",
                "2009-10 .. 2015: registry C12 SEEN (unknown exposure, PEI-Q1 X11): exploratory; "
                "an unread route reopens only after PEI-Q1 publishes its exposure (ADR)",
                "Tokyo fix is not the London 4pm fix (C10), but coordinate first",
            ),
        ),
        fz.Candidate(
            name="N2 Gold London AM auction (10:30 London): pre-auction drift and post-auction reversal",
            instrument="XAUUSD",
            intraday_executable=True,
            aurum_market=True,
            events_per_year=250.0,
            frequency_source="structural: one auction per London day",
            historical_years=7.0,
            cluster_m_star=1.0,
            icc=0.0,
            event_sd=8.0,
            plausible_effect=1.0,
            prior_sd=0.7,
            cost_low=0.3,
            cost_high=1.5,
            cost_status="UNKNOWN",
            data_available=True,
            guard_ceiling="EXPLORATORY",
            unread_period_available=False,
            effort_days=4.0,
            value_if_fails="bounds auction pre-positioning after the 2015 LBMA auction reform",
            notes=(
                "unit: bp over 10:00-10:30 London",
                "XAU 2016-2022 SEEN (C05): exploratory only; 2009-2015 RESERVED (C06), not used",
                "the AM auction is outside the C11 fix window; the PM auction (15:00 London) "
                "is excluded as adjacent to it",
                "plausible 1 bp, SD 8 bp: ASSUMPTIONS",
            ),
        ),
        fz.Candidate(
            name="N3 FX time-of-day order-flow pattern (domestic currency weakens in its own "
            "working hours)",
            instrument="EUR/USD, GBP/USD, USD/JPY",
            intraday_executable=True,
            aurum_market=True,
            events_per_year=750.0,
            frequency_source="structural: 3 pairs x 250 days",
            historical_years=6.2,
            cluster_m_star=3.0,
            icc=0.5,
            event_sd=40.0,
            plausible_effect=1.5,
            prior_sd=1.0,
            cost_low=0.2,
            cost_high=0.8,
            cost_status="ASSUMED",
            data_available=all(
                fx_available(s) for s in ("EUR/USD", "GBP/USD", "USD/JPY")
            ),
            guard_ceiling="EXPLORATORY",
            unread_period_available=False,
            effort_days=4.0,
            value_if_fails="tests a published FX microstructure regularity on unread data",
            notes=(
                "unit: bp per pair-day over the domestic working window",
                "pairs share the USD leg: day clusters of 3, ICC 0.5 ASSUMED",
                "PEI-Q1 exposure UNKNOWN for FX 2009-2015; windows must exclude the C10 fix",
            ),
        ),
        fz.Candidate(
            name="N4 US index futures: 08:30 ET scheduled-release impact and first-hour reversal",
            instrument="ES.F, NQ.F",
            intraday_executable=True,
            aurum_market=True,
            events_per_year=60.0,
            frequency_source="structural: tier-1 US releases at 08:30 ET",
            historical_years=6.6,
            cluster_m_star=1.0,
            icc=0.0,
            event_sd=25.0,
            plausible_effect=3.0,
            prior_sd=2.0,
            cost_low=0.4,
            cost_high=1.0,
            cost_status="ASSUMED",
            data_available=False,
            guard_ceiling="EXPLORATORY",
            unread_period_available=False,
            effort_days=6.0,
            value_if_fails="release-day behaviour of the target index instruments",
            notes=(
                "blocked: no economic-calendar source (B-10); release dates would have to be "
                "reconstructed, which is not done by guess",
                "ES/NQ 2016-2022 SEEN (C04); X04 studied release windows for XAU/EUR 2024-25",
            ),
        ),
    ]


def main() -> None:
    out = []
    for c in candidates():
        s = fz.screen(c)
        perms = fz.permissions(c)
        out.append(
            {
                "candidate": dataclasses.asdict(c),
                "class": s.klass,
                "reasons": list(s.reasons),
                "numbers": s.numbers,
                "permissions": {
                    p.stage: {"granted": p.granted, "reasons": list(p.reasons)}
                    for p in perms
                },
            }
        )
        print(
            c.name[:60],
            "|",
            s.klass,
            "|",
            [(p.stage, p.granted) for p in perms],
            "| MDE {:.3g} bits/day {:.3g}".format(
                s.numbers["mde_hist"], s.numbers["bits_per_effort_day"]
            ),
        )
    (EV / "hypotheses_screen.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
