"""AREE cross-family historical exposure ledger (owner Decision 4).

    python3 exposure.py build    # docs/evidence/aree/exposure_ledger.json + 12-exposure-ledger.md
    python3 exposure.py verify   # every cited path exists at its pinned commit

Records which outcomes Aurum has already SEEN, per family, instrument,
resolution and period. Rule: a previously viewed outcome cannot become
fresh independent confirmation through a new strategy ID. Periods are
quoted from the cited evidence. "unknown" is written where the record
does not say. Uncommitted, lost-scratchpad work (row X00) means absence
from this ledger is NOT proof that data were unseen.
"""

from __future__ import annotations

import json
import sys

from inventory import REFS
from inventory import ROOT as _ROOT

OUT = _ROOT / "docs" / "evidence" / "aree"
E = "eager:docs/evidence/"
V = "volta:docs/evidence/"
A = "main:docs/"

ROWS: list[dict[str, object]] = [
    {
        "id": "X00",
        "family": "ALL (caveat)",
        "instruments": "any",
        "resolution": "any",
        "periods": "unknown",
        "hypotheses": "uncommitted session-scratchpad analyses (M76-M82 scripts lost; P911 tapes lost; volta raw data scratchpad-only)",
        "search": "unknown",
        "consumed": "unknown",
        "reserved": "-",
        "contamination": "Cannot be ruled out for any instrument/period. Every 'unread' claim below means unread in the COMMITTED record only",
        "permitted": "treat 'unread' periods as best-available, not certified-pristine",
        "evidence": [
            E + "archive-m76-m82/README.md",
            E + "p911/01-data-capability-audit.md",
        ],
    },
    {
        "id": "X01",
        "family": "OHLC state features, Trend Pullback (EDC-01/02, M76-M83, M92)",
        "instruments": "XAU/USD; EUR/USD, NAS100 (M83)",
        "resolution": "5m",
        "periods": "2021-01-01 .. 2024-07-01 in-sample; EDC holdout 2024-07+ declared unread by EDC-01",
        "hypotheses": "10 features x horizons; ~1,020 conditional cells; Trend Pullback R-01 + H-M76-1..7",
        "search": "~1,020 cells (EDC-02) + 130/160 trades",
        "consumed": "none formally unlocked",
        "reserved": "EDC holdout 2024-07+ (XAU 5m)",
        "contamination": "EDC's 2024-07+ XAU holdout was later read at 5m/1m by the ORB family (X06), so it is no longer clean for any XAU intraday family",
        "permitted": "discovery only for XAU 2021-2024",
        "evidence": [
            E + "archive-m76-m82/baseline_expectancy_report.md",
            E + "m83/final-classification.md",
        ],
    },
    {
        "id": "X02",
        "family": "Participant / volume / execution state (M86-M91)",
        "instruments": "XAU/USD, NAS100, EUR/USD",
        "resolution": "5m; ticks/quotes",
        "periods": "2021-2024 (M86 volume); XAU quotes 2026-04-27 .. 2026-07-17 (M90/M91); EUR/USD, NAS100 2026 live window (M91)",
        "hypotheses": "V-1..V-3 volume; R-1/R-2 transitions; H5 cross-instrument execution state",
        "search": "pre-registered few",
        "consumed": "-",
        "reserved": "-",
        "contamination": "M90 measured XAU spreads (a cost input, not an outcome)",
        "permitted": "spread distributions usable as cost inputs",
        "evidence": [
            E + "m86/README.md",
            E + "m90/README.md",
            E + "phase2/01-disproven-and-unexplored.md",
        ],
    },
    {
        "id": "X03",
        "family": "Daily census and TSMOM (M104, M105, P500, P600)",
        "instruments": "XAU/USD, XAG/USD, EUR/USD, GBP/USD, USD/JPY, AUD/USD, SPY, QQQ, TLT, HYG, GLD, BTC, ETH",
        "resolution": "DAILY only",
        "periods": "full vendor history (70/30 split)",
        "hypotheses": "31 signals x 5 horizons; TSMOM",
        "search": "145 cells + TSMOM blocks",
        "consumed": "the last 30% test split (per instrument)",
        "reserved": "-",
        "contamination": "Daily returns seen. Intraday paths not seen. A daily outcome partly embeds any intraday trade's P&L, so this is weak contamination for intraday families",
        "permitted": "intraday research may use these instruments; daily-horizon confirmation is not fresh",
        "evidence": [E + "m105/00-edge-census.md", E + "p500/00-edge-or-die.md"],
    },
    {
        "id": "X04",
        "family": "Information diffusion / persistence (M107-M109)",
        "instruments": "XAU/USD, EUR/USD and others around US macro releases",
        "resolution": "intraday",
        "periods": "about 2024-2025 cells (e.g. XAU 2024-10, 2025-03); macro data 2015+",
        "hypotheses": "release-time diffusion and persistence",
        "search": "many cells; 0 INFORMATIVE (M107)",
        "consumed": "-",
        "reserved": "-",
        "contamination": "08:30 ET release windows on XAU/EUR seen for 2024-2025",
        "permitted": "discovery only for release windows 2024-2025",
        "evidence": [
            E + "m107/00-information-intelligence-engine.md",
            E + "m109/00-information-persistence.md",
        ],
    },
    {
        "id": "X05",
        "family": "OPEN_DRIFT (P808; P911/P912 H1; AREE S01)",
        "instruments": "QQQ (P808); US500, US100, GER40 CFD (P911); SPY, QQQ (S01)",
        "resolution": "5m (P808); 1m",
        "periods": "QQQ 2008-2026; CFD 2015-2026; SPY/QQQ 2008-2022",
        "hypotheses": "opening-direction drift; 31 conditional cells (S01); 9-cell grids",
        "search": "P911 27 grid cells; S01 31 cells",
        "consumed": "P911 holdout 2023-01-01 .. 2026-09-30 (holdout_lock.json) for US index intraday",
        "reserved": "SPY/QQQ 2005-2007 (owner; ADR-0016); forward >= 2026-10-01",
        "contamination": "Its direction signal equals the ORB signal (X06), so every X06 instrument and period is partly exposed for this family",
        "permitted": "forward data; the reserve only by owner unlock",
        "evidence": [
            E + "p808/00-path-persistence.md",
            E + "p911/03-preregistration.md",
            "main:docs/evidence/aree/05-pilot-s01-results.md",
        ],
    },
    {
        "id": "X06",
        "family": "Opening-range breakout and its state / selection / action / survival / x-market studies (P802-P834)",
        "instruments": "15 US ETFs; 28-52 instruments incl. XAU/USD, GC.F, XAG, SI.F, FX majors and crosses, ES.F, NQ.F, US500/NAS100/US30/US2000/DE30/UK100/JP225 CFDs, energies, grains",
        "resolution": "5m; 1m (2019+); 1s lab (6 instruments)",
        "periods": "ETFs 2008-2026; panel 2016-01 .. 2026-09; 1s lab 2025-09 .. 2026-09",
        "hypotheses": "ORB rule plus thousands of variants: state filters, exclusions, exits, actions, 317 x-market features",
        "search": "P818 9,450 cells; P828 1,936 rules; P834 236 cells; P827 317 features",
        "consumed": "P812 holdout 2022-2026 (ETF ORB); P822/P826 'double holdouts' (instrument x period); P834 grid read every period",
        "reserved": "none remaining",
        "contamination": "All-day intraday outcomes after the 09:30 ET anchor seen for every listed instrument 2016-2026, including XAU/USD and GC.F (P834 reports a XAU cell, t 2.69)",
        "permitted": "discovery only for any intraday family on these instruments 2016-2026",
        "evidence": [
            E + "p818/00-mechanism.md",
            E + "p834/00-orb-localisation.md",
            E + "p826/00-localisation.md",
            E + "p827/00-information.md",
        ],
    },
    {
        "id": "X07",
        "family": "Forced flows (P903/P904): LETF close window, gamma, vol-control, month-end liquidity, OPEX, CTA, balanced-fund rebalancing",
        "instruments": "ES, NQ, SPY, QQQ, IWM, DIA, US500/NAS100 CFD, GC, SI, GLD, TLT",
        "resolution": "1s/1m (close windows); daily",
        "periods": "2008-2026 (futures 2016+); registered discovery / validation / holdout",
        "hypotheses": "7 mechanisms, 48 registered cells, 1,000 null permutations, 200 pipeline placebos",
        "search": "48 cells",
        "consumed": "P904's registered holdout was read (all splits, 2008-2026)",
        "reserved": "-",
        "contamination": "Unconditional 15:30-16:00 index windows on all days, including month-ends, seen 2008-2026. Month-end 5-session SPY-TLT seen (raw prices, RE-17)",
        "permitted": "discovery only for close-window and month-end families on US indices and ETFs",
        "evidence": [
            E + "p904/00-forced-flow-validation.md",
            E + "p904/stage3_h1.json",
        ],
    },
    {
        "id": "X08",
        "family": "Intraday reversion / prior-extreme rejection (P911 H2, H3)",
        "instruments": "US500, US100, GER40 CFD",
        "resolution": "1m",
        "periods": "2015-2026 (holdout consumed)",
        "hypotheses": "H2 extreme reversion; H3 prior-day-extreme rejection",
        "search": "9-cell grids each",
        "consumed": "2023-01 .. 2026-09 (P911 lock)",
        "reserved": "-",
        "contamination": "H3 is the nearest relative of DOC-24 failed breakout, on indices, not gold",
        "permitted": "none for these rules; informs the C3 prior only",
        "evidence": [E + "p911/04-experiment-results.md"],
    },
    {
        "id": "X09",
        "family": "Session fair-price reversion (volta E-LSE-1/1b/2)",
        "instruments": "NQ.F continuous; NAS100/USD ticks",
        "resolution": "1m; ticks",
        "periods": "NQ.F 2016-05-31 .. 2026-09-30; NAS100 ticks 2025-12 .. 2026-09",
        "hypotheses": "P0-P5 configurations x 5 cost levels",
        "search": "6 configurations",
        "consumed": "its holdout 2024 .. 2026-09 read",
        "reserved": "-",
        "contamination": "NQ.F intraday paths 2016-2026 seen",
        "permitted": "discovery only",
        "evidence": [V + "us100-lse-proxy-screen/BACKTEST_RESULTS.md"],
    },
    {
        "id": "X10",
        "family": "AREE S02 MONTH_END_REBAL (provenance only)",
        "instruments": "SPY, TLT, GLD, QQQ",
        "resolution": "daily",
        "periods": "2008-2022",
        "hypotheses": "none tested; signals computed in the causality audit, values not inspected",
        "search": "0",
        "consumed": "-",
        "reserved": "-",
        "contamination": "ex-date overnight gaps read (adjustment test); GLD and TLT 1m RTH bars for June 2008, 2015, 2022 read as a daily-open convention check (RE-33; June 2015 is inside the R02 period); cached GLD/QQQ daily reloaded, unused, during the S03 v1.1 loader check (RE-34)",
        "permitted": "unchanged",
        "evidence": ["main:docs/evidence/aree/09-s02-data-provenance.md"],
    },
    {
        "id": "X11",
        "family": "PEI-Q1 (4pm London FX fix, incl. EURUSD reversal)",
        "instruments": "FX (EURUSD and others: unknown)",
        "resolution": "unknown",
        "periods": "UNKNOWN (unpublished workspace, not accessed)",
        "hypotheses": "owned by PEI-Q1",
        "search": "unknown",
        "consumed": "unknown",
        "reserved": "unknown",
        "contamination": "PROTECTED: the FX-fix research window (AREE convention 15:30-16:30 London, every day) is treated as exposed and protected for ALL FX and FX-correlated (gold) work",
        "permitted": "none until PEI-Q1 publishes its exposure; C1 coordination-blocked",
        "evidence": ["main:docs/evidence/aree/00-environment-and-isolation-audit.md"],
    },
    {
        "id": "X12",
        "family": "AREE C3 gold failed breakout (signals-only audit)",
        "instruments": "XAU/USD",
        "resolution": "5m (signals), 1h (EMA)",
        "periods": "2016-2022 (DISCOVERY 2016-2019, VALIDATION 2020-2022)",
        "hypotheses": "none tested: candidate counts, regimes (5m and 15m), counterfactual regime-open structure, level kinds, planned geometry and pre-entry status only; no fill, return or R computed",
        "search": "0",
        "consumed": "-",
        "reserved": "-",
        "contamination": "setup timestamps and directions known (c3_signals.json); outcomes not seen",
        "permitted": "unchanged (gold 2016-2022 already SEEN, X06)",
        "evidence": ["main:docs/evidence/aree/15-c3-preregistration.md"],
    },
    {
        "id": "X13",
        "family": "AREE S03 final audit (data properties only)",
        "instruments": "ES.F, NQ.F, SPY, QQQ",
        "resolution": "1m",
        "periods": "ES/NQ 2016-2022; SPY/QQQ 2008-2022",
        "hypotheses": "none: window bar presence and volume, 12:00 ET basis levels (rolls), timestamps",
        "search": "0",
        "consumed": "-",
        "reserved": "-",
        "contamination": "noon futures-ETF basis read; no price inside 15:00-15:59 ET read",
        "permitted": "unchanged",
        "evidence": ["main:docs/evidence/aree/14-s03-preregistration.md"],
    },
    {
        "id": "X14",
        "family": "AREE S03 v1.1 month-end last-hour pressure (ONE exploratory run, 2026-10-23)",
        "instruments": "ES.F, NQ.F (outcomes); SPY, QQQ 1m (supporting outcomes); SPY, TLT daily (signal)",
        "resolution": "1m (15:00-15:59 ET windows and six preregistered variants); daily",
        "periods": "ES/NQ 2016-06 .. 2022; SPY/QQQ 2008-2022",
        "hypotheses": "A1 month-end slope, B1 month-end minus control, 6 variants, falsifiers F1-F9",
        "search": "4 analyses x (2 primary + 6 variants)",
        "consumed": "the month-end and control-day conditional last-hour outcomes for these instruments and years",
        "reserved": "-",
        "contamination": "month-end and ordinary-day stock-bond-conditioned last-hour returns seen; any later month-end or close-window family on US indices 2008-2022 is EXPLORATORY",
        "permitted": "forward only",
        "evidence": ["main:docs/evidence/aree/21-s03-v1-1-amendment.md"],
    },
    {
        "id": "X15",
        "family": "AREE coverage-only probe (2026-10-23)",
        "instruments": "EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CHF, USD/CAD, NZD/USD, EUR/GBP, EUR/JPY, GBP/JPY; FDAX.F",
        "resolution": "1m bar presence only",
        "periods": "first bar >= 2008-01-01; first full June week 2008-2015, 00:00-14:00 UTC",
        "hypotheses": "none: timestamps and counts; prices received from the API and discarded in code, never stored",
        "search": "0",
        "consumed": "-",
        "reserved": "-",
        "contamination": "bar counts and first timestamps known; no price, return or statistic computed; fix window never requested",
        "permitted": "unchanged",
        "evidence": ["main:docs/evidence/aree/26-s03-numerical-audit-and-erratum.md"],
    },
    {
        "id": "R01",
        "family": "RESERVED: open-drift pre-sample",
        "instruments": "SPY, QQQ",
        "resolution": "1m",
        "periods": "2005-01-01 .. 2007-12-31",
        "hypotheses": "-",
        "search": "-",
        "consumed": "no",
        "reserved": "yes (owner unlock, ADR-0016)",
        "contamination": "none in the committed record",
        "permitted": "single confirmatory read per family after owner unlock",
        "evidence": ["main:docs/evidence/aree/04-pilot-s01-preregistration.md"],
    },
    {
        "id": "R02",
        "family": "PROPOSED RESERVE: C3 gold confirmation set",
        "instruments": "XAU/USD",
        "resolution": "intraday (5m)",
        "periods": "2009-01-01 .. 2015-12-31",
        "hypotheses": "-",
        "search": "-",
        "consumed": "no",
        "reserved": "PROPOSED (needs owner approval)",
        "contamination": "No committed study read XAU/USD intraday before 2016, BUT the gold CLASS was seen: GLD intraday ORB 2008-2026 (P804/P810, 4,490 trades, US hours; RE-21). Daily XAU was read (X03, weak). Caveat X00",
        "permitted": "refused by c3_guard and guard2 (C06); no unlock exists. Even if unlocked, US-hours exposure via GLD caps it at EXPLORATORY",
        "evidence": [
            E + "m105/00-edge-census.md",
            E + "p834/00-orb-localisation.md",
            E + "p810/00-durability.md",
        ],
    },
    {
        "id": "R03",
        "family": "FORWARD",
        "instruments": "all",
        "resolution": "all",
        "periods": ">= 2026-10-01",
        "hypotheses": "-",
        "search": "-",
        "consumed": "no",
        "reserved": "yes (lse.guard)",
        "contamination": "none",
        "permitted": "preregistered forward confirmation or monitoring",
        "evidence": ["main:docs/evidence/aree/00-environment-and-isolation-audit.md"],
    },
]


