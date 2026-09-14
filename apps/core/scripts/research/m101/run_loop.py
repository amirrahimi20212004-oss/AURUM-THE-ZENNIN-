"""M101 — the first complete learning cycle, executed end to end.

OBSERVE -> HYPOTHESIZE -> FORECAST -> DECIDE -> RESOLVE -> SCORE ->
UPDATE BELIEFS -> STORE KNOWLEDGE, walked forward over real daily history
with no manual intervention.

**Why this file is a script and not a module.** The M98 reachability audit
found 79,067 lines unreachable from any entry point that ever produced a
result. A module imported by nothing is unreachable however good it is;
an entry point that imports it makes it reachable by definition. This
script is the entry point that puts `forecast`, `probability` and `edge`
on the same call path for the first time.

**Anti-look-ahead.** At step `i` a producer sees `bars[:i+1]` and nothing
else; resolution reads `bars[i + horizon]`. The forecast is constructed,
hashed and recorded before the resolving bar is touched. This is the
M80 discipline (`label_start_offset`) applied to forecasts.

**Determinism.** No randomness anywhere. The same history replays to the
same forecast ids, the same scores and the same posteriors.

Usage:
    python3 apps/core/scripts/research/m101/run_loop.py [INSTRUMENT ...]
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

from aurum_core.edge.calibration import compute_brier_score
from aurum_core.edge.observations import EdgeObservation
from aurum_core.forecast import (
    ActionPayoffs,
    Bar,
    ConditionOutcome,
    Forecast,
    InMemoryForecastRegistry,
    Resolution,
    Score,
    build_entry,
    choose_action,
    compute_log_loss,
    forecast_climatology,
    forecast_persistence,
    forecast_random_walk,
    forecast_regime_conditional,
    rank_entries,
    resolve_direction,
)
from aurum_core.probability.bayesian import (
    PRIOR_ALPHA,
    PRIOR_BETA,
    compute_posterior_mean,
    update_posterior,
)
from aurum_core.probability.models import BetaPosterior

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-m101-loop/1.0 (+internal, historical-only)"
HORIZON_DAYS = 5
ROUND_TRIP_BPS = Decimal(10)
SCORER = "m101_loop/1.0"


def _api_key() -> str:
    key = os.environ.get("AURUM_MARKETDATA_LSE_API_KEY")
    if key:
        return key
    env = Path(__file__).resolve().parents[3] / ".env"
    for line in env.read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set")


def load_bars(key: str, symbol: str) -> list[Bar]:
    """Daily closes. `timeframe`, never `interval` — see KF-008."""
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
        f"{BASE}/candles?{params}",
        headers={"x-api-key": key, "User-Agent": UA, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=90) as response:
        rows = json.loads(response.read().decode())
    return [
        Bar(date=r["ts"][:10], close=Decimal(str(r["close"])))
        for r in rows
        if r.get("close")
    ]


def volatility_compressed(bars: list[Bar], lookback: int = 20) -> list[bool]:
    """A condition computed only from bars at or before each index.

    True when realised range over `lookback` is in the lower half of its own
    trailing distribution. Deliberately crude: this is a conditioner whose
    worth the loop measures, not a feature anyone is asking to believe.
    """
    flags = [False] * len(bars)
    ranges: list[Decimal] = []
    for i in range(len(bars)):
        if i < lookback:
            ranges.append(Decimal(0))
            continue
        window = [b.close for b in bars[i - lookback : i + 1]]
        ranges.append(max(window) - min(window))
        history = [r for r in ranges[:i] if r > 0]
        if len(history) >= 60:
            median = sorted(history)[len(history) // 2]
            flags[i] = ranges[i] < median
    return flags


def run(symbol: str, key: str) -> dict[str, object]:
    bars = load_bars(key, symbol)
    if len(bars) < 400:
        return {"instrument": symbol, "skipped": f"only {len(bars)} bars"}
    condition = volatility_compressed(bars)

    registry = InMemoryForecastRegistry()
    pending: list[tuple[Forecast, int]] = []
    outcomes: dict[str, list[ConditionOutcome]] = defaultdict(list)
    observations: dict[str, list[EdgeObservation]] = defaultdict(list)
    baseline_by_index: dict[int, Decimal] = {}
    decisions = {"long": 0, "short": 0, "flat": 0}
    unresolvable = 0
    seq = 0

    long_payoffs = ActionPayoffs(
        action="long",
        unit="bps",
        payoff_by_outcome={"up": Decimal(100), "down": Decimal(-100)},
    )
    short_payoffs = ActionPayoffs(
        action="short",
        unit="bps",
        payoff_by_outcome={"up": Decimal(-100), "down": Decimal(100)},
    )

    for i in range(200, len(bars) - HORIZON_DAYS):
        history = bars[: i + 1]
        created = datetime.fromisoformat(bars[i].date).replace(tzinfo=UTC)

        produced: list[Forecast] = [
            forecast_random_walk(
                instrument=symbol, horizon_days=HORIZON_DAYS, created_at=created
            )
        ]
        for maker in (forecast_climatology, forecast_persistence):
            f = maker(
                history,
                instrument=symbol,
                horizon_days=HORIZON_DAYS,
                created_at=created,
            )
            if f is not None:
                produced.append(f)
        conditional = forecast_regime_conditional(
            history,
            condition_name="volatility_compressed",
            condition=condition[: i + 1],
            instrument=symbol,
            horizon_days=HORIZON_DAYS,
            created_at=created,
        )
        if conditional is not None:
            produced.append(conditional)

        for f in produced:
            if f.producer.startswith("climatology"):
                baseline_by_index[i] = f.probabilities["up"]
            registry.record_forecast(f)
            pending.append((f, i))
            verdict = choose_action(
                f,
                long_payoffs=long_payoffs,
                short_payoffs=short_payoffs,
                round_trip_cost=ROUND_TRIP_BPS,
            )
            decisions[verdict.chosen] += 1

        still_pending: list[tuple[Forecast, int]] = []
        for f, idx in pending:
            exit_index = idx + HORIZON_DAYS
            if exit_index > i:
                still_pending.append((f, idx))
                continue
            observed = resolve_direction(bars[idx].close, bars[exit_index].close)
            resolved_at = datetime.fromisoformat(bars[exit_index].date).replace(
                tzinfo=UTC
            )
            if observed is None:
                unresolvable += 1
                registry.record_resolution(
                    Resolution(
                        forecast_id=f.forecast_id,
                        resolved_at=resolved_at,
                        outcome="unresolvable",
                        resolver=SCORER,
                        unresolvable_reason="exact flat close over the horizon",
                    ),
                    now=resolved_at,
                )
                continue
            registry.record_resolution(
                Resolution(
                    forecast_id=f.forecast_id,
                    resolved_at=resolved_at,
                    outcome="resolved",
                    resolver=SCORER,
                    observed_outcome=observed,
                ),
                now=resolved_at,
            )
            resolution = registry.get_resolution(f.forecast_id)
            assert resolution is not None
            registry.record_score(
                Score(
                    forecast_id=f.forecast_id,
                    metric="log_loss",
                    value=compute_log_loss(f, resolution),
                    scorer=SCORER,
                    scorer_version="1.0",
                    scored_at=resolved_at,
                )
            )

            went_up = observed == "up"
            p_up = f.probabilities["up"]
            seq += 1
            outcomes[f.producer].append(
                ConditionOutcome(
                    condition=f.producer,
                    instrument=symbol,
                    horizon=f.horizon,
                    predicted_up=p_up,
                    baseline_up=baseline_by_index.get(idx, Decimal("0.5")),
                    went_up=went_up,
                    sequence=seq,
                )
            )
            # The bridge that finally gives `expected_probability` a supplier.
            direction = "long" if p_up >= Decimal("0.5") else "short"
            won = went_up if direction == "long" else not went_up
            observations[f.producer].append(
                EdgeObservation(
                    observation_id=f.forecast_id,
                    source_reference="m101_loop",
                    recorded_at=resolved_at,
                    strategy_id=f.producer,
                    setup_type="direction",
                    direction=direction,
                    session="daily",
                    entry_time=f.created_at,
                    day_of_week=f.created_at.isoweekday(),
                    time_of_day_seconds=0,
                    outcome="win" if won else "loss",
                    expected_probability=(
                        p_up if direction == "long" else Decimal(1) - p_up
                    ),
                )
            )
        pending = still_pending

    report: dict[str, object] = {
        "instrument": symbol,
        "bars": len(bars),
        "forecasts": len(registry.all_forecasts()),
        "unresolvable": unresolvable,
        "decisions": decisions,
        "producers": [],
    }
    for producer in sorted(outcomes):
        entry = build_entry(outcomes[producer], overlap=HORIZON_DAYS)
        obs = observations[producer]
        posterior = update_posterior(
            BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA), obs
        )
        brier = compute_brier_score(obs)
        report["producers"].append(  # type: ignore[union-attr]
            {
                "producer": producer,
                "n": entry.sample_size,
                "hit_rate": str(round(entry.hit_rate, 4)),
                "baseline": str(round(entry.baseline_hit_rate, 4)),
                "lift": str(round(entry.lifetime_lift, 4)),
                "n_eff": entry.effective_sample,
                "z": str(round(entry.lift_z, 2)),
                "abstention": str(round(entry.abstention_rate, 3)),
                "recent_lift": (
                    str(round(entry.recent_lift, 4))
                    if entry.recent_lift is not None
                    else None
                ),
                "status": entry.status,
                "posterior_mean": str(round(compute_posterior_mean(posterior), 4)),
                "brier": str(round(brier, 4)) if brier is not None else None,
            }
        )
    report["ranked"] = [
        e.condition
        for e in rank_entries(  # type: ignore[index]
            [build_entry(v, overlap=HORIZON_DAYS) for v in outcomes.values()]
        )
    ]
    return report


def main() -> None:
    key = _api_key()
    symbols = sys.argv[1:] or ["EUR/USD", "GBP/USD", "USD/JPY", "BTC/USD", "ETH/USD"]
    results = []
    for symbol in symbols:
        print(f"--- {symbol} ---", flush=True)
        result = run(symbol, key)
        results.append(result)
        if "skipped" in result:
            print(f"  skipped: {result['skipped']}")
            continue
        print(
            f"  {result['forecasts']} forecasts, {result['unresolvable']} unresolvable, "
            f"decisions {result['decisions']}"
        )
        for p in result["producers"]:  # type: ignore[union-attr]
            print(
                f"  {p['producer']:<46} n={p['n']:>5} "
                f"n_eff={p['n_eff']:>4} lift={p['lift']:>9} z={p['z']:>6} "
                f"abstain={p['abstention']} brier={p['brier']} {p['status']}"
            )
    out = (
        Path(__file__).resolve().parents[5]
        / "docs"
        / "evidence"
        / "m101"
        / "loop_result.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=1))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
