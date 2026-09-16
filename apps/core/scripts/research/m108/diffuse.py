"""M108 — the Information Diffusion Engine research run.

Answers one question with evidence: **where does information appear first,
and how long does it take to reach every other market?**

The run is in seven phases and each one can refuse the next. Phase 0 is
unusual and deserves its reason: before measuring anything it re-derives
the calendar's UTC offset *from price behaviour*, **separately in each of
the vendor's two timestamp regimes**, by placing the same events at four
candidate offsets and asking which one the market actually reacts to.

That check is not ceremony. The first version of this run assumed one
constant offset, derived correctly from 2024 data, and the vendor had
changed it in late 2025 — so every release in the second half of the window
landed an hour from where it happened, which at a one-minute horizon is
sixty bars. The symptom was a source bucket that thinned from fourteen
events a month to one, and it looked exactly like missing vendor data.
`market.OFFSET_REGIMES` now carries the measured regimes and this phase
confirms each of them against the market before anything else runs. If the
prices disagree with the table, the run stops rather than reporting.
"""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))

from market import (
    AMBIGUOUS_SPAN,
    CONTINUOUS_INSTRUMENTS,
    SESSION_INSTRUMENTS,
    api_key,
    calendar_rows,
    candles,
    release_time_utc,
)

from aurum_core.causal_discovery import assess_family, bonferroni_alpha
from aurum_core.diffusion import (
    HORIZONS,
    PERMUTATION_ALPHA,
    DiffusionError,
    InformationEvent,
    build_decay_profile,
    classify,
    classify_source,
    compute_event_id,
    measure_lead_lag,
    measure_reaction,
    synchronise,
)

STUDY_START = "2024-07-01"
STUDY_END = "2026-07-01"

TRAIN_WINDOW = ("2024-07-01", "2025-09-18")
TEST_WINDOW = ("2025-12-04", "2026-07-01")
"""**The split is the vendor's own timestamp regimes, not an arbitrary
fraction.** `market.OFFSET_REGIMES` records that the calendar was stamped
UTC+1 until 2025-09-17 and plain UTC from 2025-12-04, with ten ambiguous
weeks between. Those weeks have to be dropped whatever the design, and once
they are, the two regimes are a ready-made train/test split separated by a
gap — which is a stronger test than a 70/30 cut of one continuous period,
because the two halves are not adjacent and were not even stamped the same
way. A relationship that holds across both survived a vendor change as well
as a calendar one."""

REACTION_ROTATIONS = 200
"""Requested **whole-day** null placements. Not rotations to arbitrary
offsets: scheduled releases land at busy minutes, and a null that scatters
them across all hours compares a busy minute against a quiet one. Measured
on a synthetic series whose volatility peaks daily, events carrying *zero*
information scored excess ratios of 5.12, 9.08, 9.00, 13.56 and 29.72
against an all-hours baseline, and 1.04, 0.97, 0.99, 0.86 and 1.14 against
the same clock time on other days.

The number usable is bounded by the days in the window and by how many days
carry no event, so `rotations_used` is what sets the p floor and it is
reported per cell rather than assumed."""

PRIMARY_FAMILY_SOURCES = 1
"""**The confirmatory family is one source across all instruments.** Nine
cells give a Bonferroni alpha of 0.00556, which needs 180 usable placements
— achievable in a window of this length. Eighteen cells would need 360,
which a 209-day test window cannot supply, so a two-source confirmatory
family would be unreachable however real the effect. The remaining sources
are measured and reported as exploratory under Benjamini-Hochberg, and
labelled as such rather than quietly folded into the headline."""

LEADLAG_ROTATIONS = 400
"""Floors p at 1/401 = 0.00249, below the ten-pair alpha of 0.005. The
lead/lag null rotates within the shared sequence rather than shifting by
days: it tests alignment between two series measured at the *same* moments,
so time of day is already held fixed on both sides."""

MIN_SOURCE_EVENTS = 60
MAX_SOURCES = 4
"""Four release hours times nine instruments is a 36-cell family. Kept
small and pre-registered for the same reason `PAIRS` is: a wider sweep
needs more rotations than it is worth to make its own gate reachable."""

EASTERN = ZoneInfo("America/New_York")
PRE_EVENT_HORIZONS: tuple[tuple[str, int], ...] = (
    ("-4h", -240),
    ("-1h", -60),
    ("-15m", -15),
    ("-5m", -5),
)

