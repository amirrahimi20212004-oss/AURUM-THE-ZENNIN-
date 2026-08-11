"""Strategy invariants underpinning §20's OD-independence (B1, B2, B4).

§20's stop-distance conformance was measured under one configuration.
Whether that evidence survives each unresolved OD depends on which
decisions can change `distance_fraction = abs(entry - stop) / entry`,
and which can only filter the population:

    B1  target style (OD-4) cannot move `entry` or `stop`   -> filter
    B2  `atr_floor` (OD-3) is rejection-only                -> filter
    B4  entry/stop buffers (OD-1) and the trigger candle
        (OD-2) do move `entry`/`stop`                       -> transform

A *filter* subsets the population, and subsetting a zero-violation set
cannot create a violation, so §20 survives. A *transform* changes the
measured values themselves and voids it. These tests pin that
classification so a refactor cannot silently reclassify an OD.

Pure — no database, no corpus. All scenarios come from
`support.trend_pullback_synthetic`.
"""

from decimal import Decimal

from aurum_core.strategies.framework import NoTrade, SetupCandidate
from aurum_core.strategies.trend_pullback import parameters as p
from support import trend_pullback_synthetic as syn


def _fraction(candidate: SetupCandidate) -> Decimal:
    """§20's metric, computed the way `risk/evaluator.py` computes it."""
    entry = candidate.entry_price.to_decimal()
    stop = candidate.stop_price.to_decimal()
    return abs(entry - stop) / entry


# --------------------------------------------------------------------------
# B1 — target style cannot move entry or stop (OD-4 is a filter)
# --------------------------------------------------------------------------


def test_b1_entry_and_stop_are_invariant_to_target_r() -> None:
    """§9 E-01 and S-01 reference `reference_level`, `deepest_price` and
    `atr` — never the target. Sweeping `target_r` across its full §11
    range must leave both prices, and therefore §20's metric, untouched."""
    baseline = syn.emit_candidate()
    for target_r in ("1.5", "2.0", "2.5", "3.0"):
        candidate = syn.emit_candidate(**{p.TARGET_R_ID: target_r})
        assert candidate.entry_price == baseline.entry_price, (
            f"entry moved when only target_r changed ({target_r}). §9 E-01 "
            f"must not reference the target; if it now does, OD-4 becomes "
            f"§20-sensitive and the 583-candidate measurement is void."
        )
        assert candidate.stop_price == baseline.stop_price, (
            f"stop moved when only target_r changed ({target_r}). §9 S-01 "
            f"must not reference the target."
        )
        assert _fraction(candidate) == _fraction(baseline)


def test_b1_target_price_does_move_with_target_r() -> None:
    """Anti-vacuity companion to B1: `target_r` must actually be
    load-bearing somewhere, or the invariant above proves nothing."""
    low = syn.emit_candidate(**{p.TARGET_R_ID: "1.5"})
    high = syn.emit_candidate(**{p.TARGET_R_ID: "3.0"})
    assert low.target_price != high.target_price, (
        "target_price did not respond to target_r — the B1 invariant is "
        "vacuous because the parameter is inert."
    )


# --------------------------------------------------------------------------
# B2 — atr_floor is rejection-only (OD-3 is a filter)
# --------------------------------------------------------------------------


def test_b2_atr_floor_is_monotone_rejection_only() -> None:
    """C-05 (`strategy.py`: `if atr_value < atr_floor: NoTrade`) can only
    remove candidates as the floor rises. Once emission stops it must
    never resume — a non-monotone response would mean raising the floor
    could *add* a candidate, breaking the subset argument §20 relies on.

    ATR is fixed at 11, so the flip must occur between 11 and 12.
    """
    emitted: list[bool] = []
    for floor in ("0", "5", "10", "11", "12", "20", "100"):
        output = syn.emit(**{p.ATR_FLOOR_ID: floor})
        emitted.append(isinstance(output, SetupCandidate))

    assert emitted == sorted(emitted, reverse=True), (
        f"emission is not monotone in atr_floor: {emitted}. Raising the "
        f"floor re-enabled emission somewhere, so OD-3's percentile branch "
        f"could add candidates and §20's subset argument fails."
    )
    assert emitted[0] is True, "floor 0 must emit (C-05 inert)"
    assert emitted[-1] is False, "floor 100 must reject (C-05 active)"


def test_b2_atr_floor_rejection_is_attributed_to_c05() -> None:
    """The rejection must carry C-05, not some unrelated gate — otherwise
    monotonicity above could hold for the wrong reason."""
    output = syn.emit(**{p.ATR_FLOOR_ID: "100"})
    assert isinstance(output, NoTrade)
    assert output.reason_codes[0] == "C-05", (
        f"atr_floor=100 rejected with {output.reason_codes!r}; expected "
        f"C-05 first. Monotonicity would then not be attributable to the "
        f"volatility floor."
    )
    assert "ATR_BELOW_FLOOR" in output.reason_codes


def test_b2_atr_floor_at_zero_never_rejects() -> None:
    """Characterises the shipped default: `atr_floor = 0` makes C-05
    structurally inert, matching §20's 0 C-05 rejections in 8,673
    evaluations. ATR is non-negative, so no ATR can fall below zero."""
    for atr in ("0.01", "1", "11", "500"):
        output = syn.emit(atr=Decimal(atr), **{p.ATR_FLOOR_ID: "0"})
        assert not (
            isinstance(output, NoTrade) and output.reason_codes[0] == "C-05"
        ), f"C-05 rejected at atr={atr} with floor 0; it must be inert."


