"""P800 phase 1: the documented edge census, screened by the thing that
actually disqualifies most of it.

**Every row carries a primary citation and, where one exists, the paper
that disputes it.** A census that lists celebrated effects without their
replication failures is a sales brochure. Eight of the twelve families
below carry a named published challenge, and four of those challenges
are in the same journal as the original.

**Sharpe and drawdown are mostly UNKNOWN here, and that is the honest
entry.** The brief asks for typical Sharpe and typical drawdown per
family. Those numbers exist in the literature but they are strategy
implementations rather than properties of an effect, they vary by a
factor of three across papers on the same family, and quoting one from
memory is exactly the failure this repository keeps finding in its own
past work. Where a figure was retrieved with a source it is stated.
Where it was not, the field says UNKNOWN and the row is screened on
what IS known.

**What screens the census is frequency, not evidence quality.** A prop
evaluation is a barrier problem with a 90-day clock. An edge that fires
three times in that window cannot resolve a 6% target against a 4%
limit whatever its Sharpe, because three draws from any distribution
leave the path unresolved when the window shuts. P700 measured this and
it recurs here: the classical literature is almost entirely
monthly-rebalanced, so almost all of it is structurally excluded before
evidence quality is even consulted.

This script measures the frequency cut-off rather than asserting it, by
running the ranked firm's evaluation at each firing frequency.

**Dependency note.** `aurum_core.capital`, a leaf package. No network.
"""

from __future__ import annotations

import json
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Literal, NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p800"

PATHS = 20000
SEED = 20260924
REWARD = Decimal(2)
TRADING_DAYS_IN_WINDOW = 64

Evidence = Literal["VERIFIED", "REPLICATED", "WEAK", "DEAD"]
"""The brief's four classes, defined here so they mean something:

* `VERIFIED`   - replicated out of sample by authors independent of the
  original, and not contradicted by a later published test.
* `REPLICATED` - confirmed in a later study, but with a published
  challenge that has not been resolved.
* `WEAK`       - the original stands, replication is thin or contested.
* `DEAD`       - a published out-of-sample test finds the effect gone.
"""


class Edge(NamedTuple):
    name: str
    family: str
    source: str
    published: int
    original_sample: str
    replication: str
    challenge: str | None
    evidence: Evidence
    sharpe: str
    max_drawdown: str
    asset_classes: str
    holding_period: str
    firings_per_90d: float
    """Firings in a 90-day window. The screening variable."""

    capacity: str
    failure_modes: str
    directional: bool
    """Whether the effect predicts a SIGN. An effect on absolute moves
    cannot be harvested by a stop-and-target trade at any size."""

    futures_available: bool
    """Whether it can be expressed in CME futures, which is what five of
    the six ranked firms offer."""


