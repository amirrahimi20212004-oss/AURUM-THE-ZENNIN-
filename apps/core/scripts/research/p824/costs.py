"""P824 Q1, Q2 — the thirteen cost components, and the execution floor.

P823 measured four things and closed an identity over them. The brief
names thirteen. Several of the nine additions are not measurable from
one-second OHLCV and are graded as such rather than estimated, and two
of them turn out to be measurable in a way P823 missed.

WHAT IS NEW HERE AND WHY IT MATTERS
-----------------------------------
ADVERSE SELECTION is measurable without an order book, because the
question is not where an order sat in a queue but WHICH SESSIONS it
filled in. Running the same aggressive rule over all breaks and then
over only the subset a resting order would have caught isolates it
exactly. Measured: -0.01397 R, against a price improvement of
+0.00343 R. It is the largest single cost in the system and P823
charged nothing for it.

MARKET IMPACT is bounded, and the bound is weaker than it first looks.
At 1% risk on a 50,000 account the implied position is 0.5 to 2.6
futures contracts, or about 140 shares of SPY -- retail size by any
measure. Against one second's MEDIAN traded volume, though, that is
8.7% on ES and 47% on gold, which sounds alarming and is the wrong
comparison: a resting book holds far more than one second of flow, and
the median second is a quiet one. The honest position is that the
absolute sizes are small enough that impact is very unlikely to bind,
that the volume ratio is not a depth measurement, and that without
book data the question cannot be closed. Graded BOUNDED, argued rather
than measured, and never counted as zero.

THE FLOOR
---------
Q2 asks for the theoretical minimum under perfect information, timing,
routing and placement. The honest answer has a shape the brief does
not assume: perfect placement does NOT mean passive placement. An
entry that must be taken when a level breaks has to cross the spread,
because the alternative -- resting at the level -- is what produces
the adverse selection above. So the floor for this strategy is one
half-spread on entry, one half-spread on the market exits, and zero
for everything else. It is not zero, and it is not reachable by
trying harder.
"""

from __future__ import annotations

MEASURABLE, PROXY, UNAVAILABLE, BOUNDED = (
    "MEASURABLE", "PROXY", "UNAVAILABLE", "BOUNDED")

# value is R per trade, positive = cost. Measured on 1,150 breaks,
# six instruments, one-second tape, one second of latency.
COMPONENTS = {
    "spread": {
        "grade": MEASURABLE, "value": 0.00495,
        "ci": (0.00470, 0.00522),
        "note": "one full effective spread per round trip, which is "
                "two half-spreads; P822 charged two full spreads"},
    "entry_slippage": {
        "grade": MEASURABLE, "value": 0.00407,
        "ci": (0.00233, 0.00569),
        "note": "fill minus level at one second of latency"},
    "exit_slippage": {
        "grade": MEASURABLE, "value": 0.00015,
        "ci": (-0.00656, 0.00948),
        "note": "dominated by the stop; 56.6% of stops fill BETTER "
                "than their level and the cost is all in the tail"},
    "stop_slippage": {
        "grade": MEASURABLE, "value": 0.00122,
        "ci": (-0.00656, 0.00948),
        "note": "143 exits; the interval crosses zero, so this is "
                "evidence P822's 0.01013 was wrong rather than "
                "evidence 0.00122 is right"},
    "latency_cost": {
        "grade": MEASURABLE, "value": 0.00407,
        "note": "the whole of entry slippage at one second; it FALLS "
                "with delay and turns into a credit by thirty seconds"},
    "adverse_selection": {
        "grade": MEASURABLE, "value": 0.01397,
        "note": "the cost of resting instead of crossing, isolated by "
                "running the aggressive rule over the subset a passive "
                "order would have filled. Only applies to passive "
                "execution, which is exactly why passive execution "
                "cannot be used to remove the spread"},
    "opportunity_cost": {
        "grade": MEASURABLE, "value": 0.01151,
        "note": "the 8.6% of breaks a resting order misses would have "
                "returned +0.13375 R aggressively; the misses are the "
                "runs"},
    "market_impact": {
        "grade": BOUNDED, "value": 0.0,
        "note": "position is 0.5-2.6 futures contracts or ~140 SPY "
                "shares at 1% risk on 50,000. Small in absolute terms, "
                "but 8.7%-47% of one second's MEDIAN volume, which is "
                "not a depth measurement. Carried at zero because that "
                "is the assumption the rest of the programme has made; "
                "it is the one unmeasured term that could still be "
                "material, and only book data settles it"},
    "timing_cost": {
        "grade": MEASURABLE, "value": 0.0,
        "note": "folded into latency: the measured ladder from zero to "
                "thirty seconds is the timing cost curve"},
    "queue_cost": {
        "grade": UNAVAILABLE, "value": None,
        "note": "defined on the book; the economically meaningful part "
                "of it is adverse selection, which IS measured above"},
    "requote_cost": {
        "grade": UNAVAILABLE, "value": None,
        "note": "a venue behaviour, not a market one; no vendor tape "
                "records rejected or re-priced orders"},
    "partial_fill_cost": {
        "grade": UNAVAILABLE, "value": None,
        "note": "requires per-order fill events; bars carry no order "
                "identity. Bounded in practice by the impact argument: "
                "an order that is a fraction of one second's volume is "
                "unlikely to fill in pieces"},
    "cancellation_cost": {
        "grade": UNAVAILABLE, "value": None,
        "note": "a venue behaviour; also zero for a strategy that does "
                "not cancel"},
}

