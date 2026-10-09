"""M104 — the Causal Edge Discovery Engine, executed.

CAUSE -> EFFECT -> FORECAST -> RESOLUTION -> LEARNING, where "cause" means
the only thing that can be scored: a named observable condition, and the
measured change in the return distribution that follows it.

**What this engine is guarding against.** M102 found one "winner" in 84
cells where 2.1 were expected by chance. This engine tests more: 11 drivers
across instruments and horizons, plus every driver pair. A search that
large finds something by construction, so the engine's real output is not
the winners but the winners *judged against the family that produced them*
-- Bonferroni and Benjamini-Hochberg over drivers and pairs together.

**Rule 1's research objects.** Large moves are decomposed into which
drivers were present beforehand. That answers "what repeatedly happens
before big moves" descriptively; it is reported as a frequency table and
never as a cause, because presence before a move is not evidence of
anything until it is compared to presence before a non-move -- which is
precisely what the driver z-scores do.

Usage:
    python3 apps/core/scripts/research/m104/discover.py [INSTRUMENT ...]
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

from aurum_core.causal_discovery import (
    CellEvidence,
    Driver,
    Hypothesis,
    assess_drivers,
    bonferroni_alpha,
    build_pairs,
    pair_family_size,
    stouffer_z,
    top_negative,
    top_positive,
    two_sided_p,
)
from aurum_core.edge.observations import EdgeObservation
from aurum_core.forecast import (
    CLIMATOLOGY_ID,
    DOWN,
    FLAT_BAND_BPS,
    OBSERVABLE_CONDITIONS,
    OUTCOME_ORDER,
    UP,
    Bar,
    ConditionOutcome,
    InMemoryForecastRegistry,
    OhlcBar,
    Resolution,
    Score,
    activity_expansion,
    build_entry,
    compute_crps,
    compute_log_loss,
    compute_multiclass_brier,
    compute_pit,
    cross_market_confirmation,
    forecast_climatology,
    forecast_regime_conditional,
    mean_reversion_stretch,
    momentum_continuation,
    participation_collapse,
    realised_outcomes,
    regime_transition,
    require_observable,
    trend_exhaustion,
    trend_expansion,
    volatility_compression,
    volatility_expansion,
    volume_shock,
)
from aurum_core.probability.bayesian import (
    PRIOR_ALPHA,
    PRIOR_BETA,
    compute_posterior_mean,
    update_posterior,
)
from aurum_core.probability.models import BetaPosterior

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-m104-discovery/1.0 (+internal, historical-only)"
HORIZONS = (1, 3, 5)
WARMUP = 250
SCORER = "m104_discovery"
SCORER_VERSION = "1.0"
PLACEBO_SCREEN = 4
"""How many of the strongest drivers face the rotation gate. Bounded by
cost: each costs `rotations x cells` walk-forward passes."""
BIG_MOVE_BPS = Decimal(200)
"""[RESEARCH DEFAULT — UNVALIDATED] A "major move" for Rule 1's research
objects: 2% over the horizon. A round number, disclosed as one. Nothing in
the statistical findings depends on it -- it selects which moves get
described, not which drivers get judged."""

DRIVERS: tuple[Driver, ...] = (
    Driver(
        driver_id="volatility_expansion",
        name="Volatility Expansion",
        description="recent true range above its trailing median",
        observable_via="forecast.conditions.volatility_expansion",
    ),
    Driver(
        driver_id="volatility_compression",
        name="Volatility Compression",
        description="recent true range below its trailing median",
        observable_via="forecast.conditions.volatility_compression",
    ),
    Driver(
        driver_id="trend_expansion",
        name="Trend Expansion",
        description="directional travel large against its trailing median",
        observable_via="forecast.conditions.trend_expansion",
    ),
    Driver(
        driver_id="trend_exhaustion",
        name="Trend Exhaustion",
        description="trend expansion together with range contraction",
        observable_via="forecast.conditions.trend_exhaustion",
    ),
    Driver(
        driver_id="momentum_continuation",
        name="Momentum Continuation",
        description="three consecutive closes the same way",
        observable_via="forecast.conditions.momentum_continuation",
    ),
    Driver(
        driver_id="mean_reversion_stretch",
        name="Mean Reversion Stretch",
        description="close at the extreme of its trailing range",
        observable_via="forecast.conditions.mean_reversion_stretch",
    ),
    Driver(
        driver_id="regime_transition",
        name="Regime Transition",
        description="the volatility regime changed sides on this bar",
        observable_via="forecast.conditions.regime_transition",
    ),
    Driver(
        driver_id="cross_market_confirmation",
        name="Cross-Market Confirmation",
        description="this instrument and a reference moved the same way",
        observable_via="forecast.conditions.cross_market_confirmation",
    ),
    Driver(
        driver_id="activity_expansion",
        name="Activity Surge",
        description="volume above its trailing median",
        observable_via="forecast.conditions.activity_expansion",
    ),
    Driver(
        driver_id="participation_collapse",
        name="Participation Collapse",
        description="volume below its trailing median",
        observable_via="forecast.conditions.participation_collapse",
    ),
    Driver(
        driver_id="volume_shock",
        name="Volume Shock",
        description="volume above every bar in the trailing window",
        observable_via="forecast.conditions.volume_shock",
    ),
)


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


def build_driver_series(
    ohlc: list[OhlcBar], reference: list[OhlcBar]
) -> dict[str, tuple[bool, ...]]:
    """Every driver that is computable for this instrument.

    Each name passes `require_observable` before it may enter forecasting —
    Rule 7's gate, executed rather than documented. Volume-dependent drivers
    return `None` on FX spot and are simply absent from the result: an
    instrument that cannot measure a driver contributes no evidence about
    it, which is different from contributing evidence against it.
    """
    series: dict[str, tuple[bool, ...]] = {}
    computed: dict[str, tuple[bool, ...] | None] = {
        "volatility_expansion": volatility_expansion(ohlc),
        "volatility_compression": volatility_compression(ohlc),
        "trend_expansion": trend_expansion(ohlc),
        "trend_exhaustion": trend_exhaustion(ohlc),
        "momentum_continuation": momentum_continuation(ohlc),
        "mean_reversion_stretch": mean_reversion_stretch(ohlc),
        "regime_transition": regime_transition(ohlc),
        "cross_market_confirmation": cross_market_confirmation(ohlc, reference),
        "activity_expansion": activity_expansion(ohlc),
        "participation_collapse": participation_collapse(ohlc),
        "volume_shock": volume_shock(ohlc),
    }
    for name, flags in computed.items():
        require_observable(name)
        if name not in OBSERVABLE_CONDITIONS:
            raise SystemExit(f"{name} is not in the observable register")
        if flags is not None:
            series[name] = flags
    return series


def run_cell(
    symbol: str,
    ohlc: list[OhlcBar],
    drivers: dict[str, tuple[bool, ...]],
    horizon: int,
) -> tuple[dict[str, CellEvidence], dict[str, object]]:
    """One instrument at one horizon: hypothesis -> forecast -> resolve ->
    score -> posterior update, for every driver."""
    bars = [Bar(date=b.date, close=b.close) for b in ohlc]
    realised = realised_outcomes(bars, horizon, FLAT_BAND_BPS)
    outcome_at = dict(realised)
    registry = InMemoryForecastRegistry()
    provenance: dict[str, tuple[str, int]] = {}
    hypotheses: dict[str, Hypothesis] = {}

    last = len(bars) - horizon
    for driver_id, flags in drivers.items():
        hypotheses[driver_id] = Hypothesis(
            hypothesis_id=f"{driver_id}:{symbol}:{horizon}d",
            driver_id=driver_id,
            instrument=symbol,
            horizon=f"{horizon}d",
            baseline_id=CLIMATOLOGY_ID,
            created_at=_as_datetime(bars[WARMUP].date),
            statement=(
                f"When {driver_id} is present, the {horizon}-day return "
                f"distribution for {symbol} differs from its baseline."
            ),
        )
        for i in range(WARMUP, last):
            forecast = forecast_regime_conditional(
                bars[: i + 1],
                condition_name=driver_id,
                condition=flags[: i + 1],
                instrument=symbol,
                horizon_days=horizon,
                created_at=_as_datetime(bars[i].date),
                realised=realised,
            )
            if forecast is None or forecast.forecast_id in provenance:
                continue
            registry.record_forecast(forecast)
            provenance[forecast.forecast_id] = (driver_id, i)

    # the baseline every hypothesis must beat, scored on the same windows
    for i in range(WARMUP, last):
        baseline = forecast_climatology(
            bars[: i + 1],
            instrument=symbol,
            horizon_days=horizon,
            created_at=_as_datetime(bars[i].date),
            realised=realised,
        )
        if baseline is None or baseline.forecast_id in provenance:
            continue
        registry.record_forecast(baseline)
        provenance[baseline.forecast_id] = (CLIMATOLOGY_ID, i)

    outcomes: dict[str, list[ConditionOutcome]] = defaultdict(list)
    observations: dict[str, list[EdgeObservation]] = defaultdict(list)
    losses: dict[str, list[tuple[Decimal, Decimal]]] = defaultdict(list)
    leans: dict[str, dict[int, Decimal]] = defaultdict(dict)
    went_up: dict[int, bool] = {}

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
                    unresolvable_reason="no resolving bar",
                ),
                now=resolved_at,
            )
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
        ll = compute_log_loss(forecast, resolution)
        brier = compute_multiclass_brier(forecast, resolution)
        for metric, value in (
            ("log_loss", ll),
            ("brier", brier),
            ("crps", compute_crps(forecast, resolution, outcome_order=OUTCOME_ORDER)),
            ("pit", compute_pit(forecast, resolution, outcome_order=OUTCOME_ORDER)),
        ):
            registry.record_score(
                Score(
                    forecast_id=forecast.forecast_id,
                    metric=metric,
                    value=value,
                    scorer=SCORER,
                    scorer_version=SCORER_VERSION,
                    scored_at=resolved_at,
                )
            )
        p_up, p_down = forecast.probabilities[UP], forecast.probabilities[DOWN]
        losses[producer].append((ll, brier))
        leans[producer][i] = Decimal("0.5") + (p_up - p_down) / Decimal(2)
        went_up[i] = observed == UP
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

    baseline_lean = leans.get(CLIMATOLOGY_ID, {})
    for producer, by_index in leans.items():
        for i, lean in by_index.items():
            if i not in baseline_lean:
                continue
            outcomes[producer].append(
                ConditionOutcome(
                    condition=producer,
                    instrument=symbol,
                    horizon=f"{horizon}d",
                    predicted_up=lean,
                    baseline_up=baseline_lean[i],
                    went_up=went_up[i],
                    sequence=i,
                )
            )

    evidence: dict[str, CellEvidence] = {}
    posteriors: dict[str, str] = {}
    for producer, records in outcomes.items():
        if producer == CLIMATOLOGY_ID or not records:
            continue
        entry = build_entry(records, overlap=horizon)
        # RULE 9: the Bayesian belief update, reached from an entry point
        # that produces a result.
        posterior = update_posterior(
            BetaPosterior(alpha=PRIOR_ALPHA, beta=PRIOR_BETA), observations[producer]
        )
        posteriors[producer] = str(round(compute_posterior_mean(posterior), 4))
        pairs = losses[producer]
        driver_id = producer.split(":")[-1]
        evidence[driver_id] = CellEvidence(
            cell_id=f"{symbol}:{horizon}d",
            instrument=symbol,
            sample_count=entry.sample_size,
            win_rate=entry.hit_rate,
            lift=entry.lifetime_lift,
            brier=sum((b for _l, b in pairs), Decimal(0)) / Decimal(len(pairs)),
            log_loss=sum((loss for loss, _b in pairs), Decimal(0))
            / Decimal(len(pairs)),
            z_score=entry.lift_z,
        )
    return evidence, {
        "instrument": symbol,
        "horizon": f"{horizon}d",
        "forecasts": len(registry.all_forecasts()),
        "hypotheses": len(hypotheses),
        "posteriors": posteriors,
    }


PLACEBO_ROTATIONS = 24
"""How many circular rotations form each driver's null distribution.

