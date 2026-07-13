"""Opening Drive's own `FP-13xx` parameter catalogue (DOC-25 §11).

Pure, declarative data — no `aurum_core.registry` import here, the
identical convention `strategies.trend_pullback.parameters` and
`strategies.failed_breakout.parameters` both establish: a strategy never
reads a registry parameter directly, only through `StrategyContext.
parameters`. `pipeline.strategy_bootstrap` (allowed to import both
`registry` and `strategies`) registers these specs into
`registry.parameters` and resolves them into the
`Mapping[str, DecimalValue]` a `StrategyContext` carries.

Every default/range below is copied verbatim from DOC-25 §11 — nothing
here is invented; where DOC-25 itself leaves a value unresolved
(`atr_floor`, OD-2), the default recorded here is the same honest,
structurally-present-but-never-filtering placeholder DOC-14/DOC-24's own
`atr_floor` already established.

`atr_period` is deliberately **not** registered as its own
`registry.parameters` row here, for the identical reason
`strategies.trend_pullback.parameters`/`strategies.failed_breakout.
parameters` give for omitting it: it is already exactly `intelligence.
engine`'s `ATR_PERIOD_PARAMETER_ID` (`FP-0002`, default 14) — the same
value DOC-25 §11 specifies. This strategy declares that dependency
through `required_features` (`atr:v1`) rather than through its own
parameter mapping, so the two can never silently drift apart.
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


OPENING_WINDOW_CANDLES_ID = "FP-1301"
MIN_DRIVE_ATR_ID = "FP-1302"
TRIGGER_WINDOW_ID = "FP-1303"
ATR_FLOOR_ID = "FP-1304"
ENTRY_BUFFER_ATR_ID = "FP-1305"
STOP_BUFFER_ATR_ID = "FP-1306"
TARGET_R_ID = "FP-1307"
MIN_RR_ID = "FP-1308"

ATR_PERIOD_FOR_DRIVE_QUALIFICATION = 14
"""DOC-25 §11's `atr_period` default — duplicated here as a plain `int`
constant (not a registered `registry.parameters` row, see above) purely
so `rules.py`'s drive-size/trigger checks use the *same* period the
Feature Engine's real-time `atr` feature is bound to. Must stay equal to
`14` for the historical checks and C-05's real-time check to measure the
same quantity — the identical structural duplication DOC-14's
`ATR_PERIOD_FOR_LEG_QUALIFICATION` and DOC-24's
`ATR_PERIOD_FOR_LEVEL_QUALIFICATION` document, forced by the
`strategies -> intelligence` import boundary."""

PARAMETER_VERSION = "v1"
"""One initial version for the whole DOC-25 §11 set — mirrors
DOC-14/DOC-24's `PARAMETER_VERSION` convention exactly."""

PARAMETER_SPECS: tuple[ParameterSpec, ...] = (
    ParameterSpec(
        parameter_id=OPENING_WINDOW_CANDLES_ID,
        display_alias="opening_window_candles",
        description="How many 5m candles after a session opens define the opening window (DOC-25 §5.1 OW-02).",
        unit="candles (5m)",
        default="3",
        allowed_min="2",
        allowed_max="6",
    ),
    ParameterSpec(
        parameter_id=MIN_DRIVE_ATR_ID,
        display_alias="min_drive_atr",
        description="Minimum net directional move across the opening window (DOC-25 §5.3 OR-03), in multiples of ATR.",
        unit="x ATR",
        default="0.15",
        allowed_min="0.05",
        allowed_max="0.40",
    ),
    ParameterSpec(
        parameter_id=TRIGGER_WINDOW_ID,
        display_alias="trigger_window",
        description="Candles after the opening window closes within which the continuation trigger must fire (DOC-25 §5.4 TR-01).",
        unit="candles (5m)",
        default="6",
        allowed_min="3",
        allowed_max="12",
    ),
    ParameterSpec(
        parameter_id=ATR_FLOOR_ID,
        display_alias="atr_floor",
        description=(
            "Minimum ATR required at trigger (DOC-25 §7 C-05). Unit is unresolved "
            "(OD-2, DOC-25 §15, identical open item to DOC-14 OD-3 / DOC-24 OD-2) — "
            "0 is the honest 'structurally present, never filtering' placeholder, "
            "not a researched threshold."
        ),
        unit="price (unresolved, OD-2)",
        default="0",
        allowed_min="0",
        allowed_max="0",
    ),
    ParameterSpec(
        parameter_id=ENTRY_BUFFER_ATR_ID,
        display_alias="entry_buffer_atr",
        description="Entry buffer beyond the trigger candle's close, in the trade direction (DOC-25 §9 E-01).",
        unit="x ATR",
        default="0.10",
        allowed_min="0.0",
        allowed_max="0.25",
    ),
    ParameterSpec(
        parameter_id=STOP_BUFFER_ATR_ID,
        display_alias="stop_buffer_atr",
        description="Stop-loss buffer beyond the opening range's opposite extreme (DOC-25 §9 S-01).",
        unit="x ATR",
        default="0.15",
        allowed_min="0.05",
        allowed_max="0.40",
    ),
    ParameterSpec(
        parameter_id=TARGET_R_ID,
        display_alias="target_r",
        description="Target distance as a multiple of planned risk (DOC-25 §9 T-01); floor is min_rr.",
        unit="R multiple",
        default="1.5",
        allowed_min="1.0",
        allowed_max="2.5",
    ),
    ParameterSpec(
        parameter_id=MIN_RR_ID,
        display_alias="min_rr",
        description="System-floor minimum reward:risk (DOC-25 §11 PD-12) — fixed, not a research variable.",
        unit="R multiple",
        default="1.5",
        allowed_min="1.5",
        allowed_max="1.5",
    ),
)


def default_parameter_values() -> dict[str, DecimalValue]:
    """DOC-25 §11's own default vector, as `DecimalValue`s — the
    fallback `pipeline.strategy_bootstrap` registers as parameter
    version `v1` and resolves for any coordinator that has not been
    configured with a different research parameter set."""
    return {
        spec.parameter_id: DecimalValue.from_str(spec.default)
        for spec in PARAMETER_SPECS
    }