PAIRS: tuple[tuple[str, str, str], ...] = (
    ("GLD", "XAU/USD", "positive control — a gold ETF against spot gold"),
    ("SPY", "QQQ", "positive control — two overlapping US equity indices"),
    ("TLT", "EUR/USD", "does the bond market move before FX?"),
    ("EUR/USD", "XAU/USD", "does FX move before gold?"),
    ("HYG", "SPY", "does credit move before equities?"),
    ("TLT", "SPY", "does the bond market move before equities?"),
    ("TLT", "GLD", "does the bond market move before gold?"),
    ("SPY", "BTC/USD", "do equities move before crypto?"),
    ("EUR/USD", "USD/JPY", "do the two largest currency pairs lead each other?"),
    ("HYG", "TLT", "does credit move before rates?"),
)
"""**Pre-registered, and deliberately small.** A blind sweep of all 36 pairs
would need 720 rotations to be reachable under Bonferroni, and would be a
search rather than a test. These ten are the brief's own questions plus two
positive controls — pairs that *must* come back related, because an engine
that cannot find a gold ETF in spot gold has nothing to say about anything
harder."""

CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/m108cache"
)
OUT = Path(__file__).resolve().parents[5] / "docs/evidence/m108"


def log(message: str) -> None:
    print(message, flush=True)


def _window(
    bars: list[tuple[datetime, Decimal]], window: tuple[str, str]
) -> list[tuple[datetime, Decimal]]:
    low = datetime.fromisoformat(window[0]).replace(tzinfo=UTC)
    high = datetime.fromisoformat(window[1]).replace(tzinfo=UTC)
    return [(t, p) for t, p in bars if low <= t < high]


def split_series(
    bars: list[tuple[datetime, Decimal]],
) -> tuple[list[tuple[datetime, Decimal]], list[tuple[datetime, Decimal]]]:
    """Train and test, cut at the vendor's timestamp-regime boundaries."""
    return _window(bars, TRAIN_WINDOW), _window(bars, TEST_WINDOW)


def build_events(
    rows: list[dict[str, object]], *, source: str, times: list[datetime]
) -> list[InformationEvent]:
    events: list[InformationEvent] = []
    for row, when in zip(rows, times, strict=True):
        events.append(
            InformationEvent(
                event_id=compute_event_id(
                    source=source,
                    event_time=when,
                    instrument="US",
                    category="ECONOMIC_RELEASE",
                ),
                source=source,
                event_time=when,
                instrument="US",
                category="ECONOMIC_RELEASE",
                magnitude=Decimal(1),
                surprise=None,
                confidence=Decimal(1),
                description=str(row.get("event") or ""),
            )
        )
    # Several releases share a minute; identity collapses them, which is the
    # point — one moment is one event, not six.
    return list({e.event_id: e for e in events}.values())


# --------------------------------------------------------------- phase 0 ---


def calibrate_regime(
    rows: list[dict[str, object]],
    series: list[tuple[datetime, Decimal]],
    *,
    window: tuple[str, str],
    label: str,
) -> dict[str, object]:
    """Re-derive one regime's UTC offset from price behaviour.

    Candidate offsets are applied to the **raw vendor stamp**, so the test
    presupposes nothing about the answer. The offset the market reacts to
    hardest is the true one.

    Two choices matter. EUR/USD is the probe because it is open at every
    candidate hour — a session instrument would confuse "wrong offset" with
    "market was shut", which is the very distinction the rest of the study
    depends on. And the releases used are those sharing the regime's modal
    stamp, which selects the scheduled macro hour without assuming which
    hour that is in UTC.
    """
    low = datetime.fromisoformat(window[0]).replace(tzinfo=UTC)
    high = datetime.fromisoformat(window[1]).replace(tzinfo=UTC)

    stamped: list[tuple[dict[str, object], datetime]] = []
    for row in rows:
        raw = str(row.get("datetime") or "")
        if len(raw) < 19:
            continue
        try:
            parsed = datetime.fromisoformat(raw[:19]).replace(tzinfo=UTC)
        except ValueError:
            continue
        if low <= parsed < high:
            stamped.append((row, parsed))
    if not stamped:
        return {"refused": "no stamped releases inside the regime window"}

    clock = defaultdict(int)
    for _row, when in stamped:
        clock[when.strftime("%H:%M")] += 1
    modal = max(clock.items(), key=lambda kv: (kv[1], kv[0]))[0]
    macro = [(r, t) for r, t in stamped if t.strftime("%H:%M") == modal]
    log(f"  {label}: modal raw stamp {modal} ({len(macro)} releases)")

    results: dict[str, object] = {"modal_raw_stamp": modal, "releases": len(macro)}
    scores: dict[str, Decimal] = {}
    for offset in (-1, 0, 1, 2):
        shifted = [t - timedelta(hours=offset) for _r, t in macro]
        events = build_events(
            [r for r, _t in macro], source=f"probe_{label}_{offset}", times=shifted
        )
        try:
            curve = measure_reaction(
                events, series, instrument="EUR/USD", rotations=200
            )
        except DiffusionError as exc:
            results[str(offset)] = {"refused": str(exc)[:160]}
            continue
        short = curve.point("5m")
        assert short is not None
        scores[str(offset)] = short.excess_ratio
        results[str(offset)] = {
            "events": curve.event_count,
            "excess_5m": str(round(short.excess_ratio, 4)),
            "empirical_p": str(round(curve.empirical_p or Decimal(1), 5)),
        }
        log(
            f"    offset {offset:+d}h: n={curve.event_count:<4} "
            f"excess@5m={short.excess_ratio:.4f} p={curve.empirical_p}"
        )
    results["price_implied_offset"] = (
        max(scores, key=lambda o: scores[o]) if scores else None
    )
    return results


