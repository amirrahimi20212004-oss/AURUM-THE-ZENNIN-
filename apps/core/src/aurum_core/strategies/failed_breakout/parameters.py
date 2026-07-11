"""Failed Breakout's own `FP-12xx` parameter catalogue (DOC-24 §11).

Pure, declarative data — no `aurum_core.registry` import here, same
convention `strategies.trend_pullback.parameters` established: a
strategy never reads a registry parameter directly, only through
`StrategyContext.parameters`. `pipeline.strategy_bootstrap` (allowed to
import both `registry` and `strategies`) registers these specs into
`registry.parameters` and resolves them into the
`Mapping[str, DecimalValue]` a `StrategyContext` carries.

Every default/range below is copied verbatim from DOC-24 §11 — nothing
here is invented; where DOC-24 itself leaves a value unresolved
(`atr_floor`, OD-2), the default recorded here is the same honest,
structurally-present-but-never-filtering placeholder DOC-14's
`atr_floor` already established (`parameters.py`'s own docstring there).

`atr_period` is deliberately **not** registered as its own
`registry.parameters` row here, for the identical reason
`strategies.trend_pullback.parameters` gives for omitting it: it is
already exactly `intelligence.engine`'s `ATR_PERIOD_PARAMETER_ID`
(`FP-0002`, default 14) — the same value DOC-24 §11 specifies. This
strategy declares that dependency through `required_features` (`atr:v1`)
rather than through its own parameter mapping, so the two can never
silently drift apart.
"""

from dataclasses import dataclass

from aurum_contracts import DecimalValue


@dataclass(frozen=True, slots=True)
class ParameterSpec:
    parameter_id: str
    display_alias: str
    description: str
    unit: str
    default: str
    allowed_min: str
    allowed_max: str


K_ID = "FP-1201"
LEVEL_LOOKBACK_ID = "FP-1202"
MIN_SWEEP_ATR_ID = "FP-1203"
MAX_SWEEP_ATR_ID = "FP-1204"
SWEEP_TIMEOUT_ID = "FP-1205"
RETEST_WINDOW_ID = "FP-1206"
RETEST_PROXIMITY_ATR_ID = "FP-1207"
ATR_FLOOR_ID = "FP-1208"
ENTRY_BUFFER_ATR_ID = "FP-1209"
STOP_BUFFER_ATR_ID = "FP-1210"
TARGET_R_ID = "FP-1211"
MIN_RR_ID = "FP-1212"
TRIGGER_EXPIRY_ID = "FP-1213"
MAX_ATTEMPTS_PER_LEVEL_ID = "FP-1214"

ATR_PERIOD_FOR_LEVEL_QUALIFICATION = 14
"""DOC-24 §11's `atr_period` default — duplicated here as a plain `int`
constant (not a registered `registry.parameters` row, see above) purely
so `rules.py`'s sweep/retest distance checks use the *same* period the
Feature Engine's real-time `atr` feature is bound to. Must stay equal to
`14` for the historical checks and C-05's real-time check to measure the
same quantity — the identical structural duplication DOC-14's own
`ATR_PERIOD_FOR_LEG_QUALIFICATION` documents, forced by the
`strategies -> intelligence` import boundary."""

PARAMETER_VERSION = "v1"
"""One initial version for the whole DOC-24 §11 set — mirrors
DOC-14's `PARAMETER_VERSION` convention exactly."""

