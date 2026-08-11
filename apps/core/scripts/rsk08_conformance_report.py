#!/usr/bin/env python3
"""Operator CLI — DOC-14 §20 stop-distance conformance against RSK-08/09.

    python scripts/rsk08_conformance_report.py

Measures `distance_fraction = abs(entry_price - stop_price) / entry_price`
for every `SetupCandidate` the production `TrendPullbackStrategy` emits
across the verified XAU/USD region, and reports how many fall outside
`[RSK-08, RSK-09]`. Read-only: persists no feature values, no regime
records, no candidates, no campaign.

**Reproducibility is this script's primary obligation.** A conformance
number measured against a different database than the one it claims is
worse than no number at all, so every input the published result depends
on is asserted before any measurement runs. Any mismatch exits non-zero
with the expected and actual values named. Nothing is inferred, defaulted
or silently tolerated.

Two disclosed deviations from the live pipeline, both required by the
read-only constraint and both preserved verbatim from the original
measurement so the number is comparable:

1. `intelligence.FeatureView` reads *persisted* `feature_values` rows.
   This script persists nothing, so feature values are computed with the
   production `intelligence.features` functions over production
   `MarketView` candles and passed through a read-only adapter with the
   same interface. The values are production values; only transport
   differs.
2. `MarketView` is queried once per timeframe and sliced in memory rather
   than reconstructed per instant, which would issue ~5.6M queries. The
   slice preserves `MarketView`'s `start`-exclusive, `<= evaluation_time`
   semantics; the prefetch itself is verification-filtered by the real
   `MarketView`, so only `verified` candles ever enter the window.

Strategy, regime engine, parameters and risk arithmetic are production
and unmodified.

Exit codes:
    0  conformant and reproduced the published measurement
    1  measurement reproduced, but RSK-08/09 violations found
    2  provenance mismatch — measurement not attempted
    3  measurement ran but did not reproduce the published population
    4  unexpected error — aborted before reaching a verdict

Code **4** exists because of audit finding F-1. Python exits `1` on an
uncaught exception, which collided with "reproduced, but violations
found" — a crash and a real violation report were indistinguishable by
exit code alone. Every code below 4 now means a verdict was reached and
printed; 4 means no verdict exists. A crash could never produce a false
green (exit 0 is returned only after all fault lists are empty), so this
corrected a misleading *red*, never a false pass.
"""

from __future__ import annotations

import bisect
import hashlib
import subprocess
import sys
import traceback
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import NoReturn, cast

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from collections.abc import Mapping

from aurum_contracts import (
    CandleId,
    DecimalValue,
    FeatureId,
    FeatureStatus,
    FeatureValueEntry,
    FeatureVector,
)
from sqlalchemy import select

from aurum_core.intelligence import features as fx
from aurum_core.intelligence.engine import (
    CURRENT_FEATURE_ENGINE_VERSION,
    CURRENT_FEATURE_VERSIONS,
    DEFAULT_ATR_PERIOD,
    DEFAULT_EMA_PERIOD,
    DEFAULT_ROLLING_LOOKBACK,
    EMA_BURN_IN_MULTIPLE,
    FEATURE_VECTOR_SCHEMA_VERSION,
)
from aurum_core.intelligence.regime import (
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
    RegimeEngine,
)
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.market_view import MarketView, ServedCandle
from aurum_core.marketdata.models import DataQualityState
from aurum_core.pipeline.strategy_bootstrap import (
    bootstrap_trend_pullback_parameters,
    resolve_trend_pullback_parameters,
)
from aurum_core.risk.sizing import stop_distance
from aurum_core.strategies.framework import (
    NoTrade,
    SetupCandidate,
    StrategyContext,
)
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from aurum_core.strategies.trend_pullback import parameters as tp

# --- The measured environment. Every value here was recorded when the -----
# --- published result was produced; a mismatch invalidates comparison. ----

INSTRUMENT = "XAU/USD"
REGION_START = datetime(2025, 10, 12, 22, 5, tzinfo=UTC)
REGION_END = datetime(2025, 11, 27, 19, 30, tzinfo=UTC)