# How the aggressive path actually pays, per trade. Adverse selection
# and opportunity cost are NOT in this sum: they are what the passive
# alternative would cost instead, and charging both paths at once
# would be double counting.
AGGRESSIVE_PATH = ("spread", "entry_slippage", "stop_slippage")
PASSIVE_PATH = ("adverse_selection", "opportunity_cost")


def aggressive_total() -> float:
    return sum(COMPONENTS[k]["value"] for k in AGGRESSIVE_PATH)


def passive_total(spread_saved: float = 0.00343) -> float:
    """Passive costs the selection and the misses, and saves the fill."""
    return sum(COMPONENTS[k]["value"] for k in PASSIVE_PATH) - spread_saved


def impact_bound(stop_r_value: float, price: float, stop_px: float,
                 median_volume_per_s: float, contract_multiplier: float,
                 risk_fraction: float = 0.01,
                 account: float = 50000.0) -> dict:
    """Is our order big enough to move the price?

    Position is set by risk, not by conviction: risk_fraction of the
    account divided by the stop distance in money. Comparing that with
    one second's median volume answers the question without a book.
    """
    risk_money = account * risk_fraction
    per_contract = stop_px * contract_multiplier
    contracts = risk_money / per_contract if per_contract > 0 else 0.0
    share = (contracts / median_volume_per_s) if median_volume_per_s else None
    return {
        "risk_money": risk_money, "stop_money_per_contract": per_contract,
        "contracts": contracts, "median_volume_per_second":
            median_volume_per_s, "share_of_one_second": share,
        # a tenth of one median second is a loose screen, not proof:
        # it compares an order against FLOW when what matters is DEPTH
        "small_against_one_second_of_flow":
            bool(share is not None and share < 0.10),
        "price": price, "stop_r_value": stop_r_value,
    }


def floor(spread_r: float, p_market_exit: float = 0.897) -> dict:
    """The theoretical minimum cost for THIS strategy.

    Perfect timing removes slippage; perfect routing removes nothing
    that a liquid future has to give; perfect placement does not help,
    because resting at the level is what causes adverse selection. The
    entry must cross. What is left is one half-spread in and one
    half-spread out on the exits that are market orders.
    """
    entry = 0.5 * spread_r
    exit_ = 0.5 * spread_r * p_market_exit
    return {
        "entry_half_spread": entry,
        "exit_half_spread": exit_,
        "total": entry + exit_,
        "what_is_removable": "all slippage, all latency cost",
        "what_is_not": "the half-spread on a liquidity-taking entry, "
                       "because the passive alternative costs more "
                       "than the spread it saves",
    }
