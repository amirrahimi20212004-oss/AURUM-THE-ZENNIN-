"""M101-M103 — the baseline battery, conditional producers, and the full
metric suite, run end to end.

Every forecast in this run is ternary (`down` / `flat` / `up`), carries an
explicit `baseline_id`, resolves against a real bar, and is scored by four
proper metrics plus calibration. A producer is credited with skill only if
it beats its declared baseline on a **paired** comparison over the same
windows **and** the margin survives an overlap-corrected significance test.

The three milestones are one pass because they are one question:

* **M101** — the six baselines are the bar. `random_walk` assumes nothing,
  `climatology` is the unconditional base rate, and the conditional
  producers each add exactly one observable.
* **M102** — the conditions are the first real producers. They are not
  models; each is `P(outcome | something observable)`, which is the only
  form of a "cause" that can be scored.
* **M103** — the conditions come from `forecast.conditions`, whose
  `UNOBSERVABLE` register refuses the ones the data cannot support. That
  register was built by querying the vendor, not by assuming.

**Anti-look-ahead.** At step `i` a producer sees `bars[:i+1]`. Precomputed
series are trimmed by the producers to what that prefix can see, so passing
a full-history series cannot leak the future — asserted by a test that
compares the hoisted path against the on-the-spot path at many steps.

Usage:
    python3 apps/core/scripts/research/m102/battery.py [INSTRUMENT ...]
"""

from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from aurum_core.edge.calibration import (
    compute_expected_calibration_error,
    compute_maximum_calibration_error,
    compute_probability_buckets,
)
from aurum_core.edge.observations import EdgeObservation
from aurum_core.forecast import (
    CLIMATOLOGY_ID,
    DOWN,
    FLAT,
    FLAT_BAND_BPS,
    MEAN_REVERSION_ID,
    MOMENTUM_ID,
    OUTCOME_ORDER,
    PERSISTENCE_ID,
    RANDOM_WALK_ID,
    UP,
    Bar,
    ConditionOutcome,
    Forecast,
    InMemoryForecastRegistry,
    LossPair,
    OhlcBar,
    Resolution,
    Score,
    activity_expansion,
    build_entry,
    compare_skill,
    compute_crps,
    compute_log_loss,
    compute_multiclass_brier,
    compute_pit,
    direction_state,
    forecast_climatology,
    forecast_mean_reversion,
    forecast_momentum,
    forecast_persistence,
    forecast_random_walk,
    forecast_regime_conditional,
    mean_reversion_stretch,
    median_side_state,
    momentum_continuation,
    pit_histogram,
    realised_outcomes,
    trailing_return_state,
    trend_exhaustion,
    trend_expansion,
    volatility_compression,
    volatility_expansion,
)
from aurum_core.probability.bayesian import (
    PRIOR_ALPHA,
    PRIOR_BETA,
    compute_posterior_mean,
    update_posterior,
)
from aurum_core.probability.models import BetaPosterior

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-m102-battery/1.0 (+internal, historical-only)"
HORIZONS = (1, 3, 5)
WARMUP = 250
SCORER = "m102_battery"
SCORER_VERSION = "1.0"
PIT_BUCKETS = 10

CONDITION_BUILDERS = {
    "volatility_expansion": volatility_expansion,
    "volatility_compression": volatility_compression,
    "trend_expansion": trend_expansion,
    "trend_exhaustion": trend_exhaustion,
    "momentum_continuation": momentum_continuation,
    "mean_reversion_stretch": mean_reversion_stretch,
}


def _api_key() -> str:
    key = os.environ.get("AURUM_MARKETDATA_LSE_API_KEY")
    if key:
        return key
    env = Path(__file__).resolve().parents[3] / ".env"
    for line in env.read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set")