EXPECTED_5M_CANDLES = 9353
EXPECTED_1H_CANDLES = 1446
"""Counts as returned by `MarketView` — i.e. **after** verification
filtering. The raw 1h row count over the same span is 2,249; the
difference is precisely the unverified candles MarketView refuses, so
asserting the filtered count also asserts the verification state."""

EXPECTED_5M_DIGEST = "06f73a593dc51e199011bbe38524de0fe48028210e02983ca926693d812ba3d9"
EXPECTED_1H_DIGEST = "2a8b5ecda901808e0cff4e764ac28d9e4df6c75b408d836614f35aac2275ad9a"
"""SHA-256 over the ordered served window (see `canonical_window_digest`).
Authoritative for identity; the counts above are retained purely to make a
digest mismatch diagnosable."""

EXPECTED_VECTOR_SCHEMA = "fv-v4"
EXPECTED_EMA_VERSION = "v2"

# `STRATEGY_VERSION` is deliberately NOT asserted (audit finding H1). It
# was set once at Milestone 5 and has not moved through any subsequent
# change to `strategy.py`, so asserting it would pass across an arbitrary
# rewrite — protection in appearance only. Strategy identity is instead
# protected indirectly, by the reproduction assertions below: a
# behavioural change shifts the candidate population, the long/short
# split, the minimum fraction, or the NoTrade histogram.
EXPECTED_REGIME_ENGINE_VERSION = "v2"
EXPECTED_TAXONOMY_VERSION = "v1"
EXPECTED_FEATURE_ENGINE_VERSION = "v1"

# --- Engine feature constants (audit finding H2). ------------------------
# The measurement calls `intelligence.features` with these module
# constants directly, so they are part of the measured environment even
# though they are not TrendPullback parameters. Demonstrated by mutation:
# ATR period 14 -> 10 yields 595 candidates; rolling lookback 20 -> 19
# yields 586. Pinned explicitly rather than inferred at runtime.
EXPECTED_DEFAULT_ATR_PERIOD = 14
EXPECTED_DEFAULT_ROLLING_LOOKBACK = 20
EXPECTED_DEFAULT_EMA_PERIOD = 50
EXPECTED_EMA_BURN_IN_MULTIPLE = 12

# --- The published measurement (Finding 1). ------------------------------
# Conformance alone is not reproduction: a drifted strategy could emit a
# different population that still contains zero violations and would
# otherwise report PASS. These pin the measurement itself.
EXPECTED_USABLE = 8673
EXPECTED_CANDIDATES = 583
EXPECTED_LONG = 363
EXPECTED_SHORT = 220
EXPECTED_MIN_FRACTION = Decimal("0.00059244")
"""Minimum observed `distance_fraction`, quantized to 8dp — the precision
`docs/evidence/m72b-rsk08-conformance.md` publishes.

**Diagnostic only since PR-5d**, superseded as an assertion by
`EXPECTED_FRACTION_DIGEST`, which subsumes it: any change to the minimum
necessarily changes a hashed value. Retained because a bare digest
mismatch is undiagnosable."""
EXPECTED_MEDIAN_FRACTION = Decimal("0.00284202")
"""Median observed `distance_fraction` (audit finding H3, demonstrated).

The minimum alone was insufficient: doubling the long-side entry buffer
during PR-5b validation left the candidate count, the long/short split,
the minimum and the NoTrade histogram all unchanged — the minimum derives
from a *short* candidate — while shifting the median from 0.00284202 to
0.00289256. The script reported PASS.

Diagnostic only since PR-5d — see `EXPECTED_MIN_FRACTION`."""
EXPECTED_MAX_FRACTION = Decimal("0.02861345")
"""Maximum observed `distance_fraction`. Added by PR-5d as a diagnostic so
a digest-mismatch message brackets the whole distribution rather than
only its lower half."""
_FRACTION_QUANTUM = Decimal("0.00000001")

