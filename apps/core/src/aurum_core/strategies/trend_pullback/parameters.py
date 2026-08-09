"""Trend Pullback's own `FP-xx` parameter catalogue (DOC-14 §11).

Pure, declarative data — no `aurum_core.registry` import here. Per
`strategies.framework.context.StrategyContext`'s own docstring ("a
strategy never reads a registry parameter directly, only through this
already-resolved mapping"), `strategies/trend_pullback` never touches
the registry itself; `TrendPullbackStrategy.evaluate()` only ever reads
`context.parameters`. Something *outside* `strategies` (this milestone:
`pipeline.strategy_bootstrap`, which is allowed to import both
`registry` and `strategies`) is responsible for registering these specs
into `registry.parameters` and resolving them into the
`Mapping[str, DecimalValue]` a `StrategyContext` carries. This module is
only the specification of what those 14 parameters *are* — the single
source of truth both that bootstrap code and this strategy's own logic
read from, so the two can never silently drift apart.

Every default/range below is copied verbatim from DOC-14 §11 — nothing
here is invented; where DOC-14 itself leaves a value unresolved
(`atr_floor`, OD-3), the default recorded here is the same honest,
structurally-present-but-never-filtering placeholder documented in
`strategy.py`.

`atr_period` and `ema_period` are deliberately **not** registered as
their own `registry.parameters` rows here: they are already exactly
`intelligence.engine`'s `ATR_PERIOD_PARAMETER_ID` (`FP-0002`, default
14) and `EMA_PERIOD_PARAMETER_ID` (`FP-0003`, default 50) — the same
values DOC-14 §11 specifies. Duplicating them as separate strategy
parameters would let the strategy's assumed period drift from the
Feature Engine's actual computation with no structural guarantee they
match. Instead, the strategy declares its dependency on those exact
values through `required_features` (`atr:v1`, `ema_close_1h:v2` — each
version string *is* the period pin) rather than through its own
parameter mapping.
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


K_ID = "FP-1101"
LEG_LOOKBACK_ID = "FP-1102"
LEG_MIN_ATR_ID = "FP-1103"
R_MIN_ID = "FP-1104"
R_MAX_ID = "FP-1105"
INVAL_RATIO_ID = "FP-1106"
ATR_FLOOR_ID = "FP-1107"
ENTRY_BUFFER_ATR_ID = "FP-1108"
STOP_BUFFER_ATR_ID = "FP-1109"
TARGET_R_ID = "FP-1110"
MIN_RR_ID = "FP-1111"
TRIGGER_EXPIRY_ID = "FP-1112"

ATR_PERIOD_FOR_LEG_QUALIFICATION = 14
"""DOC-14 §11's `atr_period` default — duplicated here as a plain `int`
constant (not a registered `registry.parameters` row, see above) purely
so `rules.identify_impulse_leg`'s internal L-02 historical-ATR helper
uses the *same* period the Feature Engine's real-time `atr` feature
(`intelligence.engine.DEFAULT_ATR_PERIOD`) is bound to. Both constants
must stay equal to `14` (DOC-14 §11) for L-02's historical check and
C-05's real-time check to be measuring the same quantity; this is a
structural duplication forced by the `strategies -> intelligence`
import boundary, not two independent values that could silently drift
from different sources."""

PARAMETER_VERSION = "v1"
"""Every DOC-14 §11 parameter shares one initial version — a single
research-config vector, not independently versioned per-parameter, since
DOC-14 itself presents them as one coherent set (§15's open decisions
span several of them jointly, e.g. r_min/r_max/inval_ratio's ordering
constraint)."""

PARAMETER_SPECS: tuple[ParameterSpec, ...] = (
    ParameterSpec(
        parameter_id=K_ID,
        display_alias="k",
        description="Swing-point confirmation lag (DOC-14 §5.1): candles on each side required to confirm a swing.",
        unit="candles (5m)",
        default="3",
        allowed_min="2",
        allowed_max="5",
    ),
    ParameterSpec(
        parameter_id=LEG_LOOKBACK_ID,
        display_alias="leg_lookback",
        description="How far back (DOC-14 §5.2) to search for the impulse leg's swing high B.",
        unit="candles (5m)",
        default="96",
        allowed_min="48",
        allowed_max="288",
    ),
    ParameterSpec(
        parameter_id=LEG_MIN_ATR_ID,
        display_alias="leg_min_atr",
        description="Minimum impulse-leg size (DOC-14 §5.2 L-02), expressed in multiples of ATR at B's close.",
        unit="x ATR",
        default="3.0",
        allowed_min="1.5",
        allowed_max="6.0",
    ),
    ParameterSpec(
        parameter_id=R_MIN_ID,
        display_alias="r_min",
        description="Minimum pullback depth ratio (DOC-14 §6/§7 C-03) required before PULLBACK_ACTIVE.",
        unit="ratio",
        default="0.33",
        allowed_min="0.20",
        allowed_max="0.50",
    ),
    ParameterSpec(
        parameter_id=R_MAX_ID,
        display_alias="r_max",
        description="Maximum pullback depth ratio (DOC-14 §6/§7 C-03); must exceed r_min.",
        unit="ratio",
        default="0.66",
        allowed_min="0.50",
        allowed_max="0.80",
    ),
    ParameterSpec(
        parameter_id=INVAL_RATIO_ID,
        display_alias="inval_ratio",
        description="Pullback depth ratio (DOC-14 §8 I-01) beyond which the leg is invalidated; must exceed r_max.",
        unit="ratio",
        default="0.85",
        allowed_min="0.75",
        allowed_max="1.00",
    ),
    ParameterSpec(
        parameter_id=ATR_FLOOR_ID,
        display_alias="atr_floor",
        description=(
            "Minimum ATR required at trigger (DOC-14 §7 C-05). Unit is unresolved "
            "(OD-3, DOC-14 §15, still open) — 0 is the honest 'structurally present, "
            "never filtering' placeholder (the same pattern as B-06's regime "
            "engine/AlwaysVetoRiskEvaluator), not a researched threshold."
        ),
        unit="price (unresolved, OD-3)",
        default="0",
        allowed_min="0",
        allowed_max="0",
    ),
    ParameterSpec(
        parameter_id=ENTRY_BUFFER_ATR_ID,
        display_alias="entry_buffer_atr",
        description="Stop-entry trigger buffer above the deepest-pullback candle's high (DOC-14 §9 E-01).",
        unit="x ATR",
        default="0.10",
        allowed_min="0.0",
        allowed_max="0.25",
    ),
    ParameterSpec(
        parameter_id=STOP_BUFFER_ATR_ID,
        display_alias="stop_buffer_atr",
        description="Stop-loss buffer below the deepest-pullback low (DOC-14 §9 S-01).",
        unit="x ATR",
        default="0.25",
        allowed_min="0.10",
        allowed_max="0.50",
    ),
    ParameterSpec(
        parameter_id=TARGET_R_ID,
        display_alias="target_r",
        description="Target distance as a multiple of planned risk (DOC-14 §9 T-01); floor is min_rr.",
        unit="R multiple",
        default="2.0",
        allowed_min="1.5",
        allowed_max="3.0",
    ),
    ParameterSpec(
        parameter_id=MIN_RR_ID,
        display_alias="min_rr",
        description="System-floor minimum reward:risk (DOC-14 §11 PD-12) — fixed, not a research variable.",
        unit="R multiple",
        default="1.5",
        allowed_min="1.5",
        allowed_max="1.5",
    ),
    ParameterSpec(
        parameter_id=TRIGGER_EXPIRY_ID,
        display_alias="trigger_expiry",
        description="Candles after TRIGGER_ARMED before the setup expires unfilled (DOC-14 §8 I-05).",
        unit="candles (5m)",
        default="6",
        allowed_min="3",
        allowed_max="12",
    ),
)


def default_parameter_values() -> dict[str, DecimalValue]:
    """DOC-14 §11's own default vector, as `DecimalValue`s — the
    fallback `pipeline.strategy_bootstrap` registers as parameter
    version `v1` and resolves for any coordinator that has not been
    configured with a different research parameter set."""
    return {
        spec.parameter_id: DecimalValue.from_str(spec.default)
        for spec in PARAMETER_SPECS
    }