def missing() -> list[str]:
    import subprocess

    bad = []
    for r in ROWS:
        for ev in r["evidence"]:  # type: ignore[attr-defined]
            ref, path = str(ev).split(":", 1)
            sha = (
                REFS[ref]
                if ref != "main" or not path.startswith("docs/evidence/aree")
                else "HEAD"
            )
            ok = (
                subprocess.run(
                    ["git", "-C", str(_ROOT), "cat-file", "-e", f"{sha}:{path}"],
                    capture_output=True,
                ).returncode
                == 0
            )
            if not ok:
                bad.append(f"{r['id']} {ev}")
    return bad


def build() -> None:
    (OUT / "exposure_ledger.json").write_text(
        json.dumps({"refs": REFS, "rows": ROWS}, indent=1)
    )
    head = (
        "# AREE Cross-Family Historical Exposure Ledger\n\n"
        "Generated by `apps/core/scripts/research/aree/exposure.py build`; data in "
        "`exposure_ledger.json`; `exposure.py verify` checks every evidence path.\n\n"
        "**Rule:** a previously viewed outcome cannot become fresh independent confirmation "
        "through a new strategy ID. **Caveat (X00):** this ledger covers the committed record "
        "only. Lost-scratchpad work cannot be ruled out, so 'unread' means 'unread in the "
        "committed record'.\n\n"
        "| id | family | instruments | resolution | periods examined | search size | "
        "consumed | reserved | cross-family contamination | permitted future use |\n"
        "|---|---|---|---|---|---|---|---|---|---|\n"
    )
    lines = [head]
    for r in ROWS:
        cells = [
            r[k]
            for k in (
                "id",
                "family",
                "instruments",
                "resolution",
                "periods",
                "search",
                "consumed",
                "reserved",
                "contamination",
                "permitted",
            )
        ]
        lines.append(
            "| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |\n"
        )
    (OUT / "12-exposure-ledger.md").write_text("".join(lines))
    print(f"{len(ROWS)} rows")


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    elif sys.argv[1:] == ["verify"]:
        m = missing()
        print("\n".join(m) or "all evidence paths exist")
        sys.exit(1 if m else 0)
    else:
        sys.exit(__doc__)