EXPECTED_FRACTION_DIGEST = (
    "3f97958c7c5609c533017fb56c43c2b2a13fb9ff638a72fbeb927d1ca5498512"
)
"""SHA-256 over the ordered distance-fraction vector — see
`canonical_fraction_digest`.

PR-5d. Order statistics cannot settle the reproduction question: each
pinned statistic constrains exactly one rank out of 583 and leaves a
constructible band everywhere else. Two adversarial mutations
demonstrated this against the real population —

* clamping stop distance at 2% of entry preserved the candidate count,
  the long/short split, the minimum, the median and the NoTrade
  histogram, moving only the maximum;
* widening stops by 10% strictly inside the band 0.005..0.02 preserved
  count, split, minimum, median, **maximum** and histogram while
  materially changing 87 of 583 candidates. The script reported PASS.

A digest is a function of every value, so no such band survives. Min,
median and max are retained above as diagnostics, matching G1's "content
digests are authoritative; counts are explanatory only" discipline."""

EXPECTED_NO_TRADE: dict[str, int] = {
    "I-01": 2512,
    "C-03": 2103,
    "R-01": 1322,
    "C-04": 1119,
    "I-05": 834,
    "C-02": 136,
    "L-01": 64,
}
"""First-failing-rule histogram. Asserted because it is the most
sensitive available signature of the strategy's gate behaviour: a change
to any of L-01..I-05 shifts it even when the emitted population does
not."""

RSK_08 = Decimal("0.0005")
RSK_09 = Decimal("0.05")

N_PRIMARY = max(DEFAULT_ROLLING_LOOKBACK, DEFAULT_ATR_PERIOD) + 1
N_HOURLY = DEFAULT_EMA_PERIOD * EMA_BURN_IN_MULTIPLE
_HOURLY_PREFETCH_DAYS = 90


class ProvenanceError(RuntimeError):
    """An input differs from the environment the published result used."""


@dataclass(frozen=True, slots=True)
class _Served:
    entry: FeatureValueEntry
    source_candle_ids: tuple[str, ...]
    engine_version: str
    evaluation_time: datetime


class _FeatureViewAdapter:
    """Read-only, same interface as `intelligence.FeatureView`."""

    def __init__(
        self, *, evaluation_time: datetime, values: dict[tuple[str, str], _Served]
    ) -> None:
        self._t = evaluation_time
        self._v = values

    @property
    def evaluation_time(self) -> datetime:
        return self._t

    def feature(
        self, *, feature_id: str, version: str, instrument: str
    ) -> _Served | None:
        return self._v.get((feature_id, version))

    def feature_vector(self, *, instrument: str, vector_schema_version: str) -> None:
        return None


class _MarketViewSlice:
    """Serves a pre-fetched, already verification-filtered window while
    preserving `MarketView.candles()`'s `start`-exclusive, `<=
    evaluation_time` slicing."""

    def __init__(
        self,
        *,
        evaluation_time: datetime,
        five: list[ServedCandle],
        five_t: list[datetime],
        hourly: list[ServedCandle],
        hourly_t: list[datetime],
    ) -> None:
        self._t = evaluation_time
        self._5, self._5t, self._1, self._1t = five, five_t, hourly, hourly_t

    @property
    def evaluation_time(self) -> datetime:
        return self._t

    def candles(
        self, *, instrument: str, timeframe: str, start: datetime
    ) -> tuple[ServedCandle, ...]:
        src, srct = (self._5, self._5t) if timeframe == "5m" else (self._1, self._1t)
        return tuple(
            src[bisect.bisect_right(srct, start) : bisect.bisect_right(srct, self._t)]
        )

    def source_candle_ids(self) -> tuple[CandleId, ...]:
        return ()


def _fail(claim: str, message: str) -> NoReturn:
    raise ProvenanceError(f"[{claim}] {message}")


def canonical_window_digest(candles: list[ServedCandle]) -> str:
    """SHA-256 identity of an ordered candle window.

    Hashes prices as well as ids: `candle_id` embeds `candle_build_version`
    (`marketdata.identity.compute_candle_id`), so ids alone detect a
    *rebuild* but not a vendor *revision* re-ingested under the same build
    version with corrected values.

    Values are taken from the canonical storage form — `Decimal(mantissa)`
    scaled by `-scale`, then `.normalize()` — rather than from
    `Price.as_decimal_string()`, whose own docstring states it is a
    "display/logging helper only ... never the JSON wire format"
    (ADR-0003 rule 5). Normalising also makes the digest value-canonical:
    a harmless scale change (1900.00 stored as 1900.000) does not churn it,
    while any change to an actual price does.
    """
    hasher = hashlib.sha256()
    for candle in candles:
        parts = [candle.candle_id]
        for price in (candle.open, candle.high, candle.low, candle.close):
            parts.append(str(Decimal(price.mantissa).scaleb(-price.scale).normalize()))
        hasher.update(("|".join(parts) + "\n").encode())
    return hasher.hexdigest()


