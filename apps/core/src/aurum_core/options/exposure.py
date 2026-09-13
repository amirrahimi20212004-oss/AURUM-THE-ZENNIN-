"""Gamma exposure and positioning structure (M92 Part 9).

READ THIS BEFORE USING ANY NUMBER FROM THIS MODULE.

"Dealer gamma exposure" is not observable. What is observable is open interest
and per-contract gamma. Turning those into a dealer position requires assuming
WHO IS ON WHICH SIDE of every open contract, and no public feed says. The
near-universal convention — dealers are long calls and short puts against
customer flow — is an ASSUMPTION, and it is the entire reason GEX has a sign.

So: `gamma_exposure` returns the conventional quantity, and every result carries
`sign_convention` naming the assumption it rests on. `unsigned_gamma_notional`
returns the same magnitudes without the assumption, for anyone who would rather
have a number that is merely incomplete than one that is quietly wrong.

M92 makes no predictive claim from any of this. Part 9 is accumulation.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from aurum_core.options.contracts import OptionContract

CONTRACT_MULTIPLIER = 100
"""Shares per option contract. 100 for US equity and ETF options."""

DEALER_LONG_CALLS_SHORT_PUTS = "dealer_long_calls_short_puts"
"""The conventional assumption. Not measured; stated so it can be challenged."""


@dataclass(frozen=True, slots=True)
class StrikeExposure:
    strike: Decimal
    call_oi: float
    put_oi: float
    call_gamma_notional: float
    put_gamma_notional: float

    @property
    def total_oi(self) -> float:
        return self.call_oi + self.put_oi

    @property
    def net_gamma_notional(self) -> float:
        """Signed under DEALER_LONG_CALLS_SHORT_PUTS."""
        return self.call_gamma_notional - self.put_gamma_notional

    @property
    def unsigned_gamma_notional(self) -> float:
        return self.call_gamma_notional + self.put_gamma_notional


@dataclass(frozen=True, slots=True)
class ExposureProfile:
    """Per-strike exposure plus the structure features derived from it."""

    underlying: str
    spot: float
    sign_convention: str
    by_strike: tuple[StrikeExposure, ...]
    contracts_used: int
    contracts_skipped_no_gamma: int

    @property
    def net_gamma_notional(self) -> float:
        return sum(s.net_gamma_notional for s in self.by_strike)

    @property
    def unsigned_gamma_notional(self) -> float:
        return sum(s.unsigned_gamma_notional for s in self.by_strike)

    def gamma_walls(self, n: int = 5) -> tuple[StrikeExposure, ...]:
        """Strikes carrying the most gamma, regardless of sign."""
        return tuple(
            sorted(self.by_strike, key=lambda s: -s.unsigned_gamma_notional)[:n]
        )

    def oi_clusters(self, n: int = 5) -> tuple[StrikeExposure, ...]:
        """Strikes carrying the most open interest."""
        return tuple(sorted(self.by_strike, key=lambda s: -s.total_oi)[:n])

    def zero_gamma_crossings(self) -> tuple[Decimal, ...]:
        """Every strike at which cumulative net gamma changes sign.

        Walking strikes upward and accumulating, the cumulative series can cross
        zero several times — deep out-of-the-money strikes carry small, noisy
        contributions that flip the running total near the tails. Reporting all
        crossings keeps that visible instead of hiding it behind one number.
        """
        rows = sorted(self.by_strike, key=lambda s: s.strike)
        out: list[Decimal] = []
        running = 0.0
        for i, s in enumerate(rows):
            nxt = running + s.net_gamma_notional
            if i > 0 and (running > 0) != (nxt > 0):
                out.append(s.strike)
            running = nxt
        return tuple(out)

    def zero_gamma_strike(self) -> Decimal | None:
        """The cumulative-gamma sign change nearest to spot — the "flip point".

        Nearest to spot rather than first: the first crossing walking up from
        the lowest strike is usually tail noise hundreds of points away from any
        traded level. This quantity is a property of the profile under the
        stated sign convention, not a forecast of anything.
        """
        crossings = self.zero_gamma_crossings()
        if not crossings:
            return None
        return min(crossings, key=lambda k: abs(float(k) - self.spot))

    def as_dict(self) -> dict[str, Any]:
        return {
            "underlying": self.underlying,
            "spot": self.spot,
            "sign_convention": self.sign_convention,
            "contracts_used": self.contracts_used,
            "contracts_skipped_no_gamma": self.contracts_skipped_no_gamma,
            "net_gamma_notional": self.net_gamma_notional,
            "unsigned_gamma_notional": self.unsigned_gamma_notional,
            "zero_gamma_strike": (
                None
                if self.zero_gamma_strike() is None
                else str(self.zero_gamma_strike())
            ),
            "zero_gamma_crossings": [str(k) for k in self.zero_gamma_crossings()],
            "gamma_walls": [
                {"strike": str(s.strike), "gamma_notional": s.unsigned_gamma_notional}
                for s in self.gamma_walls()
            ],
            "oi_clusters": [
                {"strike": str(s.strike), "open_interest": s.total_oi}
                for s in self.oi_clusters()
            ],
        }


def build_exposure_profile(
    contracts: Sequence[OptionContract],
    spot: float,
    *,
    underlying: str = "",
    multiplier: int = CONTRACT_MULTIPLIER,
) -> ExposureProfile:
    """Aggregate per-contract gamma and OI into a per-strike profile.

    Gamma notional per contract is `gamma * OI * multiplier * spot^2 * 0.01`,
    i.e. the dollar change in delta-equivalent exposure per 1% move in spot.
    Contracts without a gamma are skipped and counted, never treated as zero.
    """
    calls_oi: dict[Decimal, float] = defaultdict(float)
    puts_oi: dict[Decimal, float] = defaultdict(float)
    calls_g: dict[Decimal, float] = defaultdict(float)
    puts_g: dict[Decimal, float] = defaultdict(float)
    used = skipped = 0

    for c in contracts:
        if c.gamma is None:
            skipped += 1
            continue
        used += 1
        notional = c.gamma * c.open_interest * multiplier * spot * spot * 0.01
        if c.is_call:
            calls_oi[c.strike] += c.open_interest
            calls_g[c.strike] += notional
        else:
            puts_oi[c.strike] += c.open_interest
            puts_g[c.strike] += notional

    strikes = sorted(set(calls_oi) | set(puts_oi))
    return ExposureProfile(
        underlying=underlying or (contracts[0].underlying if contracts else ""),
        spot=spot,
        sign_convention=DEALER_LONG_CALLS_SHORT_PUTS,
        by_strike=tuple(
            StrikeExposure(
                strike=k,
                call_oi=calls_oi[k],
                put_oi=puts_oi[k],
                call_gamma_notional=calls_g[k],
                put_gamma_notional=puts_g[k],
            )
            for k in strikes
        ),
        contracts_used=used,
        contracts_skipped_no_gamma=skipped,
    )