EDGES: tuple[Edge, ...] = (
    Edge(
        name="Time-series momentum (trend following)",
        family="Trend",
        source=(
            "Moskowitz, Ooi & Pedersen (2012), Journal of Financial "
            "Economics 104(2):228-250"
        ),
        published=2012,
        original_sample="58 liquid futures and forwards, 1965-2009",
        replication=(
            "Hurst, Ooi & Pedersen (2017), Journal of Portfolio Management "
            "44(1):15-29: 67 markets across 4 asset classes, 1880-2016, "
            "positive average returns in EVERY decade and positive in 8 of "
            "the 10 largest 60/40 drawdowns"
        ),
        challenge=(
            "Huang, Li, Wang & Zhou (2020), Journal of Financial Economics "
            "135(3):774-794: asset-by-asset regressions show little "
            "evidence; 47 of 55 assets have t < 1.65, and the strategy "
            "performs about as well as one built on the historical mean"
        ),
        evidence="REPLICATED",
        sharpe="UNKNOWN (not retrieved from the papers)",
        max_drawdown="UNKNOWN",
        asset_classes="futures: commodities, equity indices, bonds, FX",
        holding_period="1 to 12 months",
        firings_per_90d=3.0,
        capacity="very high - the strategy AQR and Man run at scale",
        failure_modes=(
            "sharp reversals at trend turns; long flat periods; the 2010s "
            "underperformance is widely documented"
        ),
        directional=True,
        futures_available=True,
    ),
    Edge(
        name="Cross-sectional momentum",
        family="Momentum",
        source=("Jegadeesh & Titman (1993), Journal of Finance 48(1):65-91"),
        published=1993,
        original_sample="US equities, 1965-1989",
        replication=(
            "one of the most replicated results in finance, across "
            "international markets and asset classes"
        ),
        challenge=(
            "McLean & Pontiff (2016) place it among the 97 predictors "
            "whose returns fall 58% after publication; momentum crashes "
            "are separately documented"
        ),
        evidence="VERIFIED",
        sharpe="UNKNOWN",
        max_drawdown="momentum crashes are severe and documented",
        asset_classes="single-name equities, needs hundreds of names",
        holding_period="3 to 12 months",
        firings_per_90d=3.0,
        capacity="high",
        failure_modes="crashes after market bottoms; crowding",
        directional=True,
        futures_available=False,
    ),
    Edge(
        name="Short-term reversal",
        family="Reversal",
        source="Jegadeesh (1990), Journal of Finance 45(3):881-898",
        published=1990,
        original_sample="US equities, monthly, 1934-1987 and 1965-1989",
        replication=(
            "Lehmann (1990), Quarterly Journal of Economics 105(1):1-28 "
            "finds the same at WEEKLY horizons; the effect is among the "
            "oldest documented"
        ),
        challenge=(
            "the returns are concentrated in small, illiquid names and are "
            "widely reported to be consumed by transaction costs; the "
            "New York Fed's own decomposition (Staff Report 513) attributes "
            "much of it to liquidity provision rather than mispricing"
        ),
        evidence="WEAK",
        sharpe="about 2% per month gross in the original (1990)",
        max_drawdown="UNKNOWN",
        asset_classes="single-name equities",
        holding_period="1 week to 1 month",
        firings_per_90d=13.0,
        capacity="low - concentrated in illiquid names",
        failure_modes=(
            "transaction costs; the effect IS the cost of providing "
            "liquidity, so capturing it means bearing that risk"
        ),
        directional=True,
        futures_available=False,
    ),
    Edge(
        name="Currency carry",
        family="Carry",
        source=(
            "Brunnermeier, Nagel & Pedersen (2009), NBER Macroeconomics "
            "Annual 23:313-347"
        ),
        published=2009,
        original_sample="G10 currency pairs, 1986-2006",
        replication="extensively replicated across currency universes",
        challenge=(
            "Journal of International Financial Markets, Institutions & "
            "Money (2021): performance declines after the 2008 crisis; the "
            "full-sample Sharpe falls to 0.57 after a 20% loss in 2008"
        ),
        evidence="REPLICATED",
        sharpe="0.57 full-sample, post-2008 (retrieved)",
        max_drawdown="-20% in 2008 alone (retrieved)",
        asset_classes="G10 FX, available as CME currency futures",
        holding_period="weeks to months",
        firings_per_90d=3.0,
        capacity="very high",
        failure_modes=(
            "strongly negative skew; crash risk concentrated in exactly "
            "the risk-off episodes that also breach prop drawdowns"
        ),
        directional=True,
        futures_available=True,
    ),
    Edge(
        name="Betting against beta / low volatility",
        family="Risk",
        source=(
            "Frazzini & Pedersen (2014), Journal of Financial Economics 111(1):1-25"
        ),
        published=2014,
        original_sample=(
            "US equities, 20 international equity markets, Treasury bonds, "
            "corporate bonds and futures"
        ),
        replication="replicated across asset classes in the original",
        challenge=(
            "Novy-Marx & Velikov, 'Betting against betting against beta', "
            "Journal of Financial Economics (2022): the factor's "
            "construction, not the beta effect, drives the result"
        ),
        evidence="REPLICATED",
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        asset_classes="equities, bonds, futures",
        holding_period="months",
        firings_per_90d=3.0,
        capacity="high, but requires leverage the prop rules forbid",
        failure_modes=(
            "the entire premise is that leverage-constrained investors bid "
            "up high beta -- harvesting it REQUIRES leverage on low-beta "
            "assets, which a drawdown-limited account cannot carry"
        ),
        directional=True,
        futures_available=True,
    ),
    Edge(
        name="Volatility risk premium",
        family="Volatility",
        source=(
            "Bakshi & Kapadia (2003), Review of Financial Studies 16(2), "
            "delta-hedged gains; Carr & Wu (2009), Review of Financial "
            "Studies 22(3), variance risk premia"
        ),
        published=2003,
        original_sample="index and individual equity options",
        replication=(
            "confirmed by Wu (2011) on OTC variance swaps and by Carr & Wu "
            "on synthetic swaps across several underlyings"
        ),
        challenge=(
            "Carr & Wu (2009) and Driessen et al. (2009) find little "
            "evidence in INDIVIDUAL equities; 'The Decline of the Variance "
            "Risk Premium' (Chicago Fed WP 2025-17) documents its fall"
        ),
        evidence="REPLICATED",
        sharpe="UNKNOWN",
        max_drawdown=(
            "catastrophic left tail by construction - short volatility "
            "loses most of its history in days"
        ),
        asset_classes="listed options and variance swaps",
        holding_period="days to one month",
        firings_per_90d=3.0,
        capacity="moderate",
        failure_modes=(
            "the payoff is short a large left tail, which is precisely the "
            "shape a fixed drawdown limit cannot survive"
        ),
        directional=True,
        futures_available=False,
    ),
    Edge(
        name="Pre-FOMC announcement drift",
        family="Event",
        source="Lucca & Moench (2015), Journal of Finance 70(1):329-371",
        published=2015,
        original_sample=(
            "S&P 500, 8 scheduled FOMC meetings a year, Sept 1994 - Mar 2011"
        ),
        replication="replicated in other major international equity indices",
        challenge=(
            "Kurov, Halova Wolfe & Gilbert (2021), Finance Research Letters "
            "40: the drift essentially disappears after 2015-2016"
        ),
        evidence="DEAD",
        sharpe="+49 bps per event over 24 hours, in the original sample",
        max_drawdown="UNKNOWN",
        asset_classes="equity index futures",
        holding_period="24 hours",
        firings_per_90d=2.0,
        capacity="high",
        failure_modes="arbitraged away after publication",
        directional=True,
        futures_available=True,
    ),
    Edge(
        name="Market intraday momentum",
        family="Intraday",
        source=(
            "Gao, Han, Li & Zhou (2018), Journal of Financial Economics 129(2):394-414"
        ),
        published=2018,
        original_sample=("SPY half-hourly, 1993-2013, plus ten other liquid ETFs"),
        replication=(
            "the original tests ten further ETFs internationally; no "
            "independent out-of-sample replication was located here"
        ),
        challenge=None,
        evidence="WEAK",
        sharpe="UNKNOWN - the paper reports significance, not a per-trade R",
        max_drawdown="UNKNOWN",
        asset_classes="equity index ETFs and futures",
        holding_period="one session (first half-hour predicts the last)",
        firings_per_90d=64.0,
        capacity="high",
        failure_modes=(
            "stronger on volatile and high-volume days, which means the "
            "signal concentrates where the spread is widest"
        ),
        directional=True,
        futures_available=True,
    ),
    Edge(
        name="Scheduled macro release volatility expansion",
        family="Event",
        source="Aurum M108/M109 - measured here, not imported",
        published=2026,
        original_sample=(
            "87 08:30 ET US releases against BTC/USD; 28 tier-A releases "
            "against EUR/USD, train and test windows separated"
        ),
        replication=(
            "alive in every measured half-year on all four continuously "
            "traded instruments, and fading in all four"
        ),
        challenge=(
            "M108 itself: signed excess at one minute is -0.05 to +0.82 bps "
            "against absolute moves of 3.8 to 12.0 bps -- the effect has "
            "NO DIRECTION. M109 grades it DECAYING, half-life 6.3 minutes"
        ),
        evidence="VERIFIED",
        sharpe="n/a - a volatility effect, not a return effect",
        max_drawdown="n/a",
        asset_classes="FX, gold, crypto; expressible in CME FX futures",
        holding_period="1 to 60 minutes",
        firings_per_90d=21.0,
        capacity="UNKNOWN",
        failure_modes=(
            "no directional content; needs a long-volatility, flat-delta "
            "structure that none of the six firms offers"
        ),
        directional=False,
        futures_available=True,
    ),
    Edge(
        name="Turn-of-the-month / calendar seasonality",
        family="Seasonality",
        source=(
            "long-documented in the seasonality literature; no single "
            "primary citation was retrieved for this milestone"
        ),
        published=0,
        original_sample="NOT RETRIEVED",
        replication="NOT RETRIEVED",
        challenge=None,
        evidence="WEAK",
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        asset_classes="equity indices",
        holding_period="days around the month boundary",
        firings_per_90d=3.0,
        capacity="UNKNOWN",
        failure_modes="UNKNOWN",
        directional=True,
        futures_available=True,
    ),
    Edge(
        name="Day-of-week seasonality (Friday)",
        family="Seasonality",
        source="Aurum M105 census, signal F_dow_fri at a 1-day horizon",
        published=2026,
        original_sample="13 instruments, 2,513 observations",
        replication="none - it is one cell of a 145-cell census",
        challenge=(
            "M105's own verdict: CANDIDATE, meaning it survives its own "
            "rotation null at p=0.0099 and NOT the family Bonferroni bar "
            "of 0.000345. In a family of 145 at alpha 0.05, about seven "
            "cells clear their own null by chance"
        ),
        evidence="WEAK",
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        asset_classes="FX, metals, equity ETFs, crypto",
        holding_period="1 day",
        firings_per_90d=13.0,
        capacity="UNKNOWN",
        failure_modes="almost certainly multiplicity",
        directional=True,
        futures_available=True,
    ),
    Edge(
        name="Mean-reversion stretch at 20 days",
        family="Reversal",
        source="Aurum M105 census, signal B_meanrev_stretch at 20 days",
        published=2026,
        original_sample="13 instruments, 2,513 observations, 2,149 trades",
        replication="none",
        challenge=(
            "same as above: CANDIDATE at p=0.0099 against a family bar of "
            "0.000345, and its 10.04 bps net economic edge is measured "
            "against an 85.05 bps baseline"
        ),
        evidence="WEAK",
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        asset_classes="FX, metals, equity ETFs, crypto",
        holding_period="20 days",
        firings_per_90d=3.0,
        capacity="UNKNOWN",
        failure_modes="multiplicity",
        directional=True,
        futures_available=True,
    ),
)