def canonical_fraction_digest(fractions: list[Decimal]) -> str:
    """SHA-256 identity of the measured distance-fraction vector (PR-5d).

    Two canonicalization choices are load-bearing.

    *Raw quotients, never the 8dp diagnostic values.* Hashing quantized
    fractions would create an equivalence class of changes smaller than
    1e-8. That class is empty for XAU/USD — the 1e-4 price quantum over a
    ~1,900 entry moves the fraction by ~5.3e-8, comfortably visible — but
    it becomes non-empty for any instrument priced above `1e-4 * 1e8` =
    10,000, where the minimum representable price change would hash
    identically. Hashing the raw quotient keeps the digest sound
    independently of the instrument's price level.

    *Emission order, frozen.* The sequence is evaluation-instant order.
    Hashing a sorted vector would bind only the multiset, admitting
    permutations that rebind the same values to different candidates.

    Values are normalised per ADR-0003 rule 5, exactly as
    `canonical_window_digest` normalises prices, so a harmless scale
    change does not churn the digest while any change to an actual value
    does.
    """
    hasher = hashlib.sha256()
    for fraction in fractions:
        hasher.update((str(fraction.normalize()) + "\n").encode())
    return hasher.hexdigest()


def assert_provenance(
    five: list[ServedCandle],
    hourly: list[ServedCandle],
    params: Mapping[str, DecimalValue],
) -> None:
    """Every input the published result depends on.

    Faults are accumulated and reported together rather than failing on
    the first, so one run tells the operator everything that drifted.
    """
    faults: list[str] = []

    # E4 — a verified L2/5m region covering the window must exist.
    #
    # Resolved by CONTENT, not by surrogate id: autoincrement ids are
    # reassigned on any rebuild, so asserting one generates near-certain
    # false negatives and trains the operator to bump the constant. The
    # property that matters is the one `market_view._is_verified` itself
    # applies — newest containing row, state `verified`.
    with session_scope() as session:
        row = session.execute(
            select(DataQualityState)
            .where(
                DataQualityState.instrument == INSTRUMENT,
                DataQualityState.layer == "L2",
                DataQualityState.timeframe_or_resolution == "5m",
                DataQualityState.region_start <= REGION_START,
                DataQualityState.region_end >= REGION_END,
            )
            .order_by(DataQualityState.occurred_at.desc())
            .limit(1)
        ).scalar_one_or_none()
    if row is None:
        faults.append(
            f"[E4] no L2/5m integrity region covers "
            f"[{REGION_START:%Y-%m-%d %H:%M}Z, {REGION_END:%Y-%m-%d %H:%M}Z]"
        )
    elif row.new_state != "verified":
        faults.append(
            f"[E4] newest L2/5m region covering the window is "
            f"{row.new_state!r}, not 'verified' (row id={row.id})"
        )

    # G1 — content digests are authoritative; counts are explanatory only.
    for label, served, expected_n, expected_digest in (
        ("5m", five, EXPECTED_5M_CANDLES, EXPECTED_5M_DIGEST),
        ("1h", hourly, EXPECTED_1H_CANDLES, EXPECTED_1H_DIGEST),
    ):
        digest = canonical_window_digest(served)
        if digest == expected_digest:
            continue
        if len(served) == expected_n:
            faults.append(
                f"[G1] {label} digest mismatch. Expected count={expected_n}, "
                f"actual={len(served)}. Coverage identical, CONTENT CHANGED "
                f"(rebuild or vendor revision). "
                f"expected={expected_digest[:16]}… actual={digest[:16]}…"
            )
        else:
            faults.append(
                f"[G1] {label} digest mismatch. Expected count={expected_n}, "
                f"actual={len(served)}. COVERAGE CHANGED. "
                f"expected={expected_digest[:16]}… actual={digest[:16]}…"
            )

    # A3 — schema/feature version pins.
    for label, actual, expected in (
        (
            "FEATURE_VECTOR_SCHEMA_VERSION",
            FEATURE_VECTOR_SCHEMA_VERSION,
            EXPECTED_VECTOR_SCHEMA,
        ),
        (
            "ema_close_1h",
            CURRENT_FEATURE_VERSIONS["ema_close_1h"],
            EXPECTED_EMA_VERSION,
        ),
    ):
        if actual != expected:
            faults.append(f"[A3] {label} = {actual!r}, published used {expected!r}")

    # A3 — component versions (Finding 5). Each sits on the causal surface
    # of the measurement: a bump changes classifications or features and
    # therefore the population. The git SHA is deliberately NOT asserted —
    # it would fail on every unrelated commit while these capture what
    # actually matters. `STRATEGY_VERSION` is likewise not asserted; see
    # the note beside the constants above (audit finding H1).
    for label, actual, expected in (
        (
            "regime engine",
            CURRENT_REGIME_ENGINE_VERSION,
            EXPECTED_REGIME_ENGINE_VERSION,
        ),
        ("regime taxonomy", CURRENT_TAXONOMY_VERSION, EXPECTED_TAXONOMY_VERSION),
        (
            "feature engine",
            CURRENT_FEATURE_ENGINE_VERSION,
            EXPECTED_FEATURE_ENGINE_VERSION,
        ),
    ):
        if actual != expected:
            faults.append(
                f"[A3] {label} version = {actual!r}, published used {expected!r}"
            )

    # A3 — engine feature constants (audit finding H2). These are consumed
    # directly by the feature computations below and are not covered by the
    # TrendPullback parameter sweep. Asserted here as provenance so drift
    # exits 2 naming the constant, rather than surfacing later as an
    # unattributed reproduction mismatch.
    for label, actual_int, expected_int in (
        ("DEFAULT_ATR_PERIOD", DEFAULT_ATR_PERIOD, EXPECTED_DEFAULT_ATR_PERIOD),
        (
            "DEFAULT_ROLLING_LOOKBACK",
            DEFAULT_ROLLING_LOOKBACK,
            EXPECTED_DEFAULT_ROLLING_LOOKBACK,
        ),
        ("DEFAULT_EMA_PERIOD", DEFAULT_EMA_PERIOD, EXPECTED_DEFAULT_EMA_PERIOD),
        (
            "EMA_BURN_IN_MULTIPLE",
            EMA_BURN_IN_MULTIPLE,
            EXPECTED_EMA_BURN_IN_MULTIPLE,
        ),
    ):
        if actual_int != expected_int:
            faults.append(
                f"[A3] engine constant {label} = {actual_int}, published used "
                f"{expected_int}. Feature computation has changed; the "
                f"published population is not comparable."
            )

    # A3 — every parameter VALUE, not merely the key set (Finding 4).
    # Expected values are read from `PARAMETER_SPECS[i].default` (the
    # docs/14 §11 defaults) rather than duplicated here, which keeps the
    # assertion maintenance-free and additionally asserts that the
    # registry and the code agree.
    declared = {spec.parameter_id for spec in tp.PARAMETER_SPECS}
    if set(params) != declared:
        faults.append(
            f"[A3] resolved parameter set differs from PARAMETER_SPECS: "
            f"{set(params) ^ declared}"
        )
    else:
        for spec in tp.PARAMETER_SPECS:
            resolved = params[spec.parameter_id].to_decimal()
            expected_value = Decimal(spec.default)
            if resolved != expected_value:
                faults.append(
                    f"[A3] parameter {spec.parameter_id} ({spec.display_alias}) "
                    f"resolved to {resolved}, PARAMETER_SPECS declares "
                    f"{expected_value}"
                )

    if faults:
        raise ProvenanceError("\n  ".join(faults))


