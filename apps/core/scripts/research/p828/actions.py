"""P828 — the action space, and the one rule that keeps it honest.

THE PREMISE BEING TESTED
------------------------
P827 found that thirty-four reference markets add nothing to the
instrument's own opening range. P825 found that apparent payout
improvements collapse under pipeline placebos. Together they put the
programme's founding assumption -- more information gives better
outcomes -- under real doubt, and raise the alternative: that the
bottleneck is not what is known but what is DONE with it.

So this milestone holds information fixed and varies the action.

THE TRAP THAT WOULD MAKE ALL OF THIS WORTHLESS
----------------------------------------------
The brief asks, for every historical trade, "what would have happened
if a different valid action had been taken?" and then defines

    regret = best possible action - actual action

Computed that way, per trade, with hindsight, regret is the maximum of
two hundred and fifty-two random variables minus one of them. It is
large and positive by construction, on real data and on coin flips
alike. P825 destroyed exactly this shape of claim: ranking trades by
realised outcome is a tautology, and so is ranking ACTIONS by realised
outcome.

Both numbers are therefore produced and never conflated:

  ORACLE REGRET     the per-trade hindsight maximum. An upper bound on
                    what any decision rule could ever reach, and
                    unattainable by construction. Useful only as a
                    ceiling, and as the thing a placebo must also
                    reach before the ceiling means anything.
  COMMITTED REGRET  one policy, chosen on a fit period, applied
                    unchanged to every trade in a held-out period.
                    This is the only number a trader can collect.

The gap between them is itself a finding: it says how much of
"action intelligence" is hindsight.

THE AXES
--------
Entry, stop and exit act on the tape and are resolved by the engine.
Sizing and filters act on the resulting R series and are applied
afterwards, which is not a shortcut but a fact about the problem: a
size multiplier cannot change which bar a stop was touched on.

THE INCUMBENT
-------------
Everything is measured against the rule the programme actually has,
reconstructed exactly as P822 ran it:

    30-minute opening range, immediate stop-order entry at the edge,
    stop at 1.5x the range width, target at 1R, exit at the close,
    sixteen non-FX instruments, no FOMC days.

Note the target: ONE R, not the 2R of P815's reference. That matters
for the exit axis, because it means the incumbent is already cutting
its winners at the stop distance.
"""

from __future__ import annotations

# --- the incumbent, exactly as P822 ran it -------------------------
OR_BARS = 6              # 30 minutes at five-minute bars
STOP_MULT = 1.5          # stop distance as a multiple of the range
TARGET_R = 1.0           # the incumbent takes profit at one R
LAST_BAR = 77            # the session close
ENTRY_CUTOFF = 77        # a break after this is not taken

INCUMBENT = {"entry": "immediate", "stop": "or_1.5", "exit": "target_1R",
             "size": "fixed", "filter": "none"}

# --- ENTRY: when to get in -----------------------------------------
# Each is a rule for turning "the range broke" into a fill. The
# engine's own entry logics cover five of the brief's seven; "fade"
# and "probabilistic" are built here because they are not breakout
# rules at all.
ENTRY_POLICIES = {
    "immediate":   "stop order resting at the range edge, P804's rule",
    "retest":      "wait for price to come back to the edge after the break",
    "acceptance":  "wait for a bar to CLOSE beyond the edge",
    "multiclose":  "wait for two consecutive closes beyond the edge",
    "volume":      "take the break only if its bar carries 1.5x the "
                   "range's mean volume -- LOOK-AHEAD: the volume is "
                   "not known until the bar closes, but the fill is "
                   "at the edge, intrabar",
    "micro":       "take the break only if its bar closes in the outer "
                   "third of its own range -- LOOK-AHEAD, same reason, "
                   "and this one is the largest apparent result in the "
                   "milestone",
    "volume_next": "the honest form of `volume`: read the bar's volume "
                   "at its close, enter at the NEXT bar's open",
    "micro_next":  "the honest form of `micro`: read the close location "
                   "at the bar's close, enter at the NEXT bar's open. "
                   "Both variants are carried so the size of the "
                   "look-ahead is measurable across the whole grid "
                   "rather than asserted in one place",
    "fade":        "take the OPPOSITE side of the break -- the direct "
                   "negation of the strategy's premise, included "
                   "because a rule whose negation also works is not a "
                   "rule",
    "delay_15m":   "wait three bars after the break, then enter at market",
    "delay_30m":   "wait six bars after the break, then enter at market",
}

# --- STOP: where the risk sits -------------------------------------
# Stop distance sets risk AND cost together -- P820's burden identity,
# R lost per basis point = entry / stop width / 1e4 -- so a wider stop
# is not simply more risk. It is less cost per R and fewer stop-outs,
# paid for with a smaller R per point of move.
STOP_POLICIES = {
    "or_0.5": ("or", 0.5), "or_0.75": ("or", 0.75),
    "or_1.0": ("or", 1.0), "or_1.5": ("or", 1.5),
    "or_2.0": ("or", 2.0), "or_3.0": ("or", 3.0),
    "atr_1.0": ("atr", 1.0), "atr_2.0": ("atr", 2.0),
    "vol_1.0": ("vol", 1.0), "vol_2.0": ("vol", 2.0),
    "struct": ("struct", 1.0),
}

# --- EXIT: when to get out -----------------------------------------
EXIT_POLICIES = {
    "target_0.5R": ("target", 0.5), "target_1R": ("target", 1.0),
    "target_1.5R": ("target", 1.5), "target_2R": ("target", 2.0),
    "target_3R": ("target", 3.0), "target_4R": ("target", 4.0),
    "close": ("target", 1e9),
    "time_60m": ("time", 12), "time_120m": ("time", 24),
    "time_240m": ("time", 48),
    "trail_1R": ("trail", 1.0), "trail_1.5R": ("trail", 1.5),
    "trail_2R": ("trail", 2.0),
    "breakeven_1R": ("breakeven", 1.0),
    "partial_1R_run": ("partial", 1.0),
    "partial_1R_2R": ("partial2", 1.0),
}

# --- SIZING: how much ----------------------------------------------
# Applied to the R series, because size cannot move a stop fill.
SIZE_POLICIES = (
    "fixed", "vol_scaled", "inv_vol", "confidence", "kelly_full",
    "kelly_half", "kelly_quarter", "drawdown_adaptive", "regime_adaptive",
)

# --- FILTERS: whether to trade at all ------------------------------
FILTER_POLICIES = (
    "none", "vol_high", "vol_low", "liquidity", "confidence",
    "no_crisis", "wide_range", "narrow_range",
)


def space_size() -> dict[str, int]:
    """The enumerated action space, and why it is factorised.

    Entry x stop x exit resolve on the tape and must be simulated.
    Sizing and filters are transformations of the resulting R series,
    so they multiply the REPORTING space without multiplying the
    simulation. Pretending otherwise would cost a thousandfold and buy
    nothing.
    """
    tape = len(ENTRY_POLICIES) * len(STOP_POLICIES) * len(EXIT_POLICIES)
    return {
        "entry": len(ENTRY_POLICIES), "stop": len(STOP_POLICIES),
        "exit": len(EXIT_POLICIES), "size": len(SIZE_POLICIES),
        "filter": len(FILTER_POLICIES),
        "simulated_on_tape": tape,
        "full_action_space": tape * len(SIZE_POLICIES) * len(FILTER_POLICIES),
    }