**24, because the number bounds what the test can conclude.** A rotation
test's smallest achievable p-value is `1 / (rotations + 1)`: at 8 rotations
nothing can be called significant at 0.05 even in principle, which made the
first version of this gate decorative. 24 gives a floor of 0.04.


A **rotation**, not a shuffle. Shuffling destroys the condition's own
autocorrelation, and these conditions are highly persistent -- a volatility
regime lasts weeks. A placebo without that persistence is easier to beat
than the real thing, which would make the gate a formality. Rotating the
series preserves its temporal structure exactly and destroys only its
alignment with returns, which is the single thing under test.
"""


def cell_z(
    symbol: str, ohlc: list[OhlcBar], flags: tuple[bool, ...], horizon: int
) -> Decimal | None:
    """The lift z for one driver series on one instrument at one horizon."""
    bars = [Bar(date=b.date, close=b.close) for b in ohlc]
    realised = realised_outcomes(bars, horizon, FLAT_BAND_BPS)
    outcome_at = dict(realised)
    last = len(bars) - horizon
    records: list[ConditionOutcome] = []
    for i in range(WARMUP, last):
        observed = outcome_at.get(i)
        if observed is None:
            continue
        baseline = forecast_climatology(
            bars[: i + 1],
            instrument=symbol,
            horizon_days=horizon,
            created_at=_as_datetime(bars[i].date),
            realised=realised,
        )
        conditional = forecast_regime_conditional(
            bars[: i + 1],
            condition_name="placebo",
            condition=flags[: i + 1],
            instrument=symbol,
            horizon_days=horizon,
            created_at=_as_datetime(bars[i].date),
            realised=realised,
        )
        if baseline is None or conditional is None:
            continue
        records.append(
            ConditionOutcome(
                condition="placebo",
                instrument=symbol,
                horizon=f"{horizon}d",
                predicted_up=Decimal("0.5")
                + (conditional.probabilities[UP] - conditional.probabilities[DOWN]) / 2,
                baseline_up=Decimal("0.5")
                + (baseline.probabilities[UP] - baseline.probabilities[DOWN]) / 2,
                went_up=observed == UP,
                sequence=i,
            )
        )
    if len(records) < 30:
        return None
    return build_entry(records, overlap=horizon).lift_z


def placebo_distribution(
    driver_id: str,
    loaded: dict[str, list[OhlcBar]],
    series: dict[str, dict[str, tuple[bool, ...]]],
    *,
    rotations: int = PLACEBO_ROTATIONS,
) -> list[Decimal]:
    """The driver's own null: its combined z when its series is rotated.

    **This is the kill gate.** A driver that cannot beat a rotated copy of
    itself has not shown that its *timing* carries information -- only that
    conditioning on a sparse, persistent series shifts the estimate, which
    the rotations do just as well. The first M104 run found that placebos
    for such a series are systematically negative, so "reliably precedes
    worse-than-baseline forecasts" is the null here, not a discovery.
    """
    out: list[Decimal] = []
    for r in range(rotations):
        groups: dict[str, list[Decimal]] = {}
        for symbol, ohlc in loaded.items():
            flags = series.get(symbol, {}).get(driver_id)
            if flags is None:
                continue
            n = len(flags)
            offset = (n * (r + 1)) // (rotations + 1)
            rotated = tuple(flags[offset:] + flags[:offset])
            zs = [
                z
                for horizon in HORIZONS
                if (z := cell_z(symbol, ohlc, rotated, horizon)) is not None
            ]
            if zs:
                groups[symbol] = zs
        if groups:
            out.append(stouffer_z(groups))
    return out


def research_objects(
    ohlc: list[OhlcBar], drivers: dict[str, tuple[bool, ...]], horizon: int
) -> list[dict[str, object]]:
    """Rule 1: decompose every major move into the drivers present before it.

    **Descriptive only.** A driver present before 80% of big moves is not
    evidence it causes them — it may be present before 80% of *all* days.
    `base_rate` is reported next to `share` for exactly that reason, and the
    difference between them is the only part that carries information.
    """
    moves: list[dict[str, object]] = []
    n = len(ohlc)
    present_before: dict[str, int] = defaultdict(int)
    total = 0
    for i in range(WARMUP, n - horizon):
        move_bps = (
            (ohlc[i + horizon].close - ohlc[i].close) / ohlc[i].close * Decimal(10_000)
        )
        total += 1
        if abs(move_bps) < BIG_MOVE_BPS:
            continue
        drivers_present = sorted(d for d, flags in drivers.items() if flags[i])
        for d in drivers_present:
            present_before[d] += 1
        moves.append(
            {
                "date": ohlc[i].date,
                "move_bps": str(round(move_bps, 1)),
                "direction": "up" if move_bps > 0 else "down",
                "drivers_present": drivers_present,
            }
        )
    if not moves:
        return []
    base_rates = {
        d: Decimal(sum(1 for i in range(WARMUP, n - horizon) if flags[i]))
        / Decimal(max(total, 1))
        for d, flags in drivers.items()
    }
    summary = [
        {
            "driver": d,
            "share_before_big_moves": str(round(Decimal(c) / Decimal(len(moves)), 3)),
            "base_rate_all_days": str(round(base_rates[d], 3)),
            "excess": str(round(Decimal(c) / Decimal(len(moves)) - base_rates[d], 3)),
        }
        for d, c in sorted(present_before.items(), key=lambda kv: -kv[1])
    ]
    return [{"big_moves": len(moves), "of_days": total, "driver_presence": summary}]


def main() -> None:
    key = _api_key()
    symbols = sys.argv[1:] or ["EUR/USD", "GBP/USD", "BTC/USD"]
    loaded = {s: load_bars(key, s) for s in symbols}

    def reference_for(symbol: str) -> list[OhlcBar]:
        """A cross-market reference must be a *different* market.

        The first run used one fixed reference for every instrument, so that
        instrument was its own reference and `cross_market_confirmation`
        fired on every bar (base rate 1.000) — a degenerate condition
        contributing no information for a third of the cells.
        """
        for other, bars in loaded.items():
            if other != symbol:
                return bars
        raise SystemExit("cross-market drivers need at least two instruments")

    evidence: dict[str, list[CellEvidence]] = defaultdict(list)
    series_by_symbol: dict[str, dict[str, tuple[bool, ...]]] = {}
    cells: list[dict[str, object]] = []
    objects: list[dict[str, object]] = []
    pair_presence: dict[str, list[bool]] = defaultdict(list)
    pair_outcomes: list[bool] = []

    for symbol, ohlc in loaded.items():
        if len(ohlc) < WARMUP + 100:
            print(f"--- {symbol}: skipped, too little history ---")
            continue
        drivers = build_driver_series(ohlc, reference_for(symbol))
        series_by_symbol[symbol] = drivers
        print(
            f"--- {symbol}: {len(ohlc)} bars, {len(drivers)} computable drivers ---",
            flush=True,
        )
        for horizon in HORIZONS:
            cell_evidence, report = run_cell(symbol, ohlc, drivers, horizon)
            cells.append(report)
            for driver_id, ev in cell_evidence.items():
                evidence[driver_id].append(ev)
            print(
                f"  {horizon}d: {report['forecasts']} forecasts, "
                f"{len(cell_evidence)} drivers scored",
                flush=True,
            )
        objects.extend(research_objects(ohlc, drivers, 5))
        # pair co-occurrence uses one horizon so the outcome series is well defined
        for i in range(WARMUP, len(ohlc) - 5):
            move = ohlc[i + 5].close - ohlc[i].close
            pair_outcomes.append(move > 0)
            for driver_id in DRIVERS:
                flags = drivers.get(driver_id.driver_id)
                pair_presence[driver_id.driver_id].append(
                    bool(flags[i]) if flags is not None else False
                )

    baseline_rate = (
        Decimal(sum(1 for o in pair_outcomes if o)) / Decimal(len(pair_outcomes))
        if pair_outcomes
        else Decimal("0.5")
    )
    driver_lifts = {
        d: sum((e.lift for e in evs), Decimal(0)) / Decimal(len(evs))
        for d, evs in evidence.items()
    }
    pairs = build_pairs(
        dict(pair_presence),
        pair_outcomes,
        baseline_rate=baseline_rate,
        driver_lifts=driver_lifts,
        overlap=5,
    )
    pair_ps = {p.pair_id: two_sided_p(p.z_score) for p in pairs}
    ranked = assess_drivers(dict(evidence), extra_family=pair_ps)

    print(
        f"\n=== DRIVER RELIABILITY (family = {ranked[0].family_size} tests: "
        f"{len(evidence)} drivers + {len(pair_ps)} pairs) ==="
    )
    for r in ranked:
        print(
            f"  {r.driver_id:<26} n={r.sample_count:>6} cells={r.cell_count} "
            f"lift={r.lift:+.4f} z={r.z_score:>7.2f} p={r.p_value:.4f} "
            f"bonf={'Y' if r.survives_bonferroni else 'n'} "
            f"bh={'Y' if r.survives_bh else 'n'}  {r.status}"
        )

    # ---- KILL GATE: the empirical null, because the parametric one is wrong ----
    # The rotations showed the null distribution of `lift_z` is NOT standard
    # normal: it sits near -2.5 and is over-dispersed. Every p-value above,
    # computed through `normal_cdf`, therefore assumes a null that does not
    # hold, and is a screening statistic only. What governs is the driver's
    # own rotated distribution.
    placebos: dict[str, dict[str, object]] = {}
    screened = sorted(ranked, key=lambda r: -abs(r.z_score))[:PLACEBO_SCREEN]
    required = bonferroni_alpha(family_size=ranked[0].family_size)
    floor_p = Decimal(1) / Decimal(PLACEBO_ROTATIONS + 1)
    print(
        f"\n=== PLACEBO GATE ({PLACEBO_ROTATIONS} rotations; empirical p floor "
        f"{floor_p:.3f}; family-wide Bonferroni needs p <= {required:.5f}) ==="
    )
    for r in screened:
        null = placebo_distribution(r.driver_id, loaded, series_by_symbol)
        if not null:
            continue
        beaten = sum(1 for z in null if abs(z) >= abs(r.z_score))
        empirical_p = Decimal(1 + beaten) / Decimal(1 + len(null))
        ordered_null = sorted(null)
        if empirical_p > Decimal("0.05"):
            final = "REJECTED_BY_PLACEBO"
        elif empirical_p > required:
            # Survives its own null, but the rotation count cannot resolve a
            # p small enough for the family. Not a finding; a candidate.
            final = "CANDIDATE"
        else:
            final = "SUPPORTED"
        placebos[r.driver_id] = {
            "real_z": str(round(r.z_score, 3)),
            "parametric_p": str(round(r.p_value, 6)),
            "rotations": len(null),
            "placebo_min": str(round(ordered_null[0], 3)),
            "placebo_median": str(round(ordered_null[len(null) // 2], 3)),
            "placebo_max": str(round(ordered_null[-1], 3)),
            "placebos_at_least_as_extreme": beaten,
            "empirical_p": str(round(empirical_p, 4)),
            "family_bonferroni_alpha": str(round(required, 6)),
            "rotations_needed_to_certify": int(Decimal(1) / required) - 1,
            "final_status": final,
        }
        print(
            f"  {r.driver_id:<26} z={r.z_score:>7.2f} "
            f"null[{ordered_null[0]:+.2f}..{ordered_null[-1]:+.2f}] "
            f"med {ordered_null[len(null) // 2]:+.2f}  "
            f"emp_p={empirical_p:.4f} ({beaten}/{len(null)})  {final}"
        )

    out = (
        Path(__file__).resolve().parents[5]
        / "docs"
        / "evidence"
        / "m104"
        / "discovery_result.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "cells": cells,
                "family_size": ranked[0].family_size,
                "driver_count": len(evidence),
                "pair_count": len(pair_ps),
                "pair_family_size_if_all_computable": pair_family_size(len(DRIVERS)),
                "drivers": [
                    {
                        "driver_id": r.driver_id,
                        "sample_count": r.sample_count,
                        "cell_count": r.cell_count,
                        "independent_groups": r.independent_groups,
                        "win_rate": str(round(r.win_rate, 4)),
                        "lift": str(round(r.lift, 4)),
                        "brier": str(round(r.brier, 4)),
                        "log_loss": str(round(r.log_loss, 4)),
                        "z_score": str(round(r.z_score, 3)),
                        "p_value": str(round(r.p_value, 6)),
                        "family_size": r.family_size,
                        "survives_bonferroni": r.survives_bonferroni,
                        "survives_bh": r.survives_bh,
                        "status": r.status,
                        "direction": r.direction,
                        "cells": list(r.cells),
                    }
                    for r in ranked
                ],
                "top_positive": [d.driver_id for d in top_positive(ranked)],
                "top_negative": [d.driver_id for d in top_negative(ranked)],
                "pairs": [
                    {
                        "pair_id": p.pair_id,
                        "co_occurrences": p.co_occurrences,
                        "effective_sample": p.effective_sample,
                        "lift": str(round(p.lift, 4)),
                        "z_score": str(round(p.z_score, 3)),
                        "p_value": str(round(pair_ps[p.pair_id], 6)),
                        "excess_over_marginals": str(round(p.excess_over_marginals, 4)),
                    }
                    for p in sorted(pairs, key=lambda p: pair_ps[p.pair_id])
                ],
                "placebo_gate": placebos,
                "research_objects": objects,
            },
            indent=1,
        )
    )
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