def reported_region_row_id() -> int | None:
    """The covering region row's id, for operator visibility only. Never
    asserted — see `assert_provenance`'s E4 note on surrogate keys."""
    with session_scope() as session:
        row = session.execute(
            select(DataQualityState)
            .where(
                DataQualityState.instrument == INSTRUMENT,
                DataQualityState.layer == "L2",
                DataQualityState.timeframe_or_resolution == "5m",
                DataQualityState.region_start <= REGION_START,
                DataQualityState.region_end >= REGION_END,
            )
            .order_by(DataQualityState.occurred_at.desc())
            .limit(1)
        ).scalar_one_or_none()
    return int(row.id) if row is not None else None


def _git_sha() -> str:
    return subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[2],
    ).stdout.strip()


def _pctl(values: list[Decimal], q: float) -> Decimal:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def main() -> int:
    sha = _git_sha()
    bootstrap_trend_pullback_parameters()
    params = resolve_trend_pullback_parameters()
    strategy = TrendPullbackStrategy()

    base = MarketView(evaluation_time=REGION_END)
    five = list(
        base.candles(
            instrument=INSTRUMENT,
            timeframe="5m",
            start=REGION_START - timedelta(minutes=5),
        )
    )
    hourly = list(
        base.candles(
            instrument=INSTRUMENT,
            timeframe="1h",
            start=REGION_START - timedelta(days=_HOURLY_PREFETCH_DAYS),
        )
    )

    try:
        assert_provenance(five, hourly, params)
    except ProvenanceError as exc:
        print("PROVENANCE CHECK FAILED — measurement not attempted.")
        print(f"  {exc}")
        print(
            "\nThe environment differs from the one the published §20 result "
            "was measured against, so any number produced here would not be "
            "comparable. Reconcile the environment or re-baseline the "
            "constants at the top of this script with a recorded reason."
        )
        return 2

    five_t = [c.close_time for c in five]
    hourly_t = [c.close_time for c in hourly]

    engine = RegimeEngine()
    previous = None
    evaluated = usable = excluded_window = excluded_features = 0
    no_trade: dict[str, int] = {}
    fractions: list[Decimal] = []
    directions: list[str] = []

    for idx, ev in enumerate(five_t):
        if not (REGION_START < ev <= REGION_END):
            continue
        evaluated += 1
        window = five[max(0, idx - N_PRIMARY + 1) : idx + 1]
        if len(window) < N_PRIMARY or (
            window[-1].close_time - window[0].close_time
            != timedelta(minutes=5 * (N_PRIMARY - 1))
        ):
            excluded_window += 1
            continue
        j = bisect.bisect_right(hourly_t, ev)
        if j < N_HOURLY:
            excluded_features += 1
            continue
        hourly_window = hourly[j - N_HOURLY : j]

        computed = {
            "close_price": fx.close_price(window),
            "atr": fx.average_true_range(window, period=DEFAULT_ATR_PERIOD),
            "true_range": fx.true_range(window),
            "rolling_range": fx.rolling_range(
                window, lookback=DEFAULT_ROLLING_LOOKBACK
            ),
            "rolling_data_availability": fx.rolling_data_availability(
                window, lookback=DEFAULT_ROLLING_LOOKBACK
            ),
            "ema_close_1h": fx.ema_close(
                hourly_window,
                period=DEFAULT_EMA_PERIOD,
                burn_in_multiple=EMA_BURN_IN_MULTIPLE,
            ),
        }
        if any(v.status != "OK" for v in computed.values()):
            excluded_features += 1
            continue
        usable += 1

        vector = FeatureVector(
            instrument=INSTRUMENT,
            evaluation_time=ev,
            vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
            entries=tuple(
                FeatureValueEntry(
                    feature_id=FeatureId(k),
                    definition_version=CURRENT_FEATURE_VERSIONS[k],
                    value=v.value,
                    status=cast("FeatureStatus", v.status),
                )
                for k, v in computed.items()
            ),
            source_candle_ids=(CandleId(window[-1].candle_id),),
            dataset_versions="rsk08-conformance-report",
        )
        record = engine.classify(feature_vector=vector, previous_regime_record=previous)
        previous = record

        feature_values = {
            (k, CURRENT_FEATURE_VERSIONS[k]): _Served(
                entry=FeatureValueEntry(
                    feature_id=FeatureId(k),
                    definition_version=CURRENT_FEATURE_VERSIONS[k],
                    value=v.value,
                    status=cast("FeatureStatus", v.status),
                ),
                source_candle_ids=(window[-1].candle_id,),
                engine_version=CURRENT_FEATURE_ENGINE_VERSION,
                evaluation_time=ev,
            )
            for k, v in computed.items()
        }
        context = StrategyContext(
            instrument=INSTRUMENT,
            evaluation_time=ev,
            market_view=_MarketViewSlice(
                evaluation_time=ev,
                five=five,
                five_t=five_t,
                hourly=hourly,
                hourly_t=hourly_t,
            ),
            feature_view=_FeatureViewAdapter(evaluation_time=ev, values=feature_values),
            regime_record=record,
            config_version="docs14-s11-defaults",
            parameters=params,
        )
        output = strategy.evaluate(context)
        if isinstance(output, NoTrade):
            code = output.reason_codes[0] if output.reason_codes else "?"
            no_trade[code] = no_trade.get(code, 0) + 1
            continue
        assert isinstance(output, SetupCandidate)
        entry = output.entry_price.to_decimal()
        stop = output.stop_price.to_decimal()
        fractions.append(stop_distance(entry_price=entry, stop_price=stop) / entry)
        directions.append(output.direction)

    below = [f for f in fractions if f < RSK_08]
    above = [f for f in fractions if f > RSK_09]
    conformant = not below and not above and bool(fractions)

    # Finding 1 — reproduction is a separate question from conformance.
    reproduction_faults: list[str] = []
    if usable != EXPECTED_USABLE:
        reproduction_faults.append(
            f"usable instants = {usable}, published {EXPECTED_USABLE}"
        )
    if len(fractions) != EXPECTED_CANDIDATES:
        reproduction_faults.append(
            f"candidates = {len(fractions)}, published {EXPECTED_CANDIDATES}"
        )
    if directions.count("long") != EXPECTED_LONG:
        reproduction_faults.append(
            f"long = {directions.count('long')}, published {EXPECTED_LONG}"
        )
    if directions.count("short") != EXPECTED_SHORT:
        reproduction_faults.append(
            f"short = {directions.count('short')}, published {EXPECTED_SHORT}"
        )
    # PR-5d — the measured vector is content-addressed. The digest is the
    # assertion; the order statistics below are explanatory only.
    observed_fraction_digest = canonical_fraction_digest(fractions)
    if fractions and observed_fraction_digest != EXPECTED_FRACTION_DIGEST:
        # Quantized with the same `_pctl` the report prints, so a
        # diagnostic and the displayed value can never disagree.
        statistics = (
            ("min", min(fractions).quantize(_FRACTION_QUANTUM), EXPECTED_MIN_FRACTION),
            (
                "median",
                _pctl(fractions, 0.5).quantize(_FRACTION_QUANTUM),
                EXPECTED_MEDIAN_FRACTION,
            ),
            ("max", max(fractions).quantize(_FRACTION_QUANTUM), EXPECTED_MAX_FRACTION),
        )
        drift = ", ".join(
            f"{label} {observed}/{published}"
            for label, observed, published in statistics
        )
        interior = all(observed == published for _, observed, published in statistics)
        hint = (
            " — order statistics all unchanged, so the change is interior "
            "to the distribution"
            if interior
            else ""
        )
        reproduction_faults.append(
            f"distance-fraction digest mismatch{hint}. "
            f"expected={EXPECTED_FRACTION_DIGEST[:16]}… "
            f"actual={observed_fraction_digest[:16]}…; "
            f"observed/published {drift}"
        )
    if no_trade != EXPECTED_NO_TRADE:
        differing = sorted(set(no_trade) | set(EXPECTED_NO_TRADE))
        detail = ", ".join(
            f"{code}: {no_trade.get(code, 0)}/{EXPECTED_NO_TRADE.get(code, 0)}"
            for code in differing
            if no_trade.get(code, 0) != EXPECTED_NO_TRADE.get(code, 0)
        )
        reproduction_faults.append(f"NoTrade histogram (observed/published) {detail}")

    print("=" * 70)
    print("DOC-14 §20 — STOP-DISTANCE CONFORMANCE (RSK-08 / RSK-09)")
    print("=" * 70)
    region_row_id = reported_region_row_id()
    print("\nPROVENANCE")
    print(f"  git SHA                : {sha}")
    print(
        f"  window                 : {REGION_START:%Y-%m-%d %H:%M}Z -> "
        f"{REGION_END:%Y-%m-%d %H:%M}Z"
    )
    print(f"  verified-region row    : id={region_row_id} (5m, verified)")
    print(f"  5m window digest       : {canonical_window_digest(five)}")
    print(f"  1h window digest       : {canonical_window_digest(hourly)}")
    print(f"  candles served (5m/1h) : {len(five)} / {len(hourly)}")
    print(f"  vector schema          : {FEATURE_VECTOR_SCHEMA_VERSION}")
    print(f"  ema_close_1h           : {CURRENT_FEATURE_VERSIONS['ema_close_1h']}")
    print(f"  atr                    : {CURRENT_FEATURE_VERSIONS['atr']}")
    print(f"  regime engine          : {CURRENT_REGIME_ENGINE_VERSION}")
    print(f"  feature engine         : {CURRENT_FEATURE_ENGINE_VERSION}")
    print("  parameters             : docs/14 §11 defaults")
    for spec in tp.PARAMETER_SPECS:
        print(
            f"      {spec.display_alias:<18} = "
            f"{params[spec.parameter_id].to_decimal()}"
        )

    print("\nPOPULATION")
    print(f"  instants evaluated     : {evaluated}")
    print(f"  usable                 : {usable}")
    print(f"  excluded (5m window)   : {excluded_window}")
    print(f"  excluded (features)    : {excluded_features}")
    print(f"  candidates emitted     : {len(fractions)}")
    print(
        f"  long / short           : {directions.count('long')} / "
        f"{directions.count('short')}"
    )
    if no_trade:
        print("  NoTrade by first rule  :")
        for code, count in sorted(no_trade.items(), key=lambda kv: -kv[1]):
            print(f"      {code:<8} {count}")

    print("\nCONFORMANCE")
    if fractions:
        print(
            f"  min distance_fraction  : {min(fractions):.8f} "
            f"({float(min(fractions)) * 10000:.3f} bp)"
        )
        print(f"  median                 : {_pctl(fractions, 0.5):.8f}")
        print(f"  max                    : {max(fractions):.8f}")
        # Printed unconditionally so the constant can be regenerated from
        # a reviewed run without editing the script to reveal it.
        print(f"  fraction digest        : {observed_fraction_digest}")
    print(f"  RSK-08 violations      : {len(below)} " f"(threshold {RSK_08}, strict <)")
    print(f"  RSK-09 violations      : {len(above)} " f"(threshold {RSK_09}, strict >)")
    print(f"  conformance            : {'PASS' if conformant else 'FAIL'}")
    if not fractions:
        print("  (no candidates emitted — conformance is not evaluable)")

    print("\nREPRODUCTION")
    if reproduction_faults:
        print("  MISMATCH — this run does not reproduce the published result:")
        for fault in reproduction_faults:
            print(f"      {fault}")
        print(
            "\n  Conformance may still read PASS above; that is not sufficient. "
            "A different population containing zero violations is a different "
            "measurement, not a reproduction of the published one."
        )
    else:
        print(
            "  matches published measurement (population, long/short split, "
            "full distance-fraction vector by digest, NoTrade histogram)"
        )

    result_label: str
    exit_code: int
    if reproduction_faults:
        result_label, exit_code = "FAIL — NOT REPRODUCED", 3
    elif not conformant:
        result_label, exit_code = "FAIL — VIOLATIONS FOUND", 1
    else:
        result_label, exit_code = "PASS", 0
    print(f"\n  RESULT                 : {result_label}")
    print("=" * 70)
    return exit_code


if __name__ == "__main__":
    # F-1: map an unexpected abort to its own code so it can never be
    # read as "reproduced, but violations found" (exit 1). `SystemExit`
    # and `KeyboardInterrupt` derive from `BaseException`, not
    # `Exception`, so both still propagate untouched.
    try:
        _exit_code = main()
    except Exception:
        traceback.print_exc()
        print(
            "\n  RESULT                 : ERROR — aborted before reaching a "
            "verdict (no measurement was produced)"
        )
        print("=" * 70)
        raise SystemExit(4) from None
    raise SystemExit(_exit_code)
