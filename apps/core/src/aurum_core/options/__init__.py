"""Options participant layer (M92 Part 9).

Nightly accumulation of option open interest and greeks, because open interest
is a stock that is only published as a daily snapshot: miss a day and that day
is gone. Collection is the point; nothing here makes a predictive claim.

Source note, established by measurement in M92:

    LSE `/options/chain`   greeks yes, OPEN INTEREST NO, bid/ask size NO, and
                           the snapshot returned is stale (every expiry already
                           passed, capped at 5,000 rows).
    LSE `/options/flow`    live trade-level tape with greeks, but still no open
                           interest.
    CBOE delayed quotes    open interest YES, bid/ask size YES, greeks YES,
                           current timestamp. This is the source used.

CBOE is therefore the collector's source for open interest, and LSE
`/options/flow` remains available as a supplementary live tape.
"""

from aurum_core.options.contracts import OptionContract
from aurum_core.options.exposure import (
    CONTRACT_MULTIPLIER,
    DEALER_LONG_CALLS_SHORT_PUTS,
    ExposureProfile,
    StrikeExposure,
    build_exposure_profile,
)
from aurum_core.options.recorder import CBOE_UNDERLYINGS, OptionChainRecorder

__all__ = [
    "CBOE_UNDERLYINGS",
    "CONTRACT_MULTIPLIER",
    "DEALER_LONG_CALLS_SHORT_PUTS",
    "ExposureProfile",
    "OptionChainRecorder",
    "OptionContract",
    "StrikeExposure",
    "build_exposure_profile",
]
