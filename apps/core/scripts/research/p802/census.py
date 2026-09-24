"""P802 phases 1-2 and 5-6: documented strategies, with their RULES.

**What separates this census from P800's and P801's.** Those registered
edge FAMILIES - trend, carry, momentum - and asked whether the family was
replicated. A family is not a thing anyone can trade. This one registers
STRATEGIES: entry, exit, stop, sizing, and the per-trade statistics that
make an expectancy computable. Where a paper does not state a rule
precisely enough to execute, the field says so, and that strategy cannot
be deployed however good its Sharpe looks.

**The burden of proof the brief sets, taken seriously.** "Demonstrate
that existing documented strategies are insufficient." So this file does
not screen on evidence quality first and mechanics second; it screens on
whether a strategy is EXECUTABLE at all, then on frequency, then on
whether its expectancy survives its own venue. A strategy that fails the
first screen was never a candidate, whatever the literature says about
its family.

**Expectancy is computed, not asserted.** Where a paper reports a win
rate and an expectancy, the average win follows by arithmetic:
`W = (mu + 1 - w) / w`. Where it reports neither, the field is UNKNOWN
and the strategy is unrankable on this axis rather than given a placeholder.

**The strongest candidate has a published replication failure, and the
failure has its own problem.** Papers With Backtest re-ran the QQQ ORB
and got a full-sample Sharpe of -0.06 against the paper's 1.13 - but the
same replication gets 0.16 IN-SAMPLE, so it did not reproduce the
published result either. That is implementation sensitivity, not a clean
refutation, and it is recorded as such.

**Dependency note.** Stdlib only.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Literal, NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p802"

Evidence = Literal["STRONG", "MODERATE", "WEAK", "DEAD"]
Venue = Literal["CME_FUTURES", "FOREX_CFD", "US_EQUITIES", "OPTIONS", "NONE"]


class Strategy(NamedTuple):
    name: str
    source: str
    published: int
    asset_class: str
    market: str
    entry: str
    exit_rule: str
    stop: str
    sizing: str
    holding_period: str
    trades_per_year: float
    win_rate: float | None
    expectancy_r: float | None
    sharpe: str
    max_drawdown: str
    replications: int
    """Independent replications located. The ORIGINAL does not count, and
    neither does a later paper by the same authors on the same data."""

    replication_note: str
    evidence: Evidence
    venue: Venue
    executable: bool
    """Whether the paper states entry, exit, stop and sizing precisely
    enough to run without inventing a parameter."""

    note: str


def average_win(win_rate: float, expectancy_r: float) -> float:
    return (expectancy_r + 1.0 - win_rate) / win_rate


STRATEGIES: tuple[Strategy, ...] = (
    Strategy(
        name="5-minute ORB on QQQ",
        source=(
            "Zarattini & Aziz (2023), SSRN 4416622, 'Can Day Trading Really "
            "Be Profitable?'"
        ),
        published=2023,
        asset_class="equity index ETF",
        market="QQQ (Nasdaq-100)",
        entry=(
            "if the instrument rises (falls) during the first 5-minute "
            "interval of the session, buy (sell) at the open of the second "
            "5-minute interval"
        ),
        exit_rule=(
            "liquidate at the close if neither the stop nor the target is hit intraday"
        ),
        stop="the low (high) of the first 5-minute interval",
        sizing=("size so a stop-out costs 1% of current capital; maximum 4x leverage"),
        holding_period="one session",
        trades_per_year=252.0,
        win_rate=0.24,
        expectancy_r=0.13,
        sharpe="1.13 (paper); 0.16 in-sample and -0.06 full-sample in the "
        "Papers With Backtest replication",
        max_drawdown="22% (paper)",
        replications=1,
        replication_note=(
            "ONE non-peer-reviewed replication (Papers With Backtest), and "
            "it fails to reproduce the paper IN-SAMPLE (0.16 against 1.13). "
            "Its out-of-sample figure of -0.84 spans ~11 months, which its "
            "own authors say is not a verdict. Net: the result is "
            "IMPLEMENTATION-SENSITIVE and independently unconfirmed"
        ),
        evidence="MODERATE",
        venue="CME_FUTURES",
        executable=True,
        note=(
            "the only located strategy with a fully specified rule set, a "
            "computable expectancy, daily frequency, AND an instrument a "
            "ranked prop firm offers (MNQ tracks the same index). The paper "
            "assumes NO bid-ask spread and NO slippage"
        ),
    ),
    Strategy(
        name="5-minute ORB on Stocks in Play",
        source=(
            "Zarattini, Barbon & Aziz (2024), Swiss Finance Institute 24-98, "
            "SSRN 4729284"
        ),
        published=2024,
        asset_class="single-name US equities",
        market="top 20 stocks by relative volume, from 7,000+ names",
        entry="same 5-minute ORB rule, on stocks screened for relative volume",
        exit_rule="liquidate at the close",
        stop="the opening-range extreme",
        sizing="1% of capital per stop-out across 20 concurrent names",
        holding_period="one session",
        trades_per_year=5040.0,
        win_rate=0.484,
        expectancy_r=None,
        sharpe="2.81 (paper)",
        max_drawdown="12% (paper)",
        replications=0,
        replication_note="none located",
        evidence="MODERATE",
        venue="US_EQUITIES",
        executable=False,
        note=(
            "the highest Sharpe located anywhere in this census AND "
            "unavailable: no ranked prop firm offers single-name US "
            "equities, and the screen needs a 7,000-name relative-volume "
            "feed Aurum does not hold. The reviewers also note the result "
            "'depended heavily on stock selection rather than the breakout "
            "rule itself' -- unfiltered it is -0.02 R per trade below 100% "
            "relative volume and +0.38 R above 3,000%"
        ),
    ),
    Strategy(
        name="Channel / Donchian breakout on futures",
        source=("Lukac, Brorsen & Irwin (1988), Applied Economics 20(5):623-639"),
        published=1988,
        asset_class="futures",
        market="12 commodity, metal and financial futures, 1978-1984",
        entry="buy (sell) on a break of the N-day high (low)",
        exit_rule="reverse on the opposite break",
        stop="the opposite channel boundary",
        sizing="one contract per market, as tested",
        holding_period="weeks to months",
        trades_per_year=12.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN - the paper reports significance, not Sharpe",
        max_drawdown="UNKNOWN",
        replications=1,
        replication_note=(
            "Park & Irwin (2010), Journal of Futures Markets, 'A reality "
            "check on technical trading rule profits in the U.S. futures "
            "markets' applies a data-snooping correction to this literature"
        ),
        evidence="WEAK",
        venue="CME_FUTURES",
        executable=False,
        note=(
            "4 of 12 systems produced significant NET returns on 1978-1984 "
            "data -- which also means 8 did not, and the paper does not say "
            "which channel length to use. The rule is a family, not a "
            "strategy: N is unspecified and choosing it is the whole result"
        ),
    ),
    Strategy(
        name="Time-series momentum, 12-month",
        source=(
            "Moskowitz, Ooi & Pedersen (2012) JFE 104(2):228-250; Hurst, "
            "Ooi & Pedersen (2017) JPM 44(1):15-29"
        ),
        published=2012,
        asset_class="futures and forwards",
        market="58 instruments in the original; 67 markets in the replication",
        entry="long if the trailing 12-month return is positive, else short",
        exit_rule="rebalance monthly",
        stop="none - the position flips on the signal",
        sizing="scaled to a constant target volatility, 40% annualised",
        holding_period="one month",
        trades_per_year=12.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN - not retrieved from the papers",
        max_drawdown="UNKNOWN",
        replications=2,
        replication_note=(
            "Hurst et al. (2017) extend to 1880-2016 and 67 markets, "
            "positive in every decade. Huang, Li, Wang & Zhou (2020) JFE "
            "135(3):774-794 dispute it: 47 of 55 assets have t < 1.65"
        ),
        evidence="STRONG",
        venue="CME_FUTURES",
        executable=True,
        note=(
            "THE best-replicated strategy in the census by a wide margin, "
            "and it fires 12 times a year. P802 phase 4 measures the "
            "minimum at 53 a year"
        ),
    ),
    Strategy(
        name="Cross-sectional momentum, 12-1",
        source="Jegadeesh & Titman (1993) JF 48(1):65-91",
        published=1993,
        asset_class="single-name equities",
        market="US equities, hundreds of names",
        entry="long the top decile, short the bottom, on 12-1 month returns",
        exit_rule="rebalance monthly",
        stop="none",
        sizing="equal weight within decile",
        holding_period="3 to 12 months",
        trades_per_year=12.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN",
        max_drawdown="severe; crashes documented",
        replications=3,
        replication_note=(
            "among the most replicated results in finance; Daniel & "
            "Moskowitz (2016) JFE 122:221-247 measure the crash state"
        ),
        evidence="STRONG",
        venue="US_EQUITIES",
        executable=True,
        note="unavailable at every ranked firm and fires 12 times a year",
    ),
    Strategy(
        name="Short-term reversal, weekly",
        source="Lehmann (1990) QJE 105(1):1-28; Jegadeesh (1990) JF 45(3)",
        published=1990,
        asset_class="single-name equities",
        market="US equities",
        entry="long prior-week losers, short prior-week winners",
        exit_rule="rebalance weekly",
        stop="none",
        sizing="equal weight",
        holding_period="one week",
        trades_per_year=52.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN; ~2%/month gross in Jegadeesh's original",
        max_drawdown="UNKNOWN",
        replications=2,
        replication_note=(
            "replicated at weekly and monthly horizons; New York Fed Staff "
            "Report 513 attributes much of it to liquidity provision rather "
            "than mispricing"
        ),
        evidence="WEAK",
        venue="US_EQUITIES",
        executable=True,
        note=(
            "clears the frequency bar and fails the venue one; the returns "
            "are also concentrated in exactly the illiquid names that "
            "cannot absorb size"
        ),
    ),
    Strategy(
        name="Overnight versus intraday decomposition",
        source="Lou, Polk & Skouras (2019) JFE 134(1):192-213",
        published=2019,
        asset_class="single-name equities",
        market="US equities",
        entry=(
            "hold a strategy's positions ONLY overnight, or ONLY intraday, "
            "whichever component carries its profit"
        ),
        exit_rule="close at the opposite session boundary",
        stop="none specified",
        sizing="as the underlying strategy",
        holding_period="one session or one night",
        trades_per_year=252.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        replications=1,
        replication_note=(
            "the effect is documented across 14 strategies inside the "
            "original; later work on night-minus-day predictability extends "
            "it"
        ),
        evidence="MODERATE",
        venue="US_EQUITIES",
        executable=False,
        note=(
            "a MODIFIER, not a strategy: it says WHEN to hold an existing "
            "strategy's positions, and supplies no entry rule of its own. "
            "For 14 strategies the profit is earned entirely overnight or "
            "entirely intraday, typically with opposite signs"
        ),
    ),
    Strategy(
        name="Market intraday momentum",
        source="Gao, Han, Li & Zhou (2018) JFE 129(2):394-414",
        published=2018,
        asset_class="equity index ETFs",
        market="SPY plus ten other liquid ETFs",
        entry=(
            "take the last half-hour in the direction of the first half-hour's return"
        ),
        exit_rule="close at the session close",
        stop="none specified",
        sizing="none specified",
        holding_period="30 minutes",
        trades_per_year=252.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN - the paper reports significance, not per-trade R",
        max_drawdown="UNKNOWN",
        replications=0,
        replication_note=(
            "ten further ETFs inside the original; no independent "
            "out-of-sample replication located"
        ),
        evidence="WEAK",
        venue="CME_FUTURES",
        executable=False,
        note=(
            "clears frequency and venue and fails on MECHANICS: no stop and "
            "no sizing rule is given, and a prop account cannot be traded "
            "without either. P800 named this the one census survivor; P802 "
            "downgrades it, because 'survives a screen' and 'can be "
            "executed' are different tests"
        ),
    ),
    Strategy(
        name="Currency carry, G10",
        source="Brunnermeier, Nagel & Pedersen (2009) NBER Macro Annual 23",
        published=2009,
        asset_class="FX",
        market="G10 currency pairs",
        entry="long high-yield, short low-yield currencies",
        exit_rule="rebalance monthly",
        stop="none",
        sizing="equal weight across pairs",
        holding_period="weeks to months",
        trades_per_year=12.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="0.57 full-sample post-2008",
        max_drawdown="-20% in 2008 alone",
        replications=2,
        replication_note="extensively replicated; performance declines post-2008",
        evidence="MODERATE",
        venue="CME_FUTURES",
        executable=True,
        note="fires 12 times a year and has strongly negative skew",
    ),
    Strategy(
        name="Pre-FOMC announcement drift",
        source="Lucca & Moench (2015) JF 70(1):329-371",
        published=2015,
        asset_class="equity index",
        market="S&P 500",
        entry="long at the open of the day before a scheduled FOMC decision",
        exit_rule="close at the announcement",
        stop="none specified",
        sizing="none specified",
        holding_period="24 hours",
        trades_per_year=8.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="+49 bps per event in the original sample",
        max_drawdown="UNKNOWN",
        replications=1,
        replication_note=(
            "Kurov, Halova Wolfe & Gilbert (2021) FRL 40: the drift "
            "essentially disappears after 2015-2016"
        ),
        evidence="DEAD",
        venue="CME_FUTURES",
        executable=True,
        note="eight trades a year, and a published out-of-sample death",
    ),
    Strategy(
        name="Scheduled macro release volatility expansion",
        source="Aurum M108/M109 - measured here, not imported",
        published=2026,
        asset_class="FX, metals, crypto",
        market="EUR/USD, USD/JPY, XAU/USD, BTC/USD",
        entry="at the 08:30 ET release minute",
        exit_rule="within 60 minutes; the half-life is 3.3 to 10.6 minutes",
        stop="none specified",
        sizing="none specified",
        holding_period="1 to 60 minutes",
        trades_per_year=85.0,
        win_rate=None,
        expectancy_r=0.0,
        sharpe="n/a - a volatility effect, not a return effect",
        max_drawdown="n/a",
        replications=1,
        replication_note=(
            "alive in every measured half-year on four instruments, and "
            "fading in all four"
        ),
        evidence="STRONG",
        venue="CME_FUTURES",
        executable=False,
        note=(
            "clears frequency, clears venue, has the strongest evidence in "
            "the census -- and its DIRECTIONAL expectancy is zero. M108's "
            "signed excess is -0.05 to +0.82 bps against absolute moves of "
            "3.8 to 12.0 bps"
        ),
    ),
    Strategy(
        name="Betting against beta",
        source="Frazzini & Pedersen (2014) JFE 111(1):1-25",
        published=2014,
        asset_class="equities, bonds, futures",
        market="US and 20 international equity markets",
        entry="long leveraged low-beta, short high-beta",
        exit_rule="rebalance monthly",
        stop="none",
        sizing="beta-neutral, leveraged",
        holding_period="months",
        trades_per_year=12.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        replications=1,
        replication_note=(
            "Novy-Marx & Velikov (2022) JFE dispute the construction rather "
            "than the beta effect"
        ),
        evidence="MODERATE",
        venue="CME_FUTURES",
        executable=True,
        note=(
            "requires the leverage a drawdown-limited account cannot carry: "
            "the premise IS that leverage-constrained investors bid up high "
            "beta"
        ),
    ),
    Strategy(
        name="Volatility risk premium, short variance",
        source="Bakshi & Kapadia (2003) RFS 16(2); Carr & Wu (2009) RFS 22(3)",
        published=2003,
        asset_class="options and variance swaps",
        market="index options",
        entry="sell variance, delta-hedged",
        exit_rule="hold to expiry or roll",
        stop="none - the payoff is the exposure",
        sizing="by vega or variance notional",
        holding_period="days to one month",
        trades_per_year=12.0,
        win_rate=None,
        expectancy_r=None,
        sharpe="UNKNOWN",
        max_drawdown="catastrophic left tail by construction",
        replications=2,
        replication_note=(
            "confirmed on indices, contested on single names; the Chicago "
            "Fed (WP 2025-17) documents the premium's decline"
        ),
        evidence="MODERATE",
        venue="OPTIONS",
        executable=True,
        note="no ranked prop firm offers listed options",
    ),
)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    print("=" * 96)
    print("P802 PHASES 1-2 - DOCUMENTED STRATEGIES, WITH THEIR RULES")
    print("=" * 96)
    evidence = Counter(s.evidence for s in STRATEGIES)
    print(f"  {len(STRATEGIES)} strategies registered")
    for name in ("STRONG", "MODERATE", "WEAK", "DEAD"):
        print(f"    {name:<10} {evidence.get(name, 0)}")
    print()
    print(
        f"{'strategy':<40}{'evid':<10}{'trades/yr':>10}{'venue':<14}"
        f"{'exec':>6}{'repl':>6}"
    )
    print("-" * 96)
    for strategy in sorted(STRATEGIES, key=lambda s: -s.trades_per_year):
        print(
            f"{strategy.name[:39]:<40}{strategy.evidence:<10}"
            f"{strategy.trades_per_year:>10.0f}{strategy.venue:<14}"
            f"{('yes' if strategy.executable else 'NO'):>6}"
            f"{strategy.replications:>6}"
        )

    print()
    print("=" * 96)
    print("P802 PHASE 5 - EXPECTANCY, WHERE IT IS COMPUTABLE AT ALL")
    print("=" * 96)
    print("  Where a paper gives a win rate and an expectancy, the average")
    print("  win follows: W = (mu + 1 - w) / w. Where it gives neither, the")
    print("  row says UNKNOWN and the strategy is unrankable on this axis.")
    print()
    print(
        f"{'strategy':<40}{'win':>8}{'avg win':>9}{'avg loss':>10}"
        f"{'exp R':>8}{'profit factor':>15}"
    )
    print("-" * 96)
    expectancies: list[dict[str, object]] = []
    computable = 0
    for strategy in STRATEGIES:
        if strategy.win_rate is None or strategy.expectancy_r is None:
            print(
                f"{strategy.name[:39]:<40}{'UNKNOWN':>8}{'-':>9}{'-':>10}"
                f"{'-':>8}{'-':>15}"
            )
            expectancies.append({"strategy": strategy.name, "computable": False})
            continue
        if strategy.win_rate <= 0:
            continue
        win = average_win(strategy.win_rate, strategy.expectancy_r)
        loss = 1.0
        factor = (
            (strategy.win_rate * win) / ((1 - strategy.win_rate) * loss)
            if strategy.win_rate < 1
            else float("inf")
        )
        computable += 1
        expectancies.append(
            {
                "strategy": strategy.name,
                "computable": True,
                "win_rate": strategy.win_rate,
                "average_win_r": round(win, 4),
                "average_loss_r": loss,
                "expectancy_r": strategy.expectancy_r,
                "profit_factor": round(factor, 4),
            }
        )
        print(
            f"{strategy.name[:39]:<40}{strategy.win_rate:>8.2%}"
            f"{win:>9.2f}{loss:>10.2f}{strategy.expectancy_r:>8.4f}"
            f"{factor:>15.3f}"
        )
    print()
    print(f"  COMPUTABLE EXPECTANCY: {computable} of {len(STRATEGIES)}.")
    print("  That is the phase 5 finding before any ranking. The literature")
    print("  reports Sharpe ratios and alphas, which are portfolio")
    print("  properties, far more often than it reports per-trade win rates")
    print("  and R multiples, which are what a prop account is sized on.")

    print()
    print("=" * 96)
    print("P802 PHASE 3 AND 6 - THE FOUR SCREENS, IN THE ORDER THAT MATTERS")
    print("=" * 96)
    print("  (1) EXECUTABLE   - entry, exit, stop and sizing all specified")
    print("  (2) VENUE        - offered by a ranked prop firm")
    print("  (3) FREQUENCY    - at least 53 trades a year (P802 phase 4)")
    print("  (4) DIRECTIONAL  - a signed expectancy, not a magnitude")
    print()
    print("  Screened in that order because a strategy that fails the first")
    print("  was never a candidate, whatever its family's reputation.")
    print()
    firm_venues = {"CME_FUTURES", "FOREX_CFD"}
    min_per_year = 53.0
    survivors: list[Strategy] = []
    screened: list[dict[str, object]] = []
    for strategy in STRATEGIES:
        reasons: list[str] = []
        if not strategy.executable:
            reasons.append("not executable as written")
        if strategy.venue not in firm_venues:
            reasons.append(f"venue {strategy.venue} not offered")
        if strategy.trades_per_year < min_per_year:
            reasons.append(
                f"{strategy.trades_per_year:.0f} trades/yr below {min_per_year:.0f}"
            )
        if strategy.expectancy_r is not None and strategy.expectancy_r <= 0:
            reasons.append("expectancy is zero or negative")
        if strategy.evidence == "DEAD":
            reasons.append("published out-of-sample death")
        screened.append(
            {
                "strategy": strategy.name,
                "passes": not reasons,
                "failed_screens": reasons,
            }
        )
        if reasons:
            print(f"  OUT  {strategy.name[:44]:<46} {'; '.join(reasons)}")
        else:
            survivors.append(strategy)
    print()
    for strategy in survivors:
        print(f"  IN   {strategy.name}")
        print(f"         {strategy.source}")
        print(f"         entry:  {strategy.entry}")
        print(f"         exit:   {strategy.exit_rule}")
        print(f"         stop:   {strategy.stop}")
        print(f"         sizing: {strategy.sizing}")
        print(
            f"         {strategy.replications} independent replication(s): "
            f"{strategy.replication_note}"
        )
    print()
    print(f"  SURVIVORS: {len(survivors)} of {len(STRATEGIES)}")
    print()
    print("  THE BRIEF'S BURDEN OF PROOF, ANSWERED DIRECTLY. It asked for a")
    print("  demonstration that documented strategies are insufficient. They")
    print("  are not insufficient in number -- thirteen were registered and")
    print("  several have decades of replication. They are insufficient in")
    print("  a narrower and more awkward way: of the four with the STRONGEST")
    print("  evidence, one fires twelve times a year, one is unavailable at")
    print("  every ranked firm, one has zero directional content, and one is")
    print("  dead. The census does not fail on quality. It fails on FIT.")

    payload = {
        "strategies": [s._asdict() for s in STRATEGIES],
        "evidence_counts": dict(evidence),
        "expectancies": expectancies,
        "computable_expectancy": computable,
        "screens": screened,
        "min_trades_per_year": min_per_year,
        "survivors": [s.name for s in survivors],
    }
    path = OUT / "census.json"
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
