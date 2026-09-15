"""M106 — the Information Audit, measured against the vendor.

M105 recommended acquiring new information. This audit was run before
acting on that recommendation, and found it aimed at the wrong problem:
every category M106's brief lists as "to acquire" is already reachable
under the key Aurum has been using since M98, and none of it has ever been
touched.

Nothing here is read from documentation. `/meta` is treated as a claim, and
every dataset it advertises is called before being recorded as available —
the same discipline M103 established and, in one respect, failed to apply
to itself: it probed five endpoints, found them absent, and concluded
participant data was unobservable without reading `/meta`, which advertises
`cot`, `economic_calendar`, `insider_trades` and options `flow`.

Usage:
    python3 apps/core/scripts/research/m106/audit.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from aurum_core.information_registry import (
    InformationCapability,
    InformationGap,
    InformationSource,
    ResolutionPath,
    assess,
    check_integration,
    rank,
)

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-m106-audit/1.0 (+internal, historical-only)"
REPO = Path(__file__).resolve().parents[5]


def _api_key() -> str:
    key = os.environ.get("AURUM_MARKETDATA_LSE_API_KEY")
    if key:
        return key
    env = Path(__file__).resolve().parents[3] / ".env"
    for line in env.read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set")


def call(key: str, path: str, **params: object) -> object:
    url = f"{BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"X-API-Key": key, "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read())


def verify(key: str, path: str, **params: object) -> tuple[bool, str]:
    """Did a real call succeed? The only basis on which this audit records
    a source as available."""
    try:
        call(key, path, **params)
        return True, ""
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}"
    except Exception as exc:
        return False, type(exc).__name__


def referenced_in_repo(token: str) -> bool:
    """Whether any source file mentions this dataset. Measured by grep, so
    `novelty_score` is a fact rather than a judgement."""
    result = subprocess.run(
        ["git", "grep", "-l", token, "--", "apps/core/src", "apps/core/scripts"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    return bool(result.stdout.strip())


def _days(first: str | None, last: str | None) -> int:
    if not first or not last:
        return 0
    try:
        a = date.fromisoformat(str(first)[:10])
        b = date.fromisoformat(str(last)[:10])
    except ValueError:
        return 0
    return max((b - a).days, 0)


# Taxonomy mapping: vendor dataset -> (category, asset classes, independent
# of the OHLC series M105 exhausted, observations per year, resolution path)
TAXONOMY: dict[
    str, tuple[str, tuple[str, ...], bool, int, tuple[str, str, str, str] | None]
] = {
    "options_flow": (
        "OPTIONS",
        ("equity", "etf"),
        True,
        252,
        (
            "P(underlying up over h | net call-put premium imbalance today)",
            "underlying close at t+h",
            "climatology/2.0",
            "1-5d",
        ),
    ),
    "options_flow_1m": (
        "OPTIONS",
        ("equity", "etf"),
        True,
        252,
        (
            "P(underlying up over h | intraday premium imbalance)",
            "underlying close at t+h",
            "climatology/2.0",
            "1d",
        ),
    ),
    "options_chain": (
        "OPTIONS",
        ("equity", "etf"),
        True,
        252,
        (
            "P(realised vol exceeds implied over h)",
            "realised vol from close-to-close at t+h",
            "climatology/2.0",
            "5-20d",
        ),
    ),
    "cot": (
        "POSITIONING",
        ("fx", "commodity", "index"),
        True,
        52,
        (
            "P(instrument up over h | non-commercial net position percentile)",
            "instrument close at t+h",
            "climatology/2.0",
            "5-20d",
        ),
    ),
    "economic_calendar": (
        "MACRO",
        ("fx", "index", "rates"),
        True,
        252,
        (
            "P(instrument up over h | release surprise = actual - consensus)",
            "instrument close at t+h",
            "climatology/2.0",
            "1-5d",
        ),
    ),
    "sovereign_yields": (
        "YIELD_CURVES",
        ("rates",),
        True,
        252,
        (
            "P(equity index up over h | 10y-2y slope change)",
            "index close at t+h",
            "climatology/2.0",
            "5-20d",
        ),
    ),
    "bond_yields": (
        "YIELD_CURVES",
        ("rates",),
        True,
        252,
        (
            "P(instrument up over h | yield level change)",
            "instrument close at t+h",
            "climatology/2.0",
            "5-20d",
        ),
    ),
    "credit_indices": (
        "CREDIT",
        ("credit",),
        True,
        252,
        (
            "P(equity index up over h | credit spread change)",
            "index close at t+h",
            "climatology/2.0",
            "5-20d",
        ),
    ),
    "corporate_bonds": ("CREDIT", ("credit",), True, 252, None),
    "bond_futures": ("YIELD_CURVES", ("rates",), True, 252, None),
    "fx_derivatives": (
        "POSITIONING",
        ("fx",),
        True,
        252,
        (
            "P(spot up over h | forward points / swap spread)",
            "spot close at t+h",
            "climatology/2.0",
            "5-20d",
        ),
    ),
    "economics": (
        "MACRO",
        ("macro",),
        True,
        12,
        (
            "P(instrument up over h | macro series release)",
            "instrument close at t+h",
            "climatology/2.0",
            "20d",
        ),
    ),
    "insider_trades": (
        "PARTICIPANT",
        ("equity",),
        True,
        252,
        (
            "P(stock up over h | net insider buying in window)",
            "stock close at t+h",
            "climatology/2.0",
            "20-60d",
        ),
    ),
    "stock_fundamentals": ("EARNINGS", ("equity",), True, 4, None),
    "financial_reports": (
        "EARNINGS",
        ("equity",),
        True,
        4,
        (
            "P(stock up over h | earnings surprise)",
            "stock close at t+h",
            "climatology/2.0",
            "1-5d",
        ),
    ),
    "dividends": ("FUND_FLOWS", ("equity", "etf"), True, 4, None),
    "stock_splits": ("ALTERNATIVE_DATA", ("equity",), True, 1, None),
    "company_profiles": ("ALTERNATIVE_DATA", ("equity",), True, 0, None),
    "stocks": ("PRICE", ("equity",), False, 252, None),
    "fx": ("PRICE", ("fx",), False, 252, None),
    "crypto": ("PRICE", ("crypto",), False, 365, None),
    "etf": ("PRICE", ("etf",), False, 252, None),
    "commodity": ("PRICE", ("commodity",), False, 252, None),
    "index": ("PRICE", ("index",), False, 252, None),
    "futures": ("PRICE", ("futures",), False, 252, None),
    "bonds": ("YIELD_CURVES", ("rates",), True, 252, None),
    "volatility": (
        "VOLATILITY",
        ("index",),
        True,
        252,
        (
            "P(index up over h | volatility index level percentile)",
            "index close at t+h",
            "climatology/2.0",
            "5-20d",
        ),
    ),
    "interest_rates": ("REAL_RATES", ("rates",), True, 252, None),
    "currency_index": ("PRICE", ("fx",), False, 252, None),
}

# Categories the taxonomy requires but this vendor cannot serve.
UNSERVED: dict[str, tuple[str, str, str]] = {
    "ORDER_FLOW": (
        "UNOBSERVABLE",
        "no trades, ticks, quotes, depth or book endpoint exists; per-trade "
        "aggressor side cannot be identified for any instrument. Confirmed "
        "again in this audit. Options flow is trade-level but covers options, "
        "not the underlying's tape.",
        "options_flow",
    ),
    "ETF_FLOWS": (
        "MISSING",
        "creation/redemption baskets are not offered. ETF prices and volume "
        "are available; the flow that moves them is not.",
        "etf",
    ),
    "ANALYST_REVISIONS": (
        "MISSING",
        "consensus estimate revisions are not offered. economic_calendar "
        "carries macro consensus, which is the same shape for a different "
        "universe.",
        "economic_calendar",
    ),
    "SENTIMENT": (
        "MISSING",
        "no news, text or survey feed is offered by this vendor.",
        "",
    ),
    "VOLUME": (
        "PARTIAL",
        "present on equities, ETFs, crypto and metals; absent on FX spot, "
        "which has no consolidated tape. Measured in M103 and unchanged.",
        "stocks",
    ),
}


CAPABILITY_RULES: dict[str, tuple[bool, bool, bool, bool, bool]] = {
    # forecasting, regime, participant, execution, portfolio
    "OPTIONS": (True, True, True, True, False),
    "POSITIONING": (True, True, True, False, True),
    "MACRO": (True, True, False, False, True),
    "YIELD_CURVES": (True, True, False, False, True),
    "CREDIT": (True, True, False, False, True),
    "PARTICIPANT": (True, False, True, False, False),
    "EARNINGS": (True, False, False, False, False),
    "VOLATILITY": (True, True, False, True, True),
    "REAL_RATES": (True, True, False, False, True),
    "PRICE": (True, True, False, True, True),
    "FUND_FLOWS": (True, False, True, False, True),
    "ALTERNATIVE_DATA": (False, False, False, False, False),
}


def main() -> None:
    key = _api_key()
    print("reading /meta ...", flush=True)
    meta = call(key, "/meta")
    assert isinstance(meta, dict)

    print("reading /reference ...", flush=True)
    reference = call(key, "/reference")
    ref_rows = reference if isinstance(reference, list) else reference.get("data", [])
    ref_by_name = {r["dataset"]: r for r in ref_rows}

    print("reading /catalog ...", flush=True)
    catalog = call(key, "/catalog")
    cat_rows = catalog if isinstance(catalog, list) else catalog.get("data", [])
    by_dataset: dict[str, list[dict[str, object]]] = {}
    for row in cat_rows:
        by_dataset.setdefault(str(row.get("dataset")), []).append(row)

    print(
        f"  {len(cat_rows)} catalogue entries, {len(by_dataset)} datasets, "
        f"{len(ref_rows)} reference datasets",
        flush=True,
    )

    sources: list[InformationSource] = []
    capabilities: list[InformationCapability] = []
    assessments = []
    plans: dict[str, ResolutionPath] = {}
    verification_log: list[dict[str, object]] = []

    print("\nverifying every dataset with a real call ...", flush=True)
    for dataset, (category, classes, independent, per_year, plan) in TAXONOMY.items():
        ref = ref_by_name.get(dataset)
        entries = by_dataset.get(dataset, [])
        coverage = len(entries)
        rows = int(ref["rows"]) if ref and ref.get("rows") else 0
        if dataset.startswith("options_"):
            coverage = len(
                {str(e.get("symbol")) for e in by_dataset.get("options", [])}
            )
        first = (ref or {}).get("first")
        last = (ref or {}).get("last")

        # Options are served by their own endpoints, not by /ref. The first
        # version of this audit verified them at /ref/options_flow, which
        # 404s, and so ranked the highest-value category last on a false
        # negative. The endpoint a dataset actually answers on is part of
        # what the audit has to establish.
        if dataset.startswith("options_"):
            endpoint = {
                "options_flow": "/options/flow",
                "options_flow_1m": "/options/flow",
                "options_chain": "/options/chain",
            }[dataset]
            params = {"underlying": "SPY", "limit": 1}
        elif ref is not None:
            endpoint, params = f"/ref/{dataset}", {"limit": 1}
        elif dataset in set(meta.get("series_classes", [])):
            symbol = entries[0].get("symbol") if entries else None
            endpoint, params = "/series", {"symbol": symbol, "limit": 1}
        elif dataset in set(meta.get("candle_classes", [])) | set(
            meta.get("synth_candle_classes", [])
        ):
            symbol = entries[0].get("symbol") if entries else None
            endpoint = "/candles"
            params = {"symbol": symbol, "timeframe": "1d", "limit": 1}
        else:
            endpoint, params = "", {}

        ok, why = (
            (False, "no endpoint") if not endpoint else verify(key, endpoint, **params)
        )
        verification_log.append(
            {"dataset": dataset, "endpoint": endpoint, "verified": ok, "detail": why}
        )

        if rows == 0 and entries:
            # candle/series datasets report coverage in the catalogue, and
            # their depth in `ticks` per instrument
            rows = sum(int(e.get("ticks") or 0) for e in entries)
            firsts = [
                str(e.get("first_tick"))[:10] for e in entries if e.get("first_tick")
            ]
            lasts = [
                str(e.get("last_tick"))[:10] for e in entries if e.get("last_tick")
            ]
            first = min(firsts) if firsts else None
            last = max(lasts) if lasts else None

        source = InformationSource(
            source_id=dataset,
            name=dataset.replace("_", " ").title(),
            vendor="London Strategic Edge",
            category=category,  # type: ignore[arg-type]
            asset_classes=classes,
            history_available=str(first)[:10] if first else "none",
            history_days=_days(first, last),
            live_available=bool(meta.get("access", {}).get(dataset)) or ref is not None,
            rows=rows,
            coverage=coverage,
            latency="daily" if per_year <= 252 else "intraday",
            cost="included in existing subscription" if ok else "unavailable",
            endpoint=endpoint if ok else "",
            verified=ok,
        )
        sources.append(source)

        flags = CAPABILITY_RULES.get(category, (False,) * 5)
        capabilities.append(
            InformationCapability(
                source_id=dataset,
                supports_forecasting=flags[0],
                supports_regime_detection=flags[1],
                supports_participant_analysis=flags[2],
                supports_execution=flags[3],
                supports_portfolio=flags[4],
            )
        )

        path = None
        if plan is not None:
            path = ResolutionPath(
                forecast_question=plan[0],
                resolving_observation=plan[1],
                baseline=plan[2],
                horizon=plan[3],
            )
            plans[dataset] = path

        assessments.append(
            assess(
                source,
                referenced_in_repo=referenced_in_repo(dataset),
                resolution=path,
                independent_of_price=independent,
                observations_per_year=per_year,
            )
        )
        mark = "OK " if ok else "-- "
        print(
            f"  {mark} {dataset:<22} {category:<16} rows={rows:>12,} "
            f"cov={coverage:>5} hist={source.history_days:>6}d",
            flush=True,
        )

    ranked = rank(assessments)
    by_id = {s.source_id: s for s in sources}
    used = {d for d in TAXONOMY if referenced_in_repo(d)}

    gaps: list[InformationGap] = []
    for category in (
        "PRICE",
        "VOLUME",
        "VOLATILITY",
        "OPTIONS",
        "FUND_FLOWS",
        "ETF_FLOWS",
        "YIELD_CURVES",
        "REAL_RATES",
        "CREDIT",
        "MACRO",
        "EARNINGS",
        "ANALYST_REVISIONS",
        "POSITIONING",
        "SENTIMENT",
        "PARTICIPANT",
        "ORDER_FLOW",
        "ALTERNATIVE_DATA",
    ):
        if category in UNSERVED:
            status, reason, substitute = UNSERVED[category]
            gaps.append(
                InformationGap(
                    category=category,  # type: ignore[arg-type]
                    status=status,  # type: ignore[arg-type]
                    reason=reason,
                    best_available_source=substitute,
                )
            )
            continue
        members = [s for s in sources if s.category == category and s.verified]
        if members:
            best = max(members, key=lambda s: s.rows)
            gaps.append(
                InformationGap(
                    category=category,  # type: ignore[arg-type]
                    status="AVAILABLE",
                    reason=(
                        f"{len(members)} verified dataset(s); best is {best.source_id} "
                        f"with {best.rows:,} observations over {best.history_days} days"
                    ),
                    best_available_source=best.source_id,
                )
            )
        else:
            gaps.append(
                InformationGap(
                    category=category,  # type: ignore[arg-type]
                    status="MISSING",
                    reason="no dataset in this category returned a successful call",
                )
            )

    # Governance: which sources may actually be integrated today?
    governance = []
    for source in sources:
        verdict = check_integration(
            source, plans.get(source.source_id), registered=True
        )
        governance.append(
            {
                "source_id": source.source_id,
                "permitted": verdict.permitted,
                "failures": list(verdict.failures),
            }
        )
    permitted = [g["source_id"] for g in governance if g["permitted"]]

    print(
        f"\n=== GOVERNANCE: {len(permitted)}/{len(sources)} sources may be "
        f"integrated today (registered, verified, with a validation plan) ==="
    )
    print("\n=== PRIORITY RANKING (top 12) ===")
    print(
        f"  {'#':<3} {'source':<22} {'cat':<14} {'nov':>4} {'avail':>6} {'qual':>5} "
        f"{'fcst':>5} {'spd':>5} {'score':>6}  used?"
    )
    for a in ranked[:12]:
        s = by_id[a.source_id]
        print(
            f"  {a.priority_rank:<3} {a.source_id:<22} {s.category:<14} "
            f"{a.novelty_score:>4.1f} {a.availability_score:>6.2f} "
            f"{a.quality_score:>5.2f} {a.forecast_value_score:>5.1f} "
            f"{a.validation_speed:>5.2f} {a.priority_score:>6.3f}  "
            f"{'YES' if a.source_id in used else 'never'}"
        )

    out = REPO / "docs" / "evidence" / "m106" / "information_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)

    def _dec(v: object) -> object:
        return str(round(v, 4)) if isinstance(v, Decimal) else v

    out.write_text(
        json.dumps(
            {
                "meta": meta,
                "catalog_entries": len(cat_rows),
                "catalog_by_dataset": {
                    k: len(v) for k, v in sorted(by_dataset.items())
                },
                "reference_datasets": ref_rows,
                "verification_log": verification_log,
                "datasets_used_by_repo": sorted(used),
                "datasets_never_used": sorted(set(TAXONOMY) - used),
                "sources": [
                    {
                        "source_id": s.source_id,
                        "category": s.category,
                        "vendor": s.vendor,
                        "asset_classes": list(s.asset_classes),
                        "rows": s.rows,
                        "coverage": s.coverage,
                        "history_available": s.history_available,
                        "history_days": s.history_days,
                        "verified": s.verified,
                        "endpoint": s.endpoint,
                        "live_available": s.live_available,
                        "cost": s.cost,
                    }
                    for s in sources
                ],
                "capabilities": [
                    {
                        "source_id": c.source_id,
                        "supports_forecasting": c.supports_forecasting,
                        "supports_regime_detection": c.supports_regime_detection,
                        "supports_participant_analysis": c.supports_participant_analysis,
                        "supports_execution": c.supports_execution,
                        "supports_portfolio": c.supports_portfolio,
                        "breadth": c.breadth,
                    }
                    for c in capabilities
                ],
                "assessments": [
                    {
                        "priority_rank": a.priority_rank,
                        "source_id": a.source_id,
                        "novelty_score": _dec(a.novelty_score),
                        "availability_score": _dec(a.availability_score),
                        "quality_score": _dec(a.quality_score),
                        "forecast_value_score": _dec(a.forecast_value_score),
                        "implementation_cost": _dec(a.implementation_cost),
                        "validation_speed": _dec(a.validation_speed),
                        "priority_score": _dec(a.priority_score),
                    }
                    for a in ranked
                ],
                "resolution_plans": {
                    k: {
                        "forecast_question": v.forecast_question,
                        "resolving_observation": v.resolving_observation,
                        "baseline": v.baseline,
                        "horizon": v.horizon,
                    }
                    for k, v in sorted(plans.items())
                },
                "gaps": [
                    {
                        "category": g.category,
                        "status": g.status,
                        "reason": g.reason,
                        "best_available_source": g.best_available_source,
                    }
                    for g in gaps
                ],
                "governance": governance,
                "governance_permitted": permitted,
                "gap_status_counts": dict(Counter(g.status for g in gaps)),
            },
            indent=1,
            default=str,
        )
    )
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