# --------------------------------------------------------------------------
# B4 — buffers and the trigger candle DO move entry/stop (OD-1/OD-2)
# --------------------------------------------------------------------------


def test_b4_entry_buffer_shifts_entry_by_exactly_buffer_times_atr() -> None:
    """§9 E-01: `entry = reference_level + entry_buffer_atr * atr`.

    With buffers at zero the baseline entry *is* `reference_level`, so a
    buffer of b must shift entry by exactly `b * atr`. This is the
    quantitative form of OD-1's §20-sensitivity: any entry-mechanism
    change moves the denominator of `distance_fraction`.
    """
    atr = syn.DEFAULT_ATR
    baseline = syn.emit_candidate(**{p.ENTRY_BUFFER_ATR_ID: "0"})
    for buffer in ("0.10", "0.25"):
        candidate = syn.emit_candidate(**{p.ENTRY_BUFFER_ATR_ID: buffer})
        expected = baseline.entry_price.to_decimal() + Decimal(buffer) * atr
        assert candidate.entry_price.to_decimal() == expected, (
            f"entry_buffer_atr={buffer} did not shift entry by "
            f"{buffer} x {atr}. §9 E-01's construction has changed."
        )
        assert (
            candidate.stop_price == baseline.stop_price
        ), "the entry buffer moved the stop; §9 S-01 must not depend on it."
        assert _fraction(candidate) != _fraction(baseline), (
            "§20's metric did not respond to an entry change — OD-1 would "
            "then not be §20-sensitive, contradicting the dependency model."
        )


def test_b4_stop_buffer_shifts_stop_by_exactly_buffer_times_atr() -> None:
    """§9 S-01: `stop = L_pb - stop_buffer_atr * atr` (long). Same
    quantitative pin, on the numerator side."""
    atr = syn.DEFAULT_ATR
    baseline = syn.emit_candidate(**{p.STOP_BUFFER_ATR_ID: "0"})
    for buffer in ("0.25", "0.50"):
        candidate = syn.emit_candidate(**{p.STOP_BUFFER_ATR_ID: buffer})
        expected = baseline.stop_price.to_decimal() - Decimal(buffer) * atr
        assert candidate.stop_price.to_decimal() == expected, (
            f"stop_buffer_atr={buffer} did not shift stop by "
            f"{buffer} x {atr}. §9 S-01's construction has changed."
        )
        assert candidate.entry_price == baseline.entry_price
        assert _fraction(candidate) > _fraction(
            baseline
        ), "a wider stop must widen §20's measured fraction."


def test_b4_entry_tracks_the_c04_reference_level() -> None:
    """OD-2's §20-sensitivity, expressed as far as it can be.

    OD-2 changes the *definition* of the trigger (C-04), which is code
    rather than a parameter, so it cannot be swept. What is testable is
    the dependency that makes OD-2 matter: entry derives from the levels
    C-04 compares against, so moving one of them moves entry. Any
    redefinition of C-04 changes that reference and therefore the entry.

    **Divergence recorded here.** §9 E-01 states entry is built from
    `trigger_close_high` = "high of the C-04 trigger candle". The
    implementation instead uses
    `reference_level = max(deepest_pullback_high, previous_candle_high)`
    (`strategy.py`) — the two levels C-04 requires the close to exceed,
    not the triggering candle's own high. In the baseline scenario the
    triggering candle's high is 1906 while entry is 1903, which is
    `max(1903, 1900)`. Raising the deepest-pullback candle's high moves
    entry; raising the triggering candle's own high does not.
    """
    baseline = syn.emit_candidate()
    assert baseline.entry_price.to_decimal() == Decimal("1903.0000"), (
        "baseline entry is no longer max(deepest_pullback_high=1903, "
        "previous_high=1900); the reference-level construction changed."
    )

    # The triggering candle's own high is NOT the reference level.
    trigger_raised = list(syn.LONG_OHLC)
    t_open, _t_high, t_low, t_close = trigger_raised[-1]
    trigger_raised[-1] = (t_open, "1908", t_low, t_close)  # 1906 -> 1908
    assert (
        syn.emit_candidate(ohlc=trigger_raised).entry_price == baseline.entry_price
    ), "entry moved with the triggering candle's high; §9 E-01's literal wording would predict this, but the implementation does not use it."

    # The deepest-pullback candle's high IS part of the reference level.
    ref_raised = list(syn.LONG_OHLC)
    d_open, _d_high, d_low, d_close = ref_raised[6]
    ref_raised[6] = (d_open, "1904", d_low, d_close)  # 1903 -> 1904
    candidate = syn.emit_candidate(ohlc=ref_raised)
    assert candidate.entry_price.to_decimal() == Decimal("1904.0000"), (
        f"raising the deepest-pullback high to 1904 did not move entry "
        f"(got {candidate.entry_price.to_decimal()}). If entry no longer "
        f"derives from C-04's reference levels, OD-2's §20-sensitivity "
        f"classification is wrong."
    )
    assert candidate.stop_price == baseline.stop_price, (
        "the reference level moved the stop; §9 S-01 derives the stop from "
        "the deepest pullback candle's low, not its high."
    )