def load_bars(key: str, symbol: str) -> list[OhlcBar]:
    """Daily OHLC. `timeframe`, never `interval` — see KF-008."""
    params = urllib.parse.urlencode(
        {
            "symbol": symbol,
            "timeframe": "1d",
            "start": "2015-01-01T00:00:00",
            "end": "2026-09-01T00:00:00",
            "order": "asc",
            "limit": 5000,
        }
    )
    req = urllib.request.Request(
        f"{BASE}/candles?{params}", headers={"X-API-Key": key, "User-Agent": UA}
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        rows = json.loads(resp.read())
    out: list[OhlcBar] = []
    for r in rows:
        try:
            close = Decimal(str(r["close"]))
            if close <= 0:
                continue
            vol = r.get("volume")
            out.append(
                OhlcBar(
                    date=str(r["ts"])[:10],
                    open=Decimal(str(r["open"])),
                    high=Decimal(str(r["high"])),
                    low=Decimal(str(r["low"])),
                    close=close,
                    volume=Decimal(str(vol)) if vol is not None else None,
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return out


def _as_datetime(date: str) -> datetime:
    return datetime.fromisoformat(date).replace(tzinfo=UTC)


def _build_conditions(ohlc: list[OhlcBar]) -> dict[str, tuple[bool, ...]]:
    """Every observable condition, plus volume-dependent ones only where
    the instrument actually carries volume."""
    conditions = {name: fn(ohlc) for name, fn in CONDITION_BUILDERS.items()}
    activity = activity_expansion(ohlc)
    if activity is not None:
        conditions["activity_expansion"] = activity
    return conditions


def _score_all(
    registry: InMemoryForecastRegistry, forecast: Forecast, resolution: Resolution
) -> dict[str, Decimal]:
    """Four proper metrics on one resolved forecast, each written to the
    registry as its own `Score` record."""
    scored_at = resolution.resolved_at
    values = {
        "log_loss": compute_log_loss(forecast, resolution),
        "brier": compute_multiclass_brier(forecast, resolution),
        "crps": compute_crps(forecast, resolution, outcome_order=OUTCOME_ORDER),
        "pit": compute_pit(forecast, resolution, outcome_order=OUTCOME_ORDER),
    }
    for metric, value in values.items():
        registry.record_score(
            Score(
                forecast_id=forecast.forecast_id,
                metric=metric,
                value=value,
                scorer=SCORER,
                scorer_version=SCORER_VERSION,
                scored_at=scored_at,
            )
        )
    return values


def _calibration(rows: list[tuple[Decimal, bool]], klass: str) -> dict[str, str | None]:
    """One-vs-rest calibration for one outcome class, computed by
    `edge.calibration` rather than reimplemented here."""
    if not rows:
        return {"ece": None, "mce": None}
    observations = [
        EdgeObservation(
            observation_id=f"{klass}-{i}",
            source_reference=SCORER,
            recorded_at=datetime(2026, 1, 1, tzinfo=UTC),
            strategy_id=klass,
            setup_type="direction",
            direction="long",
            session="daily",
            entry_time=datetime(2026, 1, 1, tzinfo=UTC),
            day_of_week=1,
            time_of_day_seconds=0,
            outcome="win" if hit else "loss",
            expected_probability=p,
        )
        for i, (p, hit) in enumerate(rows)
    ]
    buckets = compute_probability_buckets(observations)
    ece = compute_expected_calibration_error(buckets)
    mce = compute_maximum_calibration_error(buckets)
    return {
        "ece": str(round(ece, 4)) if ece is not None else None,
        "mce": str(round(mce, 4)) if mce is not None else None,
    }


def run_cell(symbol: str, ohlc: list[OhlcBar], horizon: int) -> list[dict[str, object]]:
    """One instrument at one horizon: emit, resolve, score, compare, learn."""
    bars = [Bar(date=b.date, close=b.close) for b in ohlc]
    realised = realised_outcomes(bars, horizon, FLAT_BAND_BPS)
    outcome_at = dict(realised)
    d_state = direction_state(bars)
    t_state = trailing_return_state(bars, horizon)
    m_state = median_side_state(bars)
    conditions = _build_conditions(ohlc)

    registry = InMemoryForecastRegistry()
    # forecast_id -> (producer, entry_index)
    provenance: dict[str, tuple[str, int]] = {}

    last = len(bars) - horizon
    for i in range(WARMUP, last):
        sub = bars[: i + 1]
        created_at = _as_datetime(bars[i].date)
        emitted: list[Forecast | None] = [
            forecast_random_walk(
                instrument=symbol, horizon_days=horizon, created_at=created_at
            ),
            forecast_climatology(
                sub,
                instrument=symbol,
                horizon_days=horizon,
                created_at=created_at,
                realised=realised,
            ),
            forecast_persistence(
                sub,
                instrument=symbol,
                horizon_days=horizon,
                created_at=created_at,
                realised=realised,
                state=d_state[: i + 1],
            ),
            forecast_momentum(
                sub,
                instrument=symbol,
                horizon_days=horizon,
                created_at=created_at,
                realised=realised,
                state=t_state[: i + 1],
            ),
            forecast_mean_reversion(
                sub,
                instrument=symbol,
                horizon_days=horizon,
                created_at=created_at,
                realised=realised,
                state=m_state[: i + 1],
            ),
        ]
        for name, series in conditions.items():
            emitted.append(
                forecast_regime_conditional(
                    sub,
                    condition_name=name,
                    condition=series[: i + 1],
                    instrument=symbol,
                    horizon_days=horizon,
                    created_at=created_at,
                    realised=realised,
                )
            )
        for forecast in emitted:
            if forecast is None:
                continue
            if forecast.forecast_id in provenance:
                continue  # identical claim already standing; re-emission is a no-op
            registry.record_forecast(forecast)
            provenance[forecast.forecast_id] = (forecast.producer, i)

    # ---- resolve and score every stored forecast -------------------------
    losses: dict[str, dict[str, tuple[Decimal, Decimal]]] = defaultdict(dict)
    pits: dict[str, list[Decimal]] = defaultdict(list)
    calib: dict[str, dict[str, list[tuple[Decimal, bool]]]] = defaultdict(
        lambda: {UP: [], FLAT: [], DOWN: []}
    )
    outcomes: dict[str, list[ConditionOutcome]] = defaultdict(list)
    observations: dict[str, list[EdgeObservation]] = defaultdict(list)
    leans: dict[str, dict[str, Decimal]] = defaultdict(dict)
    went_up: dict[str, bool] = {}
    entry_index: dict[str, int] = {}
    unresolvable = 0

    for forecast in registry.all_forecasts():
        producer, i = provenance[forecast.forecast_id]
        observed = outcome_at.get(i)
        resolved_at = _as_datetime(bars[i + horizon].date)
        if observed is None:
            registry.record_resolution(
                Resolution(
                    forecast_id=forecast.forecast_id,
                    resolved_at=resolved_at,
                    outcome="unresolvable",
                    resolver=SCORER,
                    unresolvable_reason="no resolving bar for this entry index",
                ),
                now=resolved_at,
            )
            unresolvable += 1
            continue
        resolution = Resolution(
            forecast_id=forecast.forecast_id,
            resolved_at=resolved_at,
            outcome="resolved",
            resolver=SCORER,
            observed_outcome=observed,
            observed_value=bars[i + horizon].close - bars[i].close,
        )
        registry.record_resolution(resolution, now=resolved_at)
        values = _score_all(registry, forecast, resolution)

        key = forecast.resolution_key
        losses[producer][key] = (values["log_loss"], values["brier"])
        pits[producer].append(values["pit"])
        for klass in (UP, FLAT, DOWN):
            calib[producer][klass].append(
                (forecast.probabilities[klass], observed == klass)
            )
        # Directional lean, mapped to [0, 1]. The knowledge entry is built
        # in a second pass, once climatology's own lean for the same window
        # is known -- see the note on baseline_up below.
        p_up = forecast.probabilities[UP]
        p_down = forecast.probabilities[DOWN]
        leans[producer][key] = Decimal("0.5") + (p_up - p_down) / Decimal(2)
        went_up[key] = observed == UP
        entry_index[key] = i
        won = (observed == UP and p_up > p_down) or (observed == DOWN and p_down > p_up)
        observations[producer].append(
            EdgeObservation(
                observation_id=forecast.forecast_id,
                source_reference=SCORER,
                recorded_at=resolved_at,
                strategy_id=producer,
                setup_type="direction",
                direction="long" if p_up >= p_down else "short",
                session="daily",
                entry_time=forecast.created_at,
                day_of_week=forecast.created_at.isoweekday(),
                time_of_day_seconds=0,
                outcome="win" if won else "loss",
                expected_probability=max(p_up, p_down),
            )
        )

    # ---- knowledge entries, against the baseline's own lean --------------
    # `baseline_up` must carry what climatology actually said on the same
    # window. Passing a flat 0.5 would make the baseline express no view at
    # all, `_baseline_rate` would score 0, and every producer's lift would
    # collapse to its raw hit rate -- which reads as a large positive lift
    # and marks noise ACTIVE. That is the M101 defect in a different place,
    # and it is why the lean is threaded through rather than assumed.
    climatology_lean = leans.get(CLIMATOLOGY_ID, {})
    for producer, by_key in leans.items():
        for key, lean in by_key.items():
            baseline_lean = climatology_lean.get(key)
            if baseline_lean is None:
                continue  # no baseline spoke on this window; nothing to compare
            outcomes[producer].append(
                ConditionOutcome(
                    condition=producer,
                    instrument=symbol,
                    horizon=f"{horizon}d",
                    predicted_up=lean,
                    baseline_up=baseline_lean,
                    went_up=went_up[key],
                    sequence=entry_index[key],
                )
            )

    # ---- compare every producer against its declared baseline ------------
    baseline_of = {
        CLIMATOLOGY_ID: RANDOM_WALK_ID,
        PERSISTENCE_ID: CLIMATOLOGY_ID,
        MOMENTUM_ID: CLIMATOLOGY_ID,
        MEAN_REVERSION_ID: CLIMATOLOGY_ID,
    }
    rows: list[dict[str, object]] = []
    for producer in sorted(losses):
        baseline = baseline_of.get(producer, CLIMATOLOGY_ID)
        if producer == RANDOM_WALK_ID:
            baseline = RANDOM_WALK_ID
        n = len(losses[producer])
        if not outcomes[producer]:
            continue
        comparison = None
        if producer != baseline and baseline in losses:
            shared = sorted(set(losses[producer]) & set(losses[baseline]))
            if shared:
                comparison = compare_skill(
                    [
                        LossPair(
                            resolution_key=k,
                            producer_loss=losses[producer][k][0],
                            baseline_loss=losses[baseline][k][0],
                        )
                        for k in shared
                    ],
                    producer=producer,
                    baseline_id=baseline,
                    instrument=symbol,
                    horizon=f"{horizon}d",
                    metric="log_loss",
                    overlap=horizon,
                )
        entry = build_entry(
            outcomes[producer],
            overlap=horizon,
            baseline_beaten=None if comparison is None else comparison.beats_baseline,
        )
        posterior = update_posterior(
            BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA), observations[producer]
        )
        row: dict[str, object] = {
            "instrument": symbol,
            "horizon": f"{horizon}d",
            "producer": producer,
            "baseline_id": baseline,
            "n": n,
            "n_eff": entry.effective_sample,
            "log_loss": str(
                round(
                    sum((v[0] for v in losses[producer].values()), Decimal(0))
                    / Decimal(n),
                    4,
                )
            ),
            "brier": str(
                round(
                    sum((v[1] for v in losses[producer].values()), Decimal(0))
                    / Decimal(n),
                    4,
                )
            ),
            "crps": None,
            "pit_histogram": pit_histogram(pits[producer], bucket_count=PIT_BUCKETS),
            "posterior_mean": str(round(compute_posterior_mean(posterior), 4)),
            "lift": str(round(entry.lifetime_lift, 4)),
            "lift_z": str(round(entry.lift_z, 2)),
            "status": entry.status,
        }
        for klass in (UP, FLAT, DOWN):
            row[f"calibration_{klass}"] = _calibration(calib[producer][klass], klass)

        if comparison is not None:
            row["paired_n"] = comparison.n
            row["skill_score"] = str(round(comparison.skill_score, 4))
            row["skill_z"] = str(round(comparison.skill_z, 2))
            row["beats_baseline"] = comparison.beats_baseline
            row["skill_verdict"] = comparison.verdict
        row["baseline_beaten"] = entry.baseline_beaten
        rows.append(row)

    # CRPS mean per producer, read back from the registry's own Score records
    crps_totals: dict[str, list[Decimal]] = defaultdict(list)
    for forecast in registry.all_forecasts():
        for score in registry.scores_for(forecast.forecast_id):
            if score.metric == "crps":
                crps_totals[forecast.producer].append(score.value)
    for row in rows:
        vals = crps_totals.get(str(row["producer"]), [])
        if vals:
            row["crps"] = str(round(sum(vals, Decimal(0)) / Decimal(len(vals)), 4))
        row["unresolvable"] = unresolvable
    return rows


def main() -> None:
    key = _api_key()
    symbols = sys.argv[1:] or ["EUR/USD", "GBP/USD", "BTC/USD"]
    all_rows: list[dict[str, object]] = []
    for symbol in symbols:
        ohlc = load_bars(key, symbol)
        print(f"--- {symbol}: {len(ohlc)} bars ---", flush=True)
        if len(ohlc) < WARMUP + 100:
            print("  skipped: too little history")
            continue
        for horizon in HORIZONS:
            rows = run_cell(symbol, ohlc, horizon)
            all_rows.extend(rows)
            for r in rows:
                beat = r.get("beats_baseline")
                mark = "BEATS" if beat else ("-" if beat is False else "")
                print(
                    f"  {r['horizon']:>3} {str(r['producer'])[:44]:<44} "
                    f"n={r['n']:>5} n_eff={r['n_eff']:>4} "
                    f"ll={r['log_loss']:>7} brier={r['brier']:>6} crps={r['crps']:>6} "
                    f"skill_z={r.get('skill_z','-')!s:>6} {mark:<5} {r['status']}",
                    flush=True,
                )
    out = (
        Path(__file__).resolve().parents[5]
        / "docs"
        / "evidence"
        / "m102"
        / "battery_result.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(all_rows, indent=1))
    print(f"\nwrote {out}  ({len(all_rows)} cells)")


if __name__ == "__main__":
    main()