# --------------------------------------------------------------- phases ---


def main() -> int:
    key = api_key()
    OUT.mkdir(parents=True, exist_ok=True)
    started = time.time()

    log(f"M108 diffusion study {STUDY_START} .. {STUDY_END}")
    log("  fetching calendar ...")
    rows = calendar_rows(key, start=STUDY_START, end=STUDY_END)
    timed = [(r, release_time_utc(r)) for r in rows]
    timed = [(r, t) for r, t in timed if t is not None]
    log(f"  {len(rows)} US releases, {len(timed)} with an intraday stamp")

    instruments = (*CONTINUOUS_INSTRUMENTS, *SESSION_INSTRUMENTS)
    series: dict[str, list[tuple[datetime, Decimal]]] = {}
    for symbol in instruments:
        t0 = time.time()
        bars = candles(key, symbol, start=STUDY_START, end=STUDY_END, cache=CACHE)
        series[symbol] = bars
        log(f"  {symbol:<9} {len(bars):>8} bars  ({time.time()-t0:.0f}s)")

    # ------------------------------------------------------------ phase 0 ---
    log("\nPHASE 0 — each regime's UTC offset, re-derived from price behaviour")
    calibration: dict[str, object] = {}
    for label, window, expected in (
        ("train", TRAIN_WINDOW, "1"),
        ("test", TEST_WINDOW, "0"),
    ):
        outcome = calibrate_regime(rows, series["EUR/USD"], window=window, label=label)
        outcome["table_offset"] = expected
        calibration[label] = outcome
        implied = outcome.get("price_implied_offset")
        agrees = implied == expected
        outcome["agrees_with_table"] = agrees
        log(
            f"  {label}: price-implied {implied}h, table says {expected}h "
            f"-> {'AGREE' if agrees else 'DISAGREE'}"
        )
        if not agrees:
            log(
                "  STOP: prices disagree with the offset table. Measuring "
                "anything past this point would place every event an hour "
                "from where it happened."
            )
            return 1

    # ------------------------------------------------------------ phase 1 ---
    log("\nPHASE 1 — event sources, grouped by their release hour in ET")
    by_hour: dict[str, list[tuple[dict[str, object], datetime]]] = defaultdict(list)
    for row, when in timed:
        label = when.astimezone(EASTERN).strftime("%H%M")
        by_hour[f"us_release_{label}_et"].append((row, when))
    eligible = {
        name: items
        for name, items in by_hour.items()
        if len(items) >= MIN_SOURCE_EVENTS
    }
    sources = dict(sorted(eligible.items(), key=lambda kv: -len(kv[1]))[:MAX_SOURCES])
    log(
        f"  {len(eligible)} release hours clear MIN_SOURCE_EVENTS="
        f"{MIN_SOURCE_EVENTS}; the {len(sources)} largest are the family"
    )
    for name, items in sorted(sources.items(), key=lambda kv: -len(kv[1]))[:10]:
        opens = "outside" if int(name.split("_")[2][:2]) < 9 else "inside"
        log(f"  {name:<24} n={len(items):<5} ({opens} the US cash session)")

    # ------------------------------------------------------------ phase 2 ---
    log("\nPHASE 2/3 — reaction curves, decay, and the pre-event window")
    reactions: list[dict[str, object]] = []
    p_values: dict[str, Decimal] = {}
    for name, items in sorted(sources.items(), key=lambda kv: -len(kv[1])):
        rows_, times_ = [i[0] for i in items], [i[1] for i in items]
        events = build_events(rows_, source=name, times=times_)
        for symbol in instruments:
            train, test = split_series(series[symbol])
            record: dict[str, object] = {
                "source": name,
                "instrument": symbol,
                "events_available": len(events),
            }
            try:
                curve = measure_reaction(
                    events, test, instrument=symbol, rotations=REACTION_ROTATIONS
                )
            except DiffusionError as exc:
                record["refused"] = str(exc)[:200]
                reactions.append(record)
                continue
            profile = build_decay_profile(curve)
            try:
                in_sample = measure_reaction(
                    events, train, instrument=symbol, rotations=REACTION_ROTATIONS
                )
                in_sample_p = in_sample.empirical_p
            except DiffusionError:
                in_sample_p = None
            try:
                pre = measure_reaction(
                    events,
                    test,
                    instrument=symbol,
                    rotations=REACTION_ROTATIONS,
                    horizons=PRE_EVENT_HORIZONS,
                )
                pre_p = pre.empirical_p
            except DiffusionError:
                pre_p = None

            key_ = f"{name}|{symbol}"
            assert curve.empirical_p is not None
            p_values[key_] = curve.empirical_p
            record.update(
                {
                    "events_measured": curve.event_count,
                    "events_dropped": curve.dropped_events,
                    "placements": curve.rotations_used,
                    "relocation_fraction": str(round(curve.relocation_fraction, 4)),
                    "empirical_p": str(curve.empirical_p),
                    "in_sample_p": str(in_sample_p) if in_sample_p else None,
                    "pre_event_p": str(pre_p) if pre_p else None,
                    "peak_horizon_minutes": profile.peak_horizon_minutes,
                    "peak_excess": str(round(profile.peak_excess, 4)),
                    "peak_p": str(profile.peak_empirical_p),
                    "half_life_minutes": (
                        str(round(profile.half_life_minutes, 2))
                        if profile.half_life_minutes is not None
                        else None
                    ),
                    "absorption_minutes": (
                        str(profile.absorption_minutes)
                        if profile.absorption_minutes is not None
                        else None
                    ),
                    "absorbed_instantly": profile.absorbed_instantly,
                    "reverted": profile.reverted,
                    "signed_at_peak_bps": str(round(profile.signed_at_peak_bps, 3)),
                    "signed_at_longest_bps": str(
                        round(profile.signed_at_longest_bps, 3)
                    ),
                    "points": [
                        {
                            "horizon": p.horizon,
                            "excess_ratio": str(round(p.excess_ratio, 4)),
                            "mean_abs_bps": str(round(p.mean_abs_move_bps, 3)),
                            "signed_excess_bps": str(round(p.signed_excess_bps, 3)),
                            "p": str(p.empirical_p),
                        }
                        for p in curve.points
                    ],
                }
            )
            reactions.append(record)
            log(
                f"  {name:<22} {symbol:<9} n={curve.event_count:<4} "
                f"drop={curve.dropped_events:<4} place={curve.rotations_used:<4} "
                f"peak={profile.peak_excess:.3f}@{profile.peak_horizon_minutes}m "
                f"p={float(curve.empirical_p):.4f} "
                f"pre_p={float(pre_p) if pre_p else None}"
            )

    # ------------------------------------------------------------ phase 4 ---
    log("\nPHASE 4 — cross-market lead/lag, ten pre-registered pairs")
    leadlag: list[dict[str, object]] = []
    lead_p: dict[str, Decimal] = {}
    family_alpha = bonferroni_alpha(family_size=len(PAIRS))
    for left, right, question in PAIRS:
        record = {"left": left, "right": right, "question": question}
        try:
            window = synchronise(series[left], series[right], left=left, right=right)
            record["shared_bars"] = window.shared_timestamps
            record["overlap_fraction"] = str(round(window.overlap_fraction, 4))
            train_l, test_l = split_series(series[left])
            train_r, test_r = split_series(series[right])
            t0 = time.time()
            out = measure_lead_lag(
                test_l,
                test_r,
                left=left,
                right=right,
                family_size=len(PAIRS),
                rotations=LEADLAG_ROTATIONS,
            )
            ins = measure_lead_lag(
                train_l,
                train_r,
                left=left,
                right=right,
                family_size=len(PAIRS),
                rotations=LEADLAG_ROTATIONS,
            )
            held = (
                ins.empirical_p <= Decimal("0.05")
                and ins.leader == out.leader
                and ins.best_lag_minutes == out.best_lag_minutes
            )
            decided = classify(
                out, family_alpha=family_alpha, tested_out_of_sample=held
            )
            lead_p[f"{left}->{right}"] = decided.empirical_p
            record.update(
                {
                    "leader": decided.leader,
                    "follower": decided.follower,
                    "best_lag_minutes": decided.best_lag_minutes,
                    "correlation_at_best_lag": str(
                        round(decided.correlation_at_best_lag, 5)
                    ),
                    "correlation_at_zero": str(round(decided.correlation_at_zero, 5)),
                    "null_median": str(round(decided.null_median, 5)),
                    "null_max": str(round(decided.null_max, 5)),
                    "empirical_p": str(decided.empirical_p),
                    "in_sample_p": str(ins.empirical_p),
                    "in_sample_lag": ins.best_lag_minutes,
                    "in_sample_leader": ins.leader,
                    "held_out_of_sample": held,
                    "n_shared": decided.n_shared,
                    "stability": str(decided.stability),
                    "status": decided.status,
                    "failures": list(decided.failures),
                    "seconds": round(time.time() - t0, 1),
                }
            )
            log(
                f"  {left:>8} -> {right:<9} lag={decided.best_lag_minutes:>3}m "
                f"r={decided.correlation_at_best_lag:+.4f} "
                f"r0={decided.correlation_at_zero:+.4f} p={decided.empirical_p} "
                f"stab={decided.stability} {decided.status} "
                f"({record['seconds']}s)"
            )
        except DiffusionError as exc:
            record["refused"] = str(exc)[:200]
            log(f"  {left:>8} -> {right:<9} REFUSED: {str(exc)[:110]}")
        leadlag.append(record)

    # ------------------------------------------------------------ phase 5 ---
    log("\nPHASE 5 — information source leaderboard")
    reaction_alpha = bonferroni_alpha(family_size=max(len(p_values), 1))
    leaderboard: list[dict[str, object]] = []
    measured = [r for r in reactions if "empirical_p" in r]
    for name in sorted({str(r["source"]) for r in measured}):
        mine = [r for r in measured if r["source"] == name]
        best_row = min(mine, key=lambda r: Decimal(str(r["empirical_p"])))
        impact = sum(
            1 for r in mine if Decimal(str(r["empirical_p"])) <= reaction_alpha
        )
        # Stability is TEMPORAL, not cross-market: the fraction of tested
        # instruments where the source cleared its null in BOTH the train
        # and the test regime. An earlier draft passed the cross-market hit
        # fraction here, which reads as agreement across markets and was
        # being compared against a gate whose threshold is documented as
        # agreement across sub-periods — two different quantities sharing a
        # name, which is how a gate quietly stops meaning what it says.
        held_both = sum(
            1
            for r in mine
            if r.get("in_sample_p")
            and Decimal(str(r["in_sample_p"])) <= PERMUTATION_ALPHA
            and Decimal(str(r["empirical_p"])) <= PERMUTATION_ALPHA
        )
        stability = Decimal(held_both) / Decimal(len(mine))
        reliability = classify_source(
            source=name,
            events=int(best_row["events_measured"]),
            reaction_p=Decimal(str(best_row["empirical_p"])),
            pre_event_p=(
                Decimal(str(best_row["pre_event_p"]))
                if best_row.get("pre_event_p")
                else None
            ),
            family_alpha=reaction_alpha,
            peak_horizon_minutes=int(best_row["peak_horizon_minutes"]),
            shortest_horizon_minutes=HORIZONS[0][1],
            absorbed_instantly=bool(best_row["absorbed_instantly"]),
            stability=stability,
            novelty=Decimal(0),
            cross_market_impact=impact,
            predictive_value=Decimal(0),
            reaction_speed_minutes=Decimal(str(best_row["peak_horizon_minutes"])),
        )
        leaderboard.append(
            {
                "source": reliability.source,
                "events": reliability.events,
                "best_instrument": best_row["instrument"],
                "best_p": str(best_row["empirical_p"]),
                "reaction_speed_minutes": str(reliability.reaction_speed_minutes),
                "cross_market_impact": reliability.cross_market_impact,
                "markets_tested": len(mine),
                "markets_holding_in_both_regimes": held_both,
                "stability": str(reliability.stability),
                "stability_definition": (
                    "fraction of tested instruments significant in BOTH the "
                    "train and the test regime"
                ),
                "status": reliability.status,
                "notes": reliability.notes,
            }
        )
        log(
            f"  {reliability.source:<24} {reliability.status:<12} "
            f"best={best_row['instrument']} p={best_row['empirical_p']} "
            f"impact={impact}/{len(mine)} stable={held_both}/{len(mine)}"
        )

    # ------------------------------------------------------------ phase 6 ---
    log("\nPHASE 6 — multiplicity across the whole scan")
    verdicts: dict[str, object] = {}
    primary_names = sorted(sources, key=lambda n: -len(sources[n]))[
        :PRIMARY_FAMILY_SOURCES
    ]
    floor_by_cell = {
        f"{r['source']}|{r['instrument']}": Decimal(1)
        / Decimal(1 + int(str(r["placements"])))
        for r in reactions
        if r.get("placements")
    }
    attempted = {
        "reaction_confirmatory": sum(
            1 for r in reactions if str(r["source"]) in primary_names
        ),
        "reaction_exploratory": sum(
            1 for r in reactions if str(r["source"]) not in primary_names
        ),
    }

    for label, subset in (
        (
            "reaction_confirmatory",
            {k: v for k, v in p_values.items() if k.split("|")[0] in primary_names},
        ),
        (
            "reaction_exploratory",
            {k: v for k, v in p_values.items() if k.split("|")[0] not in primary_names},
        ),
    ):
        if not subset:
            continue
        family = assess_family(subset)
        # The floor must come from THIS family's own cells. Taking the worst
        # across every cell in the run reports one family's power ceiling
        # against another family's threshold, which is not a statement about
        # either.
        worst_floor = max(
            (floor_by_cell[k] for k in subset if k in floor_by_cell),
            default=Decimal(1),
        )
        reachable = worst_floor <= family.bonferroni_alpha
        verdicts[label] = {
            "family_size": family.family_size,
            "cells_attempted": attempted[label],
            "bonferroni_alpha": str(family.bonferroni_alpha),
            "worst_p_floor": str(round(worst_floor, 6)),
            "bonferroni_gate_reachable": reachable,
            "expected_false_positives": str(family.expected_false_positives),
            "survives_bonferroni": list(family.survives_bonferroni),
            "survives_bh": list(family.survives_bh),
        }
        log(
            f"  {label}: family={family.family_size} "
            f"alpha={family.bonferroni_alpha:.5f} floor={worst_floor:.5f} "
            f"reachable={reachable} "
            f"bonferroni={len(family.survives_bonferroni)} "
            f"bh={len(family.survives_bh)} "
            f"(expected by chance: {family.expected_false_positives})"
        )
    verdicts["primary_sources"] = primary_names
    if lead_p:
        family = assess_family(lead_p)
        verdicts["leadlag"] = {
            "family_size": family.family_size,
            "bonferroni_alpha": str(family.bonferroni_alpha),
            "expected_false_positives": str(family.expected_false_positives),
            "survives_bonferroni": list(family.survives_bonferroni),
            "survives_bh": list(family.survives_bh),
        }
        log(
            f"  lead/lag family={family.family_size} "
            f"alpha={family.bonferroni_alpha} "
            f"survivors={len(family.survives_bonferroni)}"
        )
    leading = [r for r in leadlag if r.get("status") == "LEADING"]
    log(f"\n  LEADING relationships: {len(leading)}")
    for r in leading:
        log(f"    {r['leader']} -> {r['follower']} by {r['best_lag_minutes']}m")

    payload = {
        "study_window": {"start": STUDY_START, "end": STUDY_END},
        "train_window": list(TRAIN_WINDOW),
        "test_window": list(TEST_WINDOW),
        "excluded_span": list(AMBIGUOUS_SPAN),
        "rotations": {
            "reaction": REACTION_ROTATIONS,
            "leadlag": LEADLAG_ROTATIONS,
        },
        "timezone_calibration": calibration,
        "sources": {k: len(v) for k, v in sorted(sources.items())},
        "reactions": reactions,
        "leadlag": leadlag,
        "leaderboard": leaderboard,
        "multiplicity": verdicts,
        "seconds": round(time.time() - started, 1),
    }
    target = OUT / "diffusion_result.json"
    target.write_text(json.dumps(payload, indent=1))
    log(f"\nwrote {target}  ({time.time()-started:.0f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