# The ranked firm's evaluation, from p800/firms.py: FundedNext Rapid Pro
# 50K, a 6% target against a 4% end-of-day trailing limit that locks at
# the starting balance.
RANKED_FIRM = AccountRules(
    name="FundedNext Rapid Pro 50K",
    account_size=Decimal(50000),
    fee=Decimal(0),
    profit_target_pct=Decimal("0.06"),
    max_drawdown_pct=Decimal("0.04"),
    daily_drawdown_pct=None,
    trailing_drawdown=True,
    trailing_end_of_day=True,
    trailing_locks_at_start=True,
    min_trading_days=1,
    max_days=None,
    profit_split=Decimal("0.90"),
    evidence="VENDOR_PUBLISHED",
)

RISK_GRID = ("0.0025", "0.005", "0.0075", "0.01")


def frequency_screen(firings: int) -> tuple[str, float, float]:
    """Pass probability at the ranked firm when an edge fires `firings`
    times in the window, at zero edge and the best sizing in the grid.

    One trade per simulated day, so a simulated day IS a firing.
    """
    best = ("", -1.0, 1.0)
    rules = replace(RANKED_FIRM, max_days=max(1, firings), min_trading_days=0)
    for risk in RISK_GRID:
        profile = TradeProfile(
            win_rate=Decimal(1) / (Decimal(1) + REWARD),
            reward_risk=REWARD,
            risk_pct=Decimal(risk),
            trades_per_day=1,
        )
        outcome = simulate_challenge(rules, profile, paths=PATHS, seed=SEED)
        p = outcome.passed / PATHS
        if p > best[1]:
            best = (risk, p, outcome.expired / PATHS)
    return best


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    print("=" * 92)
    print("P800 PHASE 1 - DOCUMENTED EDGE CENSUS")
    print("=" * 92)
    by_class: dict[str, int] = {}
    for edge in EDGES:
        by_class[edge.evidence] = by_class.get(edge.evidence, 0) + 1
    print(f"  {len(EDGES)} families registered")
    for name in ("VERIFIED", "REPLICATED", "WEAK", "DEAD"):
        print(f"    {name:<12} {by_class.get(name, 0)}")
    disputed = sum(1 for e in EDGES if e.challenge is not None)
    print(f"  with a named published challenge: {disputed}")
    print()
    print(f"{'edge':<42}{'class':<12}{'fires/90d':>11}{'futures':>9}{'signed':>8}")
    print("-" * 92)
    for edge in sorted(EDGES, key=lambda e: -e.firings_per_90d):
        print(
            f"{edge.name[:41]:<42}{edge.evidence:<12}"
            f"{edge.firings_per_90d:>11.0f}"
            f"{('yes' if edge.futures_available else 'NO'):>9}"
            f"{('yes' if edge.directional else 'NO'):>8}"
        )

    print()
    print("=" * 92)
    print("THE FREQUENCY CUT-OFF, MEASURED RATHER THAN ASSERTED")
    print("=" * 92)
    print("  A prop evaluation is a barrier problem on a 90-day clock. Below,")
    print("  the ranked firm's 6%-against-4% evaluation is run at each firing")
    print("  frequency, at ZERO edge and the best sizing available, so what is")
    print("  shown is what frequency alone buys.")
    print()
    print(f"{'fires/90d':>11}{'best risk':>11}{'P(pass)':>10}{'expired':>10}")
    print("-" * 92)
    screen: list[dict[str, object]] = []
    for firings in (2, 3, 6, 13, 21, 32, 64, 128):
        risk, p, expired = frequency_screen(firings)
        screen.append(
            {
                "firings_per_90d": firings,
                "best_risk": risk,
                "pass_probability": round(p, 4),
                "expired_share": round(expired, 4),
            }
        )
        print(f"{firings:>11}{risk:>11}{p:>10.4f}{expired:>10.3f}")
    print()
    viable = [row for row in screen if float(str(row["pass_probability"])) >= 0.10]
    cutoff = min(int(str(r["firings_per_90d"])) for r in viable) if viable else None
    print(f"  Lowest frequency reaching a 10% pass probability: {cutoff} firings")
    print("  Read the expired column with it: below the cut-off the paths are")
    print("  not failing, they are UNRESOLVED when the window shuts, which is")
    print("  a different problem from a bad edge and has a different remedy.")

    print()
    print("=" * 92)
    print("WHAT SURVIVES ALL THREE SCREENS")
    print("=" * 92)
    print("  (1) fires often enough to resolve the barrier")
    print("  (2) predicts a DIRECTION, not a magnitude")
    print("  (3) is expressible in CME futures, which is what 5 of 6 firms offer")
    print()
    survivors: list[Edge] = []
    for edge in EDGES:
        reasons = []
        if cutoff is not None and edge.firings_per_90d < cutoff:
            reasons.append(f"fires {edge.firings_per_90d:.0f}x, below {cutoff}")
        if not edge.directional:
            reasons.append("no directional content")
        if not edge.futures_available:
            reasons.append("not available in futures")
        if edge.evidence == "DEAD":
            reasons.append("published out-of-sample test finds it gone")
        if reasons:
            print(f"  OUT  {edge.name[:44]:<46} {'; '.join(reasons)}")
        else:
            survivors.append(edge)
    print()
    for edge in survivors:
        print(f"  IN   {edge.name}")
        print(f"         {edge.source}")
        print(f"         class {edge.evidence}, fires {edge.firings_per_90d:.0f}x")
        print(f"         failure modes: {edge.failure_modes}")
    print()
    print(f"  SURVIVORS: {len(survivors)} of {len(EDGES)}")

    payload = {
        "edges": [e._asdict() for e in EDGES],
        "class_counts": by_class,
        "with_published_challenge": disputed,
        "frequency_screen": screen,
        "frequency_cutoff": cutoff,
        "survivors": [e.name for e in survivors],
        "screens": (
            "fires often enough to resolve the barrier; predicts a "
            "direction; expressible in CME futures; not DEAD"
        ),
    }
    path = OUT / "census.json"
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
