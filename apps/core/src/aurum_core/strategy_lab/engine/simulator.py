"""Bar-level execution simulator for the Strategy Lab.

Inherits every DOC-11 rule and resolves the cases DOC-11 leaves open:

* **No fill on the decision bar.** Fills start at `decision_index + 1`.
* **Book-side triggers.** Buys transact at the ask (mid + half spread),
  sells at the bid. A buy stop triggers when the ask high reaches it; a
  protective sell stop when the bid low reaches it.
* **Gaps.** A stop entry or stop exit the bar opened through fills at
  the (worse) open; a target never fills better than its own price.
* **Strict limits.** Limit entries and targets need the book to trade
  *through* the level (DOC-11 §3's queue-priority proxy).
* **Intrabar ambiguity is bounded, never guessed.** Each trade gets a
  *conservative* outcome (stop first, DOC-11 §4.1) and an *optimistic*
  one (target first). Reports lead with the conservative number and
  disclose the gap. This includes the **fill bar**: a stop entry whose
  bar also reaches the protective stop is conservatively stopped on that
  bar, because the low may have come after the fill. (Aurum's live
  `research.execution.ExecutionSimulator` skips exit checks on the fill
  candle; that optimistic gap is recorded in docs/84 §9.)
* **Unresolved trades are not invented.** A position still open when
  the (partition-truncated) data ends is `data_ended`, excluded from
  every statistic, with its count reported.

Prices are processed "long-normalised": a short negates every price and
swaps high/low, then follows the long logic. One code path, so long and
short handling cannot drift apart.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Literal

import numpy as np

from aurum_core.strategy_lab.data.bars import (
    NS_PER_SECOND,
    BarSeries,
    BoolArray,
    FloatArray,
    IntArray,
)
from aurum_core.strategy_lab.engine.orders import CostModel, ExitPolicy, Signal
from aurum_core.strategy_lab.indicators import atr as wilder_atr

ENGINE_VERSION = "strategy-lab-engine-v2"
"""v2 (P836): resting orders occupy the concurrency slot until they fill or
expire (finding E3). v1 released it for orders that later failed to fill,
which let future prices decide which later signals were taken."""
DEFAULT_ENTRY_GAP_TOLERANCE_BARS = 3
"""A market order placed at bar d's close fills on the next bar only if
that bar opens within this many timeframes of d's close; otherwise it
expires (a Friday-close signal does not silently fill at Monday's open).
UNVALIDATED research default (docs/84 parameter register)."""

Bound = Literal["conservative", "optimistic"]


@dataclass(frozen=True, slots=True)
class Trade:
    signal_number: int
    decision_index: int
    direction: int
    tag: str
    fill_index: int
    entry_ns: int
    entry_price: float
    initial_stop: float
    risk: float
    exit_index: int
    exit_ns: int
    exit_price: float
    exit_reason: str
    r_net: float
    """Conservative bound, after all costs. The headline number."""
    r_optimistic: float
    """Optimistic bound, after all costs."""
    r_gross: float
    """Conservative path with costs removed (mid prices, no commission)."""
    ambiguous: bool
    holding_bars: int
    mae_r: float
    mfe_r: float


@dataclass(slots=True)
class SimulationResult:
    trades: list[Trade] = field(default_factory=list)
    n_signals: int = 0
    n_no_next_bar: int = 0
    n_expired_unfilled: int = 0
    n_entry_gap_expired: int = 0
    n_rejected_geometry: int = 0
    n_skipped_overlap: int = 0
    n_data_ended: int = 0
    cost_model: str = ""
    exit_policy: str = ""
    frictionless: bool = False


@dataclass(frozen=True, slots=True)
class _Book:
    """Long-normalised mid prices for one direction."""

    o: FloatArray
    h: FloatArray
    lo: FloatArray
    c: FloatArray


@dataclass(frozen=True, slots=True)
class _Exit:
    index: int
    price: float
    """Long-normalised, including spread and slippage."""
    gross_price: float
    """Long-normalised mid price of the same exit event."""
    reason: str


@dataclass(frozen=True, slots=True)
class _Fill:
    index: int
    price: float
    gross_price: float
    post_open: bool
    """True when the entire fill bar happened after the fill: market
    fills, gapped stop entries, limit orders resting below the open."""


def session_end_ns(bars: BarSeries, session: str) -> IntArray:
    """For each bar, the UTC instant the named session next ends (the
    same local date if the bar is before that day's end, else the next
    weekday's), resolved DST-correctly."""
    from aurum_core.strategy_lab.data.sessions import (
        NS_PER_DAY,
        NS_PER_HOUR,
        NS_PER_MINUTE,
        SESSIONS,
        _offset_seconds,
        local_ns,
    )

    window = SESSIONS[session]
    local = local_ns(bars.open_ns, window.zone)
    day = np.int64(NS_PER_DAY)
    end_local = (local // day) * day + np.int64(window.end_minute * NS_PER_MINUTE)
    end_local = np.where(local >= end_local, end_local + day, end_local)
    weekday = ((end_local // day) + 3) % 7
    end_local = np.where(weekday == 5, end_local + 2 * day, end_local)
    end_local = np.where(weekday == 6, end_local + day, end_local)
    # Convert local wall time back to UTC with the offset in force *at the
    # end instant*: estimate with the bar's offset, then correct once.
    estimate = end_local - (local - bars.open_ns)
    hours = estimate // np.int64(NS_PER_HOUR)
    unique, inverse = np.unique(hours, return_inverse=True)
    offsets = np.fromiter(
        (_offset_seconds(window.zone, int(x)) for x in unique),
        dtype=np.int64,
        count=len(unique),
    )
    result: IntArray = end_local - offsets[inverse] * np.int64(NS_PER_SECOND)
    return result


class Simulator:
    """Resolves signals against one `BarSeries`, already truncated at
    the partition end by `data.splits.partition_view`."""

    def __init__(
        self,
        bars: BarSeries,
        *,
        trailing_atr_period: int = 14,
        entry_gap_tolerance_bars: int = DEFAULT_ENTRY_GAP_TOLERANCE_BARS,
    ) -> None:
        self._bars = bars
        self._n = len(bars)
        self._open_ns = bars.open_ns
        self._close_ns = bars.close_ns
        self._tf_ns = int(bars.timeframe_seconds) * NS_PER_SECOND
        self._gap_tol_ns = entry_gap_tolerance_bars * self._tf_ns
        self._books = {
            1: _Book(bars.open, bars.high, bars.low, bars.close),
            -1: _Book(-bars.open, -bars.low, -bars.high, -bars.close),
        }
        self._atr_period = trailing_atr_period
        self._atr: FloatArray | None = None
        self._session_ends: dict[str, IntArray] = {}
        self._exit_masks: dict[int, BoolArray | None] = {}
        self._pending_until: int | None = None

    # ------------------------------------------------------------------ setup
    def _atr_array(self) -> FloatArray:
        if self._atr is None:
            self._atr = wilder_atr(self._bars, self._atr_period)
        return self._atr

    def _session_exit_index(self, session: str, fill_index: int) -> int:
        if session not in self._session_ends:
            self._session_ends[session] = session_end_ns(self._bars, session)
        end_ns = self._session_ends[session][fill_index]
        idx = int(np.searchsorted(self._open_ns, end_ns, side="left"))
        return max(idx, fill_index + 1)

    def _half_spread(self, cost: CostModel) -> FloatArray:
        if cost.multiplier == 0:
            return np.zeros(self._n, dtype=np.float64)
        if self._bars.spread is not None:
            return np.asarray(0.5 * self._bars.spread, dtype=np.float64)
        return np.full(self._n, 0.5 * cost.spread * cost.multiplier, dtype=np.float64)

    # ------------------------------------------------------------------ run
    def run(
        self,
        signals: list[Signal],
        policy: ExitPolicy,
        cost: CostModel,
        *,
        max_concurrent: int = 1,
        decision_start_index: int = 0,
        exit_long: BoolArray | None = None,
        exit_short: BoolArray | None = None,
    ) -> SimulationResult:
        result = SimulationResult(
            cost_model=cost.name,
            exit_policy=policy.label(),
            frictionless=cost.is_frictionless,
        )
        if policy.signal_exit and exit_long is None and exit_short is None:
            raise ValueError(
                "exit policy uses signal_exit but the strategy supplied no exit masks"
            )
        self._exit_masks = {1: exit_long, -1: exit_short} if policy.signal_exit else {}
        hs = self._half_spread(cost)
        slip = cost.slippage_per_side * cost.multiplier
        comm = cost.commission_per_side * cost.multiplier
        open_until: list[int] = []
        # Group one-cancels-other brackets; every other signal is a group of one.
        groups: dict[tuple[int, str], list[tuple[int, Signal]]] = {}
        order: list[tuple[int, str]] = []
        for number, sig in enumerate(signals):
            key = (sig.decision_index, sig.oco_group or f"#{number}")
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append((number, sig))
        order.sort(key=lambda k: (k[0], groups[k][0][0]))
        for key in order:
            members = groups[key]
            decision = key[0]
            if decision < decision_start_index:
                continue
            result.n_signals += 1
            if decision >= self._n - 1:
                result.n_no_next_bar += 1
                continue
            open_until = [u for u in open_until if u > decision]
            if len(open_until) >= max_concurrent:
                result.n_skipped_overlap += 1
                continue
            trade, occupied_until = self._simulate_group(
                members, policy, hs, slip, comm, result
            )
            if trade is not None:
                result.trades.append(trade)
            if occupied_until is not None:
                open_until.append(occupied_until)
        return result

    def _simulate_group(
        self,
        members: list[tuple[int, Signal]],
        policy: ExitPolicy,
        hs: FloatArray,
        slip: float,
        comm: float,
        result: SimulationResult,
    ) -> tuple[Trade | None, int | None]:
        if len(members) == 1:
            number, sig = members[0]
            return self._simulate(number, sig, policy, hs, slip, comm, result)
        outcomes: list[tuple[Trade | None, int | None, SimulationResult]] = []
        for number, sig in members:
            scratch = SimulationResult()
            trade, until = self._simulate(number, sig, policy, hs, slip, comm, scratch)
            outcomes.append((trade, until, scratch))
        # A leg "filled" if it produced a trade or filled and ran past the
        # data; an unfilled leg reports only how long it rested.
        filled = [o for o in outcomes if o[0] is not None or o[1] == self._n]
        pending = max(
            (
                o[1]
                for o in outcomes
                if o[0] is None and o[1] is not None and o[1] != self._n
            ),
            default=None,
        )
        if not filled:
            # Every leg expired, was gap-expired or was rejected: count the
            # bracket once, by its first leg's reason.
            first = outcomes[0][2]
            for name in (
                "n_expired_unfilled",
                "n_entry_gap_expired",
                "n_rejected_geometry",
            ):
                if getattr(first, name):
                    setattr(result, name, getattr(result, name) + 1)
                    break
            return None, pending
        earliest = min(
            (o[0].fill_index if o[0] is not None else self._n) for o in filled
        )
        winners = [
            o for o in filled if o[0] is not None and o[0].fill_index == earliest
        ]
        if not winners:
            # The earliest-filling leg ran to the end of the data.
            result.n_data_ended += 1
            return None, self._n
        if len(winners) == 1:
            trade, until, _ = winners[0]
            return trade, until
        # Both legs filled on the same bar: order unknowable from OHLC.
        worst = min(winners, key=lambda o: o[0].r_net if o[0] else 0.0)
        best_opt = max(o[0].r_optimistic for o in winners if o[0] is not None)
        assert worst[0] is not None
        trade = replace(worst[0], r_optimistic=best_opt, ambiguous=True)
        return trade, max(o[1] or 0 for o in winners)

    def _simulate(
        self,
        number: int,
        sig: Signal,
        policy: ExitPolicy,
        hs: FloatArray,
        slip: float,
        comm: float,
        result: SimulationResult,
    ) -> tuple[Trade | None, int | None]:
        """Returns the trade (or None) and the bar index until which the
        signal occupies a concurrency slot.

        A resting stop/limit order occupies the slot from its decision bar
        until it fills (then until the position exits) or expires —
        whether or not it eventually fills. Releasing the slot only for
        orders that later turn out to fill would make a later signal's
        inclusion depend on future prices (docs/85 §7, engineering finding
        E3: it manufactured +0.1R on a random walk for resting limits)."""
        s = sig.direction
        book = self._books[s]
        self._pending_until = None
        fill = self._find_entry(sig, s, book, hs, slip, result)
        if fill is None:
            return None, self._pending_until
        stop0 = s * sig.stop_price
        risk = fill.price - stop0
        gross_risk = fill.gross_price - stop0
        if not (risk > 0 and gross_risk > 0):
            result.n_rejected_geometry += 1
            return None, fill.index

        if policy.target_r is not None:
            target = fill.price + policy.target_r * risk
        elif policy.use_signal_target and sig.target_price is not None:
            target = s * sig.target_price
            if target <= fill.price:
                target = math.inf
        else:
            target = math.inf

        time_exit = self._n
        time_reason = "time"
        if policy.max_hold_bars is not None:
            time_exit = min(time_exit, fill.index + policy.max_hold_bars)
        if policy.session_close is not None:
            session_exit = self._session_exit_index(policy.session_close, fill.index)
            if session_exit <= time_exit:
                time_exit, time_reason = session_exit, "session_close"
        mask = self._exit_masks.get(s)
        if mask is not None:
            hits = np.flatnonzero(mask[fill.index : time_exit])
            if len(hits):
                signal_exit = fill.index + int(hits[0]) + 1
                if signal_exit < time_exit:
                    time_exit, time_reason = signal_exit, "signal_exit"

        trail: FloatArray | None = None
        if policy.trailing == "atr":
            trail = book.c - policy.trailing_atr_multiple * self._atr_array()

        legs: list[tuple[float, float]] = [(1.0, target)]
        if policy.partial_r is not None:
            legs = [
                (1.0 - policy.partial_fraction, target),
                (policy.partial_fraction, fill.price + policy.partial_r * risk),
            ]

        outcomes: list[tuple[float, _Exit, _Exit]] = []
        for weight, leg_target in legs:
            cons = self._resolve(
                sig,
                book,
                hs,
                slip,
                fill,
                stop0,
                leg_target,
                (time_exit, time_reason),
                trail,
                "conservative",
            )
            if cons is None:
                result.n_data_ended += 1
                return None, self._n
            opt = self._resolve(
                sig,
                book,
                hs,
                slip,
                fill,
                stop0,
                leg_target,
                (time_exit, time_reason),
                trail,
                "optimistic",
            )
            outcomes.append((weight, cons, opt or cons))

        cost_r = 2.0 * comm / risk
        r_net = sum(w * (c.price - fill.price) / risk for w, c, _ in outcomes) - cost_r
        r_opt = sum(w * (o.price - fill.price) / risk for w, _, o in outcomes) - cost_r
        r_gross = sum(
            w * (c.gross_price - fill.gross_price) / gross_risk for w, c, _ in outcomes
        )
        main_cons = outcomes[0][1]
        last = max(c.index for _, c, _ in outcomes)
        mfe = (float(book.h[fill.index : last + 1].max()) - fill.price) / risk
        mae = (fill.price - float(book.lo[fill.index : last + 1].min())) / risk
        ambiguous = any(
            (c.index, c.reason) != (o.index, o.reason) for _, c, o in outcomes
        )
        trade = Trade(
            signal_number=number,
            decision_index=sig.decision_index,
            direction=s,
            tag=sig.tag,
            fill_index=fill.index,
            entry_ns=int(self._open_ns[fill.index]),
            entry_price=s * fill.price,
            initial_stop=sig.stop_price,
            risk=risk,
            exit_index=main_cons.index,
            exit_ns=int(self._open_ns[min(main_cons.index, self._n - 1)]),
            exit_price=s * main_cons.price,
            exit_reason=main_cons.reason,
            r_net=float(r_net),
            r_optimistic=float(r_opt),
            r_gross=float(r_gross),
            ambiguous=ambiguous,
            holding_bars=main_cons.index - fill.index,
            mae_r=float(mae),
            mfe_r=float(mfe),
        )
        return trade, last

    # ------------------------------------------------------------------ entry
    def _find_entry(
        self,
        sig: Signal,
        s: int,
        book: _Book,
        hs: FloatArray,
        slip: float,
        result: SimulationResult,
    ) -> _Fill | None:
        d = sig.decision_index
        first = d + 1
        decision_close = int(self._close_ns[d])
        if sig.entry_type == "market":
            if int(self._open_ns[first]) - decision_close > self._gap_tol_ns:
                result.n_entry_gap_expired += 1
                return None
            mid = float(book.o[first])
            return _Fill(first, mid + float(hs[first]) + slip, mid, True)
        assert sig.entry_price is not None
        level = s * sig.entry_price
        expiry_ns = decision_close + sig.valid_bars * self._tf_ns
        last = min(int(np.searchsorted(self._open_ns, expiry_ns, side="left")), self._n)
        if last <= first:
            result.n_expired_unfilled += 1
            return None
        window = slice(first, last)
        # Pending through bar last - 1: a later decision before it is blocked.
        self._pending_until = last - 1
        if sig.entry_type == "stop":
            hits = np.flatnonzero(book.h[window] + hs[window] >= level)
            if len(hits) == 0:
                result.n_expired_unfilled += 1
                return None
            k = first + int(hits[0])
            ask_open = float(book.o[k] + hs[k])
            gapped = ask_open >= level
            return _Fill(
                k,
                max(level, ask_open) + slip,
                max(level - float(hs[k]), float(book.o[k])),
                gapped,
            )
        hits = np.flatnonzero(book.lo[window] + hs[window] < level)
        if len(hits) == 0:
            result.n_expired_unfilled += 1
            return None
        k = first + int(hits[0])
        return _Fill(k, level, level - float(hs[k]), bool(book.o[k] + hs[k] <= level))

    # ------------------------------------------------------------------ exits
    def _resolve(
        self,
        sig: Signal,
        book: _Book,
        hs: FloatArray,
        slip: float,
        fill: _Fill,
        stop0: float,
        target: float,
        time_exit: tuple[int, str],
        trail: FloatArray | None,
        bound: Bound,
    ) -> _Exit | None:
        f = fill.index
        stop_hit = float(book.lo[f] - hs[f]) <= stop0
        tgt_hit = float(book.h[f] - hs[f]) > target
        conservative = bound == "conservative"

        # Which exit, if any, the fill bar itself produces under `bound`.
        on_fill: str | None
        if fill.post_open:
            # Every price in the bar came after the fill.
            if stop_hit and tgt_hit:
                on_fill = "stop" if conservative else "target"
            else:
                on_fill = "stop" if stop_hit else ("target" if tgt_hit else None)
        elif sig.entry_type == "stop":
            # The target (above the entry) is necessarily after the fill;
            # the low may have preceded it.
            if conservative:
                on_fill = "stop" if stop_hit else ("target" if tgt_hit else None)
            else:
                on_fill = "target" if tgt_hit else None
        else:
            # Limit resting below the open: the low (stop) is after the
            # fill; the high (target) may have preceded it.
            if conservative:
                on_fill = "stop" if stop_hit else None
            else:
                on_fill = "target" if tgt_hit else ("stop" if stop_hit else None)

        if on_fill == "stop":
            bid_open = float(book.o[f] - hs[f])
            level = min(stop0, bid_open) if fill.post_open else stop0
            gross = min(stop0, float(book.o[f])) if fill.post_open else stop0
            return _Exit(f, level - slip, gross, "stop")
        if on_fill == "target":
            return _Exit(f, target, target, "target")
        return self._scan(
            book, hs, slip, f, stop0, target, time_exit, trail, conservative
        )

    def _scan(
        self,
        book: _Book,
        hs: FloatArray,
        slip: float,
        f: int,
        stop0: float,
        target: float,
        time_exit: tuple[int, str],
        trail: FloatArray | None,
        conservative: bool,
    ) -> _Exit | None:
        """Bars `f+1 .. time_exit-1` are checked for stop/target; at
        `time_exit` the position leaves at market on the open. Scans in
        growing chunks so a stop-only trade never touches all remaining
        data at once."""
        exit_index, exit_reason = time_exit
        end = min(exit_index, self._n)
        k0 = f + 1
        chunk = 256
        hwm = -math.inf
        while k0 < end:
            k1 = min(end, k0 + chunk)
            if trail is not None:
                # The stop in force on bar k uses closes up to bar k-1.
                running = np.fmax.accumulate(trail[k0 - 1 : k1 - 1])
                running = np.fmax(running, hwm)
                stops = np.fmax(running, stop0)
                hwm = float(running[-1]) if not math.isnan(float(running[-1])) else hwm
            else:
                stops = np.full(k1 - k0, stop0)
            stop_hit = (book.lo[k0:k1] - hs[k0:k1]) <= stops
            tgt_hit = (book.h[k0:k1] - hs[k0:k1]) > target
            hits = np.flatnonzero(stop_hit | tgt_hit)
            if len(hits):
                j = int(hits[0])
                k = k0 + j
                take_stop = bool(stop_hit[j]) and (conservative or not bool(tgt_hit[j]))
                if take_stop:
                    level = float(stops[j])
                    reason = "trailing_stop" if level > stop0 else "stop"
                    px = min(level, float(book.o[k] - hs[k])) - slip
                    return _Exit(k, px, min(level, float(book.o[k])), reason)
                return _Exit(k, target, target, "target")
            k0 = k1
            chunk = min(chunk * 4, 65_536)
        if exit_index < self._n:
            mid = float(book.o[exit_index])
            return _Exit(
                exit_index, mid - float(hs[exit_index]) - slip, mid, exit_reason
            )
        return None