PARAMETER_SPECS: tuple[ParameterSpec, ...] = (
    ParameterSpec(
        parameter_id=K_ID,
        display_alias="k",
        description="Swing-point confirmation lag (DOC-24 §5.1 D-03, reusing DOC-14 §5.1's definition).",
        unit="candles (5m)",
        default="3",
        allowed_min="2",
        allowed_max="5",
    ),
    ParameterSpec(
        parameter_id=LEVEL_LOOKBACK_ID,
        display_alias="level_lookback",
        description="How far back (DOC-24 §5.1 D-03) to search for a prior confirmed swing level.",
        unit="candles (5m)",
        default="96",
        allowed_min="48",
        allowed_max="288",
    ),
    ParameterSpec(
        parameter_id=MIN_SWEEP_ATR_ID,
        display_alias="min_sweep_atr",
        description="Minimum sweep excursion beyond the level (DOC-24 §5.3 SW-02), in multiples of ATR.",
        unit="x ATR",
        default="0.15",
        allowed_min="0.05",
        allowed_max="0.40",
    ),
    ParameterSpec(
        parameter_id=MAX_SWEEP_ATR_ID,
        display_alias="max_sweep_atr",
        description="Maximum sweep excursion beyond the level (DOC-24 §5.3 SW-03); beyond this it is a genuine breakout, not a failed one.",
        unit="x ATR",
        default="1.5",
        allowed_min="0.8",
        allowed_max="3.0",
    ),
    ParameterSpec(
        parameter_id=SWEEP_TIMEOUT_ID,
        display_alias="sweep_timeout",
        description="Candles after the sweep begins before it is accepted rather than rejected (DOC-24 §5.3 SW-04).",
        unit="candles (5m)",
        default="6",
        allowed_min="3",
        allowed_max="12",
    ),
    ParameterSpec(
        parameter_id=RETEST_WINDOW_ID,
        display_alias="retest_window",
        description="Candles after the rejection candle within which a qualifying retest must occur (DOC-24 §5.5 RT-01).",
        unit="candles (5m)",
        default="12",
        allowed_min="6",
        allowed_max="24",
    ),
    ParameterSpec(
        parameter_id=RETEST_PROXIMITY_ATR_ID,
        display_alias="retest_proximity_atr",
        description="How close price must return to the level to count as a retest (DOC-24 §5.5 RT-01), in multiples of ATR.",
        unit="x ATR",
        default="0.20",
        allowed_min="0.05",
        allowed_max="0.50",
    ),
    ParameterSpec(
        parameter_id=ATR_FLOOR_ID,
        display_alias="atr_floor",
        description=(
            "Minimum ATR required at trigger (DOC-24 §7 C-05). Unit is unresolved "
            "(OD-2, DOC-24 §15, still open, identical open item to DOC-14 OD-3) — 0 "
            "is the honest 'structurally present, never filtering' placeholder, not "
            "a researched threshold."
        ),
        unit="price (unresolved, OD-2)",
        default="0",
        allowed_min="0",
        allowed_max="0",
    ),
    ParameterSpec(
        parameter_id=ENTRY_BUFFER_ATR_ID,
        display_alias="entry_buffer_atr",
        description="Entry buffer beyond the trigger candle's close, in the trade direction (DOC-24 §9 E-01).",
        unit="x ATR",
        default="0.10",
        allowed_min="0.0",
        allowed_max="0.25",
    ),
    ParameterSpec(
        parameter_id=STOP_BUFFER_ATR_ID,
        display_alias="stop_buffer_atr",
        description="Stop-loss buffer beyond the sweep extreme X (DOC-24 §9 S-01).",
        unit="x ATR",
        default="0.15",
        allowed_min="0.05",
        allowed_max="0.40",
    ),
    ParameterSpec(
        parameter_id=TARGET_R_ID,
        display_alias="target_r",
        description="Target distance as a multiple of planned risk (DOC-24 §9 T-01); floor is min_rr.",
        unit="R multiple",
        default="1.5",
        allowed_min="1.0",
        allowed_max="2.5",
    ),
    ParameterSpec(
        parameter_id=MIN_RR_ID,
        display_alias="min_rr",
        description="System-floor minimum reward:risk (DOC-24 §11 PD-12) — fixed, not a research variable.",
        unit="R multiple",
        default="1.5",
        allowed_min="1.5",
        allowed_max="1.5",
    ),
    ParameterSpec(
        parameter_id=TRIGGER_EXPIRY_ID,
        display_alias="trigger_expiry",
        description="Candles after the retest candle before the setup expires unfilled (DOC-24 §8 I-05).",
        unit="candles (5m)",
        default="6",
        allowed_min="3",
        allowed_max="12",
    ),
    ParameterSpec(
        parameter_id=MAX_ATTEMPTS_PER_LEVEL_ID,
        display_alias="max_attempts_per_level",
        description="Maximum distinct sweep cycles against the same underlying level value (DOC-24 §5.6 ATT-01).",
        unit="count",
        default="2",
        allowed_min="1",
        allowed_max="3",
    ),
)


def default_parameter_values() -> dict[str, DecimalValue]:
    """DOC-24 §11's own default vector, as `DecimalValue`s — the
    fallback `pipeline.strategy_bootstrap` registers as parameter
    version `v1` and resolves for any coordinator that has not been
    configured with a different research parameter set."""
    return {
        spec.parameter_id: DecimalValue.from_str(spec.default)
        for spec in PARAMETER_SPECS
    }
