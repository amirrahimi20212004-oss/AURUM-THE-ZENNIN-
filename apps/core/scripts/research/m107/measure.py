"""M107 Phase 8 — the only question this milestone asks.

    Which newly discovered information sources contain information not
    already present in price?

Not alpha. Not trades. Information.

For every L3 feature the adapters produce, two measurements against two
rotation nulls:

1. **Recoverability** — how much of the feature price already explains,
   against a null that carries the same dimensionality bias, so the
   verdict is the excess rather than the raw number.
2. **Information value** — how much the feature says about a forward
   return, against a null that preserves each series' autocorrelation.

A feature classified `SYNTHETIC` is not tested for information value. M105
spent a whole census establishing what price-derived information is worth,
and spending a test on it again would be the mistake this milestone exists
to prevent.

Every feature is registered in the Feature Registry before it is measured,
with lineage naming the source, the transform and the version — so the
answer to "which feature existed, when, and what used it" is a lookup
rather than an archaeology exercise.

Usage:
    python3 apps/core/scripts/research/m107/measure.py
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from adapters import (
    api_key,
    as_datetime,
    change,
    fetch,
    normalise_calendar,
    normalise_insider,
    normalise_options_flow,
    normalise_series,
    spread,
)

from aurum_core.causal_discovery import bonferroni_alpha
from aurum_core.feature import (
    MIN_SAMPLE,
    Feature,
    FeatureLineage,
    FeatureObservation,
    FeatureScore,
    InformationValueError,
    InMemoryFeatureRegistry,
    assess_information_value,
    assess_recoverability,
    compute_feature_id,
)

HORIZON = 5
ROTATIONS = 800
"""A rotation test's smallest expressible p is `1/(rotations+1)`. At 200 the
floor is 0.005, ABOVE the family-wide Bonferroni bar -- so no feature could
reach INFORMATIVE however strong, and every verdict would be a power ceiling
rather than a finding. M104 and M105 both ended there. 800 puts the floor at
0.00125, below the bar for a family of this size, so the gate can be passed."""
ALPHA = Decimal("0.05")
SCORER = "m107_measure"
TARGETS = ("SPY", "TLT", "EUR/USD")
START, END = "2015-01-01", "2026-09-01"


def load_closes(key: str, symbol: str) -> dict[str, Decimal]:
    rows = fetch(
        key,
        "/candles",
        symbol=symbol,
        timeframe="1d",
        start=f"{START}T00:00:00",
        end=f"{END}T00:00:00",
        order="asc",
        limit=5000,
    )
    out: dict[str, Decimal] = {}
    for r in rows:
        try:
            close = Decimal(str(r["close"]))
        except (KeyError, TypeError, ValueError):
            continue
        if close > 0:
            out[str(r["ts"])[:10]] = close
    return out


def price_predictors(
    closes: dict[str, Decimal], dates: list[str]
) -> dict[str, list[Decimal]]:
    """Everything M105 already had: trailing returns at three horizons.

    If a feature is reconstructable from these, it is information the
    census has already exhausted.
    """
    ordered = sorted(closes)
    index = {d: i for i, d in enumerate(ordered)}
    out: dict[str, list[Decimal]] = {f"ret_{k}d": [] for k in (1, 5, 20)}
    for d in dates:
        i = index[d]
        for k in (1, 5, 20):
            prior = ordered[max(i - k, 0)]
            base = closes[prior]
            out[f"ret_{k}d"].append(
                (closes[d] - base) / base if base > 0 else Decimal(0)
            )
    return out


def forward_return(
    closes: dict[str, Decimal], dates: list[str], h: int
) -> list[Decimal]:
    ordered = sorted(closes)
    index = {d: i for i, d in enumerate(ordered)}
    out: list[Decimal] = []
    for d in dates:
        i = index[d]
        j = min(i + h, len(ordered) - 1)
        out.append((closes[ordered[j]] - closes[d]) / closes[d])
    return out


def build_features(key: str) -> dict[str, tuple[str, str, dict[str, Decimal]]]:
    """L3 features: `name -> (source_id, transform, {date: value})`."""
    features: dict[str, tuple[str, str, dict[str, Decimal]]] = {}

    def series(symbol: str) -> dict[str, Decimal]:
        rows = fetch(key, "/series", symbol=symbol, start=START, end=END, limit=5000)
        return {p.date: p.value for p in normalise_series(rows)}

    print("  L0/L1 sovereign_yields ...", flush=True)
    y10, y2, y3m = series("USGB10Y"), series("USGB2Y"), series("USGB3M")
    features["yield_slope_10y_2y_change"] = (
        "sovereign_yields",
        "spread_then_change",
        change(spread(y10, y2)),
    )
    features["yield_slope_10y_3m_change"] = (
        "sovereign_yields",
        "spread_then_change",
        change(spread(y10, y3m)),
    )
    features["yield_10y_change"] = ("sovereign_yields", "change", change(y10))

    print("  L0/L1 credit_indices ...", flush=True)
    hy, ig = series("USD_LIQ_HY"), series("USD_CORP")
    features["credit_hy_ig_spread_change"] = (
        "credit_indices",
        "spread_then_change",
        change(spread(hy, ig)),
    )
    features["credit_ig_change"] = ("credit_indices", "change", change(ig))

    print("  L0/L1 economic_calendar ...", flush=True)
    # The vendor caps every request at 5,000 rows. Asking for 200,000 with
    # no date range returns the most recent 5,000 of 139,826 -- which is how
    # the first run ended up with 29 effective observations. Paged by year.
    cal: list[dict[str, object]] = []
    for year in range(2015, 2027):
        cal.extend(
            fetch(
                key,
                "/ref/economic_calendar",
                start=f"{year}-01-01",
                end=f"{year}-12-31",
                limit=5000,
            )
        )
    us = normalise_calendar(cal, region="US")
    by_date: dict[str, list[Decimal]] = {}
    for p in us:
        by_date.setdefault(p.date, []).append(p.value)
    print(f"    calendar: {len(cal)} rows -> {len(us)} US surprises", flush=True)
    features["macro_surprise_us_mean"] = (
        "economic_calendar",
        "mean_standardised_surprise",
        {d: sum(v, Decimal(0)) / Decimal(len(v)) for d, v in by_date.items()},
    )

    print("  L0/L1 options_flow ...", flush=True)
    # The endpoint returns the MOST RECENT rows when given no range -- the
    # first run asked for 200,000 with no dates and got a few minutes of one
    # afternoon, which aligned to zero trading days. Windowed explicitly.
    flow_rows: list[dict[str, object]] = []
    for month in ("2026-06", "2026-07", "2026-08", "2026-09"):
        flow_rows.extend(
            fetch(
                key,
                "/options/flow",
                underlying="SPY",
                start=f"{month}-01T00:00:00",
                end=f"{month}-28T23:59:59",
                limit=100000,
            )
        )
    flow = {p.date: p.value for p in normalise_options_flow(flow_rows)}
    print(f"    options flow: {len(flow_rows)} rows -> {len(flow)} days", flush=True)
    features["options_call_put_premium_share"] = (
        "options_flow",
        "call_put_premium_share",
        flow,
    )

    print("  L0/L1 insider_trades ...", flush=True)
    ins_rows: list[dict[str, object]] = []
    for year in range(2015, 2027):
        ins_rows.extend(
            fetch(
                key,
                "/ref/insider_trades",
                start=f"{year}-01-01",
                end=f"{year}-12-31",
                limit=100000,
            )
        )
    insider = {p.date: p.value for p in normalise_insider(ins_rows)}
    print(
        f"    insider: {len(ins_rows)} rows -> {len(insider)} filing days", flush=True
    )
    features["insider_net_value_filed"] = (
        "insider_trades",
        "net_acquired_minus_disposed",
        insider,
    )

    return features


def main() -> None:
    key = api_key()
    registry = InMemoryFeatureRegistry()
    closes = {t: load_closes(key, t) for t in TARGETS}
    print(
        "targets: " + ", ".join(f"{t}={len(c)} bars" for t, c in closes.items()),
        flush=True,
    )

    features = build_features(key)
    print(f"\n{len(features)} L3 features built", flush=True)

    results: list[dict[str, object]] = []
    family: list[tuple[str, str]] = [
        (name, target) for name in features for target in TARGETS
    ]
    family_alpha = bonferroni_alpha(alpha=ALPHA, family_size=len(family))
    print(
        f"family = {len(family)} tests; Bonferroni alpha = {family_alpha:.6f}",
        flush=True,
    )

    for name, (source_id, transform, values) in sorted(features.items()):
        for target in TARGETS:
            target_closes = closes[target]
            dates = sorted(set(values) & set(target_closes))
            if len(dates) > HORIZON:
                dates = dates[:-HORIZON]
            row: dict[str, object] = {
                "feature": name,
                "source": source_id,
                "target": target,
                "n": len(dates),
            }
            if len(dates) < MIN_SAMPLE:
                row["status"] = "INSUFFICIENT"
                row["reason"] = (
                    f"{len(dates)} aligned observations, below MIN_SAMPLE={MIN_SAMPLE}"
                )
                results.append(row)
                print(
                    f"  {name:<38} {target:<8} {row['status']}: {row['reason']}",
                    flush=True,
                )
                continue

            feature_id = compute_feature_id(
                name=name,
                category=source_id,
                instrument=target,
                horizon=f"{HORIZON}d",
                version="1.0",
                baseline_id="climatology/2.0",
                source_id=source_id,
                dataset=source_id,
                transform=transform,
                transform_version="1.0",
                input_symbols=(target,),
            )
            created = as_datetime(dates[0])
            registry.register(
                Feature(
                    feature_id=feature_id,
                    name=name,
                    category=source_id,
                    instrument=target,
                    horizon=f"{HORIZON}d",
                    created_at=created,
                    lineage=FeatureLineage(
                        source_id=source_id,
                        dataset=source_id,
                        transform=transform,
                        transform_version="1.0",
                        input_symbols=(target,),
                    ),
                    version="1.0",
                    baseline_id="climatology/2.0",
                )
            )
            for d in dates:
                registry.record_observation(
                    FeatureObservation(
                        feature_id=feature_id,
                        instrument=target,
                        observed_at=as_datetime(d),
                        value=values[d],
                    )
                )
            row["feature_id"] = feature_id

            feature_values = [values[d] for d in dates]
            predictors = price_predictors(target_closes, dates)
            forward = forward_return(target_closes, dates, HORIZON)

            try:
                rec = assess_recoverability(
                    feature_values,
                    predictors,
                    feature_id=feature_id,
                    rotations=ROTATIONS,
                )
            except InformationValueError as exc:
                row["status"] = "INSUFFICIENT"
                row["reason"] = str(exc)
                results.append(row)
                continue

            row.update(
                {
                    "recoverability": rec.verdict,
                    "price_explains_feature": str(round(rec.price_explains_feature, 4)),
                    "recoverability_null_median": str(round(rec.null_median, 4)),
                    "recoverability_excess": str(round(rec.excess, 4)),
                    "recoverability_p": str(round(rec.empirical_p, 5)),
                    "joint_cells": rec.joint_cells,
                    "recoverability_reason": rec.reason,
                }
            )

            # PHASE 5: results are stored in the Feature Registry, scored by
            # this script rather than by the transform that produced the
            # feature -- the registry refuses a self-score.
            for metric, value in (
                ("recoverability_excess", rec.excess),
                ("price_explains_feature", rec.price_explains_feature),
            ):
                registry.record_score(
                    FeatureScore(
                        feature_id=feature_id,
                        metric=metric,
                        value=value,
                        scorer=SCORER,
                        scorer_version="1.0",
                        scored_at=as_datetime(dates[-1]),
                        sample_size=len(dates),
                    )
                )

            if rec.verdict == "SYNTHETIC":
                row["status"] = "DEAD"
                row["reason"] = "recoverable from price; M105 already measured that"
                results.append(row)
                print(
                    f"  {name:<38} {target:<8} SYNTHETIC "
                    f"(excess {rec.excess:+.3f}) -> not tested",
                    flush=True,
                )
                continue

            iv = assess_information_value(
                feature_values,
                forward,
                source=source_id,
                feature_id=feature_id,
                rotations=ROTATIONS,
                overlap=HORIZON,
                price_values=predictors["ret_5d"],
            )
            row.update(
                {
                    "mutual_information": str(round(iv.mutual_information, 5)),
                    "mi_null_median": str(round(iv.null_median, 5)),
                    "novelty": str(round(iv.novelty, 5)),
                    "information_p": str(round(iv.empirical_p, 5)),
                    "target_entropy": str(round(iv.target_entropy, 4)),
                    "entropy_reduction": str(
                        round(iv.conditional_entropy_reduction, 5)
                    ),
                    "redundancy": str(round(iv.redundancy, 4)),
                    "effective_sample": iv.effective_sample_size,
                    "confidence": iv.confidence,
                }
            )
            for metric, value in (
                ("mutual_information", iv.mutual_information),
                ("information_novelty", iv.novelty),
                ("information_p", iv.empirical_p),
                ("entropy_reduction", iv.conditional_entropy_reduction),
            ):
                registry.record_score(
                    FeatureScore(
                        feature_id=feature_id,
                        metric=metric,
                        value=value,
                        scorer=SCORER,
                        scorer_version="1.0",
                        scored_at=as_datetime(dates[-1]),
                        sample_size=iv.effective_sample_size,
                    )
                )

            if iv.empirical_p <= family_alpha and iv.novelty > 0:
                row["status"] = "INFORMATIVE"
            elif iv.is_informative:
                row["status"] = "CANDIDATE"
            else:
                row["status"] = "DEAD"
                row["reason"] = (
                    f"information p={iv.empirical_p:.4f} against its own null"
                )
            print(
                f"  {name:<38} {target:<8} {row['recoverability']!s:<9} "
                f"MI={iv.mutual_information:.5f} null={iv.null_median:.5f} "
                f"p={iv.empirical_p:.4f} n_eff={iv.effective_sample_size:>4} "
                f"{row['status']}",
                flush=True,
            )
            results.append(row)

    out = (
        Path(__file__).resolve().parents[5]
        / "docs"
        / "evidence"
        / "m107"
        / "information_value_result.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for r in results:
        counts[str(r.get("status"))] = counts.get(str(r.get("status")), 0) + 1
    out.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).strftime("%Y-%m-%d"),
                "horizon_days": HORIZON,
                "rotations": ROTATIONS,
                "family_size": len(family),
                "bonferroni_alpha": str(round(family_alpha, 8)),
                "targets": list(TARGETS),
                "features_registered": len(registry.all_features()),
                "scores_written": sum(
                    len(registry.scores_for(f.feature_id))
                    for f in registry.all_features()
                ),
                "unscored_features": [
                    f.feature_id for f in registry.unscored_features()
                ],
                "status_counts": counts,
                "results": results,
            },
            indent=1,
        )
    )
    print(f"\n=== {counts} ===")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
