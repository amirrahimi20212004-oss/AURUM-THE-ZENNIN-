"""The video data contract.

Everything a video may show is a `Claim` or an `Unavailable`. There is no
third kind and no default value: a field nobody can trace back to a file
at a pinned commit is `Unavailable`, with the reason, and the renderer
skips whatever would have needed it.

Three things are kept apart because a viewer cannot tell them apart on
screen unless we tell them (`ExecutionKind`): vendor market data as it
was recorded, fills simulated by a backtest on that data, and orders that
actually traded. A backtest result is never labelled as live.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import ClassVar


class ExecutionKind(StrEnum):
    HISTORICAL_DATA = "historical_data"
    SIMULATED_EXECUTION = "simulated_execution"
    LIVE_TRADING = "live_trading"
    # A description of a rule or a method, not a measurement of anything.
    METHODOLOGY = "methodology"


class DataOrigin(StrEnum):
    """Where candle data came from. Only VENDOR may appear in a publishable
    video; TEST_FIXTURE exists so the replay engine can be tested, and any
    render using it is watermarked and refused for the review queue."""

    VENDOR = "vendor"
    TEST_FIXTURE = "test_fixture"


@dataclass(frozen=True, slots=True)
class EvidenceRef:
    """A pointer into one file at one commit.

    `pointer` is a JSON pointer (``/a/b/0``) for JSON files, ``L<n>`` for a
    line of text, or ``code:<NAME>`` for a module-level constant.
    """

    repo: str
    commit: str
    path: str
    blob_sha256: str
    pointer: str

    def uri(self) -> str:
        return f"git+{self.repo}@{self.commit}:{self.path}#{self.pointer}"


Number = int | float
Scalar = Number | str | bool


@dataclass(frozen=True, slots=True)
class Claim:
    """One value, where it came from, and what kind of thing it is.

    A derived claim carries its formula and the ids of the claims it was
    computed from; QA recomputes it from those inputs.
    """

    id: str
    label: str
    value: Scalar
    kind: ExecutionKind
    refs: tuple[EvidenceRef, ...]
    unit: str = ""
    derivation: str | None = None
    inputs: tuple[str, ...] = ()
    note: str = ""

    def __post_init__(self) -> None:
        if not self.refs and self.derivation is None:
            raise ValueError(f"claim {self.id!r} has neither a source nor a derivation")
        if self.derivation is not None and not self.inputs:
            raise ValueError(f"derived claim {self.id!r} names no inputs")
        if isinstance(self.value, float) and not math.isfinite(self.value):
            raise ValueError(f"claim {self.id!r} is not finite: {self.value}")


@dataclass(frozen=True, slots=True)
class Unavailable:
    """A field that cannot be filled from evidence, and why."""

    name: str
    reason: str


Field = Claim | Unavailable


@dataclass(frozen=True, slots=True)
class Candle:
    """One bar, stamped at its open, in UTC."""

    ts: datetime
    duration: timedelta
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    @property
    def closes_at(self) -> datetime:
        return self.ts + self.duration

    def __post_init__(self) -> None:
        if self.ts.tzinfo is None:
            raise ValueError("candle timestamps must be timezone-aware")
        if not (
            self.low
            <= min(self.open, self.close)
            <= max(self.open, self.close)
            <= self.high
        ):
            raise ValueError(f"inconsistent OHLC at {self.ts.isoformat()}")


@dataclass(frozen=True, slots=True)
class CandleSeries:
    symbol: str
    timeframe: str
    candles: tuple[Candle, ...]
    origin: DataOrigin
    ref: EvidenceRef | None

    def __post_init__(self) -> None:
        if self.origin is DataOrigin.VENDOR and self.ref is None:
            raise ValueError("vendor candles must cite the file they were read from")
        for a, b in zip(self.candles, self.candles[1:], strict=False):
            if b.ts <= a.ts:
                raise ValueError(f"candles out of order at {b.ts.isoformat()}")


@dataclass(frozen=True, slots=True)
class Trade:
    """One trade as the experiment recorded it.

    `exit_bar_ts` is the open of the bar in which the exit happened. On
    OHLC data the moment inside that bar is unknown and is never invented.
    `ambiguous` marks a bar that touched both stop and target, where OHLC
    cannot say which came first; the experiment's own tie-break decides
    `exit_reason` and the replay shows the ambiguity rather than hiding it.
    """

    symbol: str
    direction: int
    entry_ts: datetime
    entry_price: float
    stop: float | None
    target: float | None
    exit_bar_ts: datetime
    exit_price: float
    exit_reason: str
    r_multiple: float
    kind: ExecutionKind
    ambiguous: bool = False

    def __post_init__(self) -> None:
        if self.direction not in (1, -1):
            raise ValueError("direction must be +1 or -1")
        if self.kind is ExecutionKind.LIVE_TRADING:
            # Nothing in Aurum trades live, and nothing in this engine may
            # present a trade as if it did.
            raise ValueError("live trades are out of scope for the video engine")
        if self.exit_bar_ts < self.entry_ts:
            raise ValueError("exit precedes entry")


@dataclass(frozen=True, slots=True)
class TradeLedger:
    trades: tuple[Trade, ...]
    ref: EvidenceRef


@dataclass(frozen=True, slots=True)
class Finding:
    """One evidence-backed observation the storyteller may build on.

    `strength` is what the experiment itself established: ``oos`` (held up
    out of sample), ``in_sample``, ``refuted`` (looked real, then failed),
    or ``descriptive`` (an accounting fact, not a hypothesis test).
    """

    id: str
    headline: str
    claims: tuple[str, ...]
    strength: str
    surprise: float
    decides_verdict: bool = False


@dataclass(frozen=True, slots=True)
class Verdict:
    """The experiment's own conclusion, quoted, never paraphrased into
    something stronger. `profitable_edge` is True only if the
    experiment's gates say so; the storyteller refuses profit language
    otherwise."""

    summary: Claim
    profitable_edge: bool
    gates_passed: bool
    status: str


@dataclass(slots=True)
class VideoEvidence:
    """The full input to a video, one experiment.

    The named attributes are the Phase 1 contract. `claims` holds every
    value by id, including the ones the named attributes point at, so the
    storyboard and the manifest can address them uniformly.
    """

    experiment_id: str
    title: str
    source_commit: str
    claims: dict[str, Claim]
    fields: dict[str, Field]
    findings: tuple[Finding, ...]
    verdict: Verdict
    trades: TradeLedger | Unavailable
    candles: tuple[CandleSeries, ...] | Unavailable
    equity_curve: Claim | Unavailable
    execution_kind: ExecutionKind
    notes: list[str] = field(default_factory=list)

    # The Phase 1 field list, in order. Each must be present in `fields`.
    REQUIRED_FIELDS: ClassVar[tuple[str, ...]] = (
        "experiment_id",
        "strategy_name",
        "hypothesis",
        "market",
        "instruments",
        "timeframe",
        "test_period",
        "trade_count",
        "parameters",
        "trade_timestamps",
        "entry_exit_prices",
        "stop_and_target_levels",
        "trade_outcomes",
        "r_multiples",
        "equity_curve",
        "win_rate",
        "profit_factor",
        "expectancy",
        "max_drawdown",
        "transaction_costs",
        "slippage",
        "out_of_sample",
        "verdict",
        "evidence_references",
    )

    def claim(self, claim_id: str) -> Claim:
        try:
            return self.claims[claim_id]
        except KeyError:
            raise KeyError(f"{self.experiment_id}: no claim {claim_id!r}") from None

    def check_complete(self) -> None:
        missing = [f for f in self.REQUIRED_FIELDS if f not in self.fields]
        if missing:
            raise ValueError(
                f"{self.experiment_id}: contract fields missing: {missing}"
            )
        for name, value in self.fields.items():
            if isinstance(value, Claim) and value.id not in self.claims:
                raise ValueError(
                    f"field {name} points at unregistered claim {value.id}"
                )
        for finding in self.findings:
            for cid in finding.claims:
                self.claim(cid)
