"""Research plans: how each implemented catalogue entry is explored.

Sequential design (directive §19), never a full factorial:

* **Stage 1 (entry grid)**: the generator's small coarse grid, each
  variant with the plan's default exit. Every variant is a counted trial.
* **Stage 2 (exit grid)**: only for the best stage-1 variant that cleared
  the development rules — the directive's exit variations (time exits,
  session close, R targets, trailing). Also counted.
* **Validation**: exactly one pre-selected candidate per (strategy,
  instrument), evaluated once on the validation window.

Exit grids are expressed in minutes and converted to bars per dataset,
so the same plan works on 1m and 5m data. A minute horizon shorter than
one bar is dropped, not rounded up into a different experiment.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Any

from aurum_core.strategy_lab.registry.catalog import CATALOG_BY_ID
from aurum_core.strategy_lab.strategies import GENERATORS

MAX_STAGE1_VARIANTS = 12
"""Upper bound on stage-1 variants per (strategy, instrument). UNVALIDATED."""


@dataclass(frozen=True, slots=True)
class ExitSpec:
    target_r: float | None = None
    hold_minutes: int | None = None
    session_close: str | None = None
    trailing_atr: float | None = None
    signal_exit: bool = False
    partial_r: float | None = None
    partial_fraction: float = 0.0

    def to_policy(self, timeframe_seconds: int) -> dict[str, Any] | None:
        hold_bars = None
        if self.hold_minutes is not None:
            bars = (self.hold_minutes * 60) // timeframe_seconds
            if bars < 1 or (self.hold_minutes * 60) % timeframe_seconds:
                return None
            hold_bars = int(bars)
        return {
            "target_r": self.target_r,
            "max_hold_bars": hold_bars,
            "session_close": self.session_close,
            "trailing": "atr" if self.trailing_atr else "none",
            "trailing_atr_multiple": self.trailing_atr or 0.0,
            "partial_r": self.partial_r,
            "partial_fraction": self.partial_fraction,
            "signal_exit": self.signal_exit,
        }


DAY = 24 * 60


@dataclass(frozen=True, slots=True)
class Plan:
    strategy_id: str
    generator_id: str
    base_params: dict[str, Any] = field(default_factory=dict)
    grid: dict[str, list[Any]] | None = None
    """None = the generator's own coarse grid."""
    default_exit: ExitSpec = ExitSpec(target_r=2.0, hold_minutes=DAY)
    exit_grid: tuple[ExitSpec, ...] = ()
    timeframes_seconds: tuple[int, ...] = (60, 300, 900)
    mechanism_prior: float = 0.5
    """0-1, the plausibility of a mechanism existing (directive §26.1).
    UNVALIDATED judgement, recorded so it can be argued with."""
    notes: str = ""

    def stage1_variants(self) -> list[dict[str, Any]]:
        grid = (
            self.grid if self.grid is not None else GENERATORS[self.generator_id].grid
        )
        # (pairs has no generator entry; its plan always states a grid)
        if not grid:
            return [dict(self.base_params)]
        keys = sorted(grid)
        combos = [
            dict(zip(keys, values, strict=True))
            for values in itertools.product(*(grid[k] for k in keys))
        ]
        out = [{**self.base_params, **c} for c in combos]
        return out[:MAX_STAGE1_VARIANTS]


_RASCHKE_A_EXITS = (
    *(ExitSpec(hold_minutes=m) for m in (5, 10, 15, 30, 60, 120)),
    ExitSpec(session_close="new_york"),
    ExitSpec(),  # stop only (bounded by data end)
    ExitSpec(trailing_atr=2.0, hold_minutes=DAY),
    *(ExitSpec(target_r=r, hold_minutes=DAY) for r in (1.0, 2.0, 3.0)),
)
_R_TARGETS = tuple(
    ExitSpec(target_r=r, session_close="ny_cash") for r in (1, 2, 3, 4, 5, 6, 8, 10)
)
_GENERIC_EXITS = (
    ExitSpec(target_r=1.0, hold_minutes=DAY),
    ExitSpec(target_r=3.0, hold_minutes=DAY),
    ExitSpec(hold_minutes=60),
    ExitSpec(hold_minutes=240),
    ExitSpec(trailing_atr=2.0, hold_minutes=DAY),
    ExitSpec(target_r=2.0, hold_minutes=DAY, partial_r=1.0, partial_fraction=0.5),
)

PLANS: dict[str, Plan] = {
    p.strategy_id: p
    for p in (
        # Session dependence is measured from the by-session breakdown of
        # these runs, not by multiplying the grid by three sessions.
        Plan(
            "RASCHKE-A",
            "prev_day_level",
            {"mode": "breakout", "entry_mode": "stop"},
            grid={
                "side": ["high", "low"],
                "vol_filter": ["none", "atr", "realised_vol", "range_expansion"],
            },
            default_exit=ExitSpec(hold_minutes=60),
            exit_grid=_RASCHKE_A_EXITS,
            mechanism_prior=0.55,
            timeframes_seconds=(60, 300),
        ),
        Plan(
            "LAB-INTRADAY-REVERSAL-AFTER-SWEEP",
            "prev_day_level",
            {"mode": "failed_reversal", "side": "both"},
            grid={
                "session": ["any", "london", "new_york"],
                "vol_filter": ["none", "atr"],
            },
            default_exit=ExitSpec(hold_minutes=120),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.5,
        ),
        Plan(
            "RASCHKE-B",
            "raschke_b_momentum",
            default_exit=ExitSpec(signal_exit=True, session_close="new_york"),
            exit_grid=(
                ExitSpec(hold_minutes=30),
                ExitSpec(hold_minutes=120),
                ExitSpec(signal_exit=True),
                ExitSpec(trailing_atr=2.0, hold_minutes=DAY),
                ExitSpec(session_close="ny_cash"),
            ),
            mechanism_prior=0.45,
            timeframes_seconds=(300, 900),
        ),
        Plan(
            "RECON-NQ-ORB",
            "opening_range_breakout",
            default_exit=ExitSpec(target_r=2.0, session_close="ny_cash"),
            exit_grid=(
                *_R_TARGETS,
                ExitSpec(hold_minutes=60),
                ExitSpec(trailing_atr=2.0, session_close="ny_cash"),
                ExitSpec(
                    target_r=4.0,
                    session_close="ny_cash",
                    partial_r=1.0,
                    partial_fraction=0.5,
                ),
            ),
            mechanism_prior=0.5,
            timeframes_seconds=(60, 300),
        ),
        Plan(
            "P836-ORB",
            "orb_conditional",
            default_exit=ExitSpec(target_r=2.0, session_close="ny_cash"),
            exit_grid=(
                *(
                    ExitSpec(target_r=r, session_close="ny_cash")
                    for r in (1.0, 1.5, 2.0, 3.0)
                ),
                *(ExitSpec(hold_minutes=m) for m in (15, 30, 60, 120)),
                ExitSpec(session_close="ny_cash"),
            ),
            mechanism_prior=0.5,
            timeframes_seconds=(60, 300),
            notes="P836 conditional ORB; NQ only (docs/85 §6).",
        ),
        Plan(
            "FTSE-MON",
            "ftse_monday_reversal",
            default_exit=ExitSpec(target_r=2.0, hold_minutes=DAY),
            exit_grid=(
                ExitSpec(target_r=1.0, hold_minutes=DAY),
                ExitSpec(target_r=3.0, hold_minutes=DAY),
                ExitSpec(target_r=2.0, hold_minutes=480),
                ExitSpec(target_r=2.0, hold_minutes=2 * DAY),
            ),
            mechanism_prior=0.35,
            timeframes_seconds=(3600,),
        ),
        Plan(
            "FLOW-A",
            "vwap_strategy",
            {"mode": "reversion_atr"},
            grid={"threshold": [1.5, 2.5], "mode": ["reversion_atr", "trend_pullback"]},
            default_exit=ExitSpec(session_close="ny_cash"),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.45,
        ),
        Plan(
            "FLOW-B",
            "vwap_strategy",
            {"mode": "reversion_volnorm"},
            grid={"threshold": [1.5, 2.5]},
            default_exit=ExitSpec(session_close="ny_cash"),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.4,
        ),
        Plan(
            "QUANT-03",
            "ts_momentum",
            default_exit=ExitSpec(hold_minutes=60),
            exit_grid=(
                ExitSpec(hold_minutes=15),
                ExitSpec(hold_minutes=240),
                ExitSpec(trailing_atr=2.0, hold_minutes=DAY),
            ),
            mechanism_prior=0.5,
        ),
        Plan(
            "I5-A",
            "ts_momentum",
            {"accelerating": True},
            default_exit=ExitSpec(hold_minutes=60),
            mechanism_prior=0.45,
        ),
        Plan(
            "QUANT-04",
            "ts_reversal",
            default_exit=ExitSpec(hold_minutes=60),
            exit_grid=(ExitSpec(hold_minutes=15), ExitSpec(hold_minutes=240)),
            mechanism_prior=0.45,
        ),
        Plan(
            "QUANT-11",
            "intraday_momentum_gao",
            default_exit=ExitSpec(session_close="ny_cash"),
            mechanism_prior=0.6,
            timeframes_seconds=(60, 300, 900, 1800),
        ),
        Plan(
            "QUANT-10",
            "lead_lag",
            default_exit=ExitSpec(hold_minutes=60),
            mechanism_prior=0.35,
        ),
        Plan(
            "QUANT-02",
            "pairs_spread",
            grid={"entry_z": [2.0, 2.5], "max_hold_bars": [48, 288]},
            default_exit=ExitSpec(),
            mechanism_prior=0.45,
            timeframes_seconds=(300, 900, 3600),
            notes="Exits are the pairs engine's own z rules; ExitSpec is unused.",
        ),
        Plan(
            "I5-B",
            "opening_gap",
            default_exit=ExitSpec(target_r=2.0, session_close="ny_cash"),
            exit_grid=(
                ExitSpec(session_close="ny_cash"),
                ExitSpec(hold_minutes=30),
                ExitSpec(hold_minutes=120),
            ),
            mechanism_prior=0.5,
        ),
        Plan(
            "I5-C",
            "bull_flag",
            default_exit=ExitSpec(hold_minutes=DAY),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.35,
        ),
        Plan(
            "LAB-MOMENTUM-PULLBACK",
            "momentum_pullback",
            default_exit=ExitSpec(target_r=2.0, hold_minutes=DAY),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.45,
        ),
        Plan(
            "I5-D",
            "session_range_breakout",
            default_exit=ExitSpec(target_r=2.0, session_close="london"),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.5,
        ),
        Plan(
            "LAB-VOL-BREAKOUT",
            "volatility_breakout",
            default_exit=ExitSpec(session_close="ny_cash"),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.5,
        ),
        Plan(
            "LAB-VOLUME-BREAKOUT",
            "volume_confirmed_breakout",
            default_exit=ExitSpec(target_r=2.0, hold_minutes=DAY),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.45,
        ),
        *(
            Plan(
                sid,
                ref,
                {},
                default_exit=ExitSpec(target_r=2.0, hold_minutes=DAY),
                exit_grid=_GENERIC_EXITS,
                mechanism_prior=0.3,
            )
            for sid, ref in (
                ("RECON-RSI-EXTREME", "rsi_extreme_reversal"),
                ("RECON-BB-BOUNCE", "bollinger_bounce"),
                ("RECON-STOCH-CROSS", "stochastic_cross"),
                ("RECON-CCI", "cci_extreme"),
                ("RECON-MACD-TREND", "macd_trend"),
                ("RECON-ICHIMOKU", "ichimoku_cloud"),
                ("RECON-ADX-TREND", "adx_trend"),
                ("RECON-ZSCORE-MR", "zscore_mean_reversion"),
                ("RECON-MA-CROSS", "ma_crossover"),
                ("RECON-DONCHIAN-CHANNEL", "donchian_channel"),
                ("RECON-FVG-CE", "fvg_ce_entry"),
                ("RECON-SMC-CHOCH", "smc_choch_recon"),
                ("RECON-PREMIUM-DISCOUNT", "premium_discount_recon"),
            )
        ),
        Plan(
            "RECON-SILVER-BULLET",
            "silver_bullet_recon",
            default_exit=ExitSpec(target_r=2.0, session_close="ny_cash"),
            exit_grid=_GENERIC_EXITS,
            mechanism_prior=0.3,
            timeframes_seconds=(60, 300),
        ),
        *(
            Plan(
                spec.strategy_id,
                "candle_pattern",
                {"pattern": spec.notes.split("'")[1]},
                grid={},
                default_exit=ExitSpec(target_r=2.0, hold_minutes=DAY),
                exit_grid=_GENERIC_EXITS,
                mechanism_prior=0.2,
            )
            for spec in CATALOG_BY_ID.values()
            if spec.strategy_id.startswith("RECON-CANDLE-")
        ),
    )
}


def plan_problems() -> list[str]:
    problems = []
    for sid, plan in PLANS.items():
        spec = CATALOG_BY_ID.get(sid)
        if spec is None:
            problems.append(f"plan {sid} has no catalogue entry")
            continue
        if plan.generator_id == "pairs_spread":
            continue
        if plan.generator_id not in GENERATORS:
            problems.append(f"plan {sid}: unknown generator {plan.generator_id}")
        elif spec.implementation_ref not in (plan.generator_id, None):
            problems.append(
                f"plan {sid}: generator {plan.generator_id} != catalogue ref {spec.implementation_ref}"
            )
        gen = GENERATORS.get(plan.generator_id)
        if gen is not None:
            for variant in plan.stage1_variants():
                try:
                    gen.resolve(variant)
                except KeyError as exc:
                    problems.append(f"plan {sid}: {exc}")
    return problems
