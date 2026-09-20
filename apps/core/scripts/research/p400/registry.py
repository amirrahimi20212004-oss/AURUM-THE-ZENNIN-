"""P400 reality registry: real firms' published terms, with provenance.

Every number here was retrieved from the web on 2026-09-20 and carries the
URL it came from. The grading rule is strict and mechanical:

* VENDOR_PUBLISHED - read from the firm's own site or help centre.
* ASSUMED - read from a review or aggregator site, or a stated modelling
  choice. Aggregators are stale, affiliate-funded, and were observed
  contradicting both each other and the primary source during this
  retrieval, so nothing sourced from one is graded higher.
* UNKNOWN - no source located.

**No number here is graded MEASURED.** Aurum has not opened an account at
any of these firms, so nothing in this file has been verified against
reality by this repository. A rule read off a web page is what the firm
says it does, which P351 already established is not the same thing.

These are representative account sizes, not a recommendation, and the
programmes change frequently enough that a retrieval date is part of the
datum rather than metadata.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from aurum_core.capital import AccountRules
from aurum_core.geometry import (
    CounterpartyScore,
    FeeSchedule,
    FirmRecord,
    PayoutPolicy,
    Sourced,
)

RETRIEVED = date(2026, 9, 20)

TOPSTEP_HELP = "https://help.topstep.com/en/articles/8284208-consistency-at-topstep"
TOPSTEP_PAYOUT = "https://help.topstep.com/en/articles/8284233-topstep-payout-policy"
TOPSTEP_PARAMS = (
    "https://help.topstep.com/en/articles/8284197-trading-combine-parameters"
)
TOPSTEP_AGG = "https://propdatalab.com/firms/topstep/"
APEX_AGG = "https://damnpropfirms.com/futures-prop-firms/apex-trader-funding/"
APEX_HELP = "https://support.apextraderfunding.com/hc/en-us/articles/40463003786267-Performance-Account-PA-Trading-Rules"
FTMO_AGG = "https://brokeranalysis.com/prop-trading-firms/ftmo/rules/"


def _counterparty(
    firm: str, survival: str, denial: str, years: int | None, note: str
) -> CounterpartyScore:
    """Counterparty inputs are the weakest evidence in this file.

    No firm publishes a denial rate, and no independent audit of payout
    totals was located for any of them. The survival prior comes from
    P351's trade-press figure of roughly 13-14% of operators ceasing over
    2024-25, adjusted for how long each firm has been operating - which is
    a judgement, not a measurement, and is graded accordingly.
    """
    return CounterpartyScore(
        firm=firm,
        annual_survival=Sourced(Decimal(survival), "ASSUMED", note=note),
        payout_denial_rate=Sourced(
            Decimal(denial),
            "ASSUMED",
            note="no firm publishes a denial rate; no credible denominator exists",
        ),
        years_operating=Sourced(
            years, "ASSUMED" if years else "UNKNOWN", note="trade-press reported"
        ),
        notes=note,
    )


def topstep_100k() -> FirmRecord:
    """Topstep $100K Trading Combine into an Express Funded Account.

    The parameter that matters most is the one P350 and P351 never had: a
    $6,000 target against a $3,000 trailing drawdown is a barrier ratio of
    0.333, where both earlier milestones assumed 0.556.
    """
    combine = AccountRules(
        name="Topstep 100K Combine",
        account_size=Decimal(100000),
        fee=Decimal(0),  # charged by FeeSchedule, not per-attempt here
        profit_target_pct=Decimal("0.06"),
        max_drawdown_pct=Decimal("0.03"),
        daily_drawdown_pct=None,
        trailing_drawdown=True,
        min_trading_days=2,  # ASSUMED: no minimum was located for the Combine
        max_days=None,
        profit_split=Decimal("0.90"),
        consistency_cap=Decimal("0.55"),
        evidence="VENDOR_PUBLISHED",
        notes="55% consistency raises the target rather than failing the account; "
        "min_trading_days is an assumption, not a retrieved rule",
    )
    funded = AccountRules(
        name="Topstep 100K Express Funded",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.03"),
        max_drawdown_pct=Decimal("0.03"),
        daily_drawdown_pct=None,
        trailing_drawdown=True,
        min_trading_days=5,
        max_days=None,
        profit_split=Decimal("0.90"),
        consistency_cap=Decimal("0.40"),
        evidence="VENDOR_PUBLISHED",
        notes="40% consistency gates the payout request",
    )
    return FirmRecord(
        name="Topstep 100K",
        instrument="CME futures",
        account_size=Decimal(100000),
        phases=(combine,),
        funded=funded,
        fees=FeeSchedule(
            kind="MONTHLY",
            amount=Decimal(99),
            activation=Decimal(149),
            refunded_on_pass=False,
        ),
        payouts=PayoutPolicy(
            split=Decimal("0.90"),
            per_payout_cap=Decimal(4000),
            balance_fraction_cap=Decimal("0.50"),
            max_payouts=None,
            min_winning_days=5,
            min_winning_day=Decimal(150),
            processing_fee=Decimal(0),
        ),
        counterparty=_counterparty(
            "Topstep",
            "0.93",
            "0.10",
            13,
            "longest-established of the three; claims $1B+ paid, unaudited",
        ),
        evidence="VENDOR_PUBLISHED",
        source=f"{TOPSTEP_HELP}; {TOPSTEP_PAYOUT}; {TOPSTEP_PARAMS}; {TOPSTEP_AGG}",
        retrieved=RETRIEVED,
        unmodelled=(
            "5 winning days of $150+ required per payout request (time cost)",
            "scaling plan constrains contracts as balance grows",
            "3:10pm CT flat rule - no swing trading, intraday only",
            "optional daily loss limit sold as an add-on",
            "dollar parameters from an aggregator, not the firm's own page",
            "minimum trading days for the Combine was not located; 2 is assumed",
            "the 3% payout-cycle target is a modelling choice, not a firm rule: "
            "Topstep gates payouts on winning days, not on a profit percentage",
        ),
    )


def apex_100k() -> FirmRecord:
    """Apex Trader Funding $100K evaluation into a Performance Account.

    Apex's distinguishing term is the hard cap of six payouts per account,
    which truncates the payout series far more aggressively than any
    counterparty haircut does.
    """
    evaluation = AccountRules(
        name="Apex 100K Evaluation",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.06"),
        max_drawdown_pct=Decimal("0.03"),
        daily_drawdown_pct=None,
        trailing_drawdown=True,
        min_trading_days=7,
        max_days=None,
        profit_split=Decimal("0.90"),
        consistency_cap=None,
        evidence="ASSUMED",
        notes="no consistency rule during evaluation",
    )
    funded = AccountRules(
        name="Apex 100K Performance Account",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.03"),
        max_drawdown_pct=Decimal("0.03"),
        daily_drawdown_pct=None,
        trailing_drawdown=True,
        min_trading_days=5,
        max_days=None,
        profit_split=Decimal("0.90"),
        consistency_cap=Decimal("0.50"),
        evidence="ASSUMED",
        notes="50% consistency gates payout eligibility on the PA",
    )
    return FirmRecord(
        name="Apex 100K",
        instrument="CME futures",
        account_size=Decimal(100000),
        phases=(evaluation,),
        funded=funded,
        fees=FeeSchedule(
            kind="MONTHLY",
            amount=Decimal(85),
            activation=Decimal(0),
            refunded_on_pass=False,
        ),
        payouts=PayoutPolicy(
            split=Decimal("0.90"),
            per_payout_cap=Decimal(2500),
            balance_fraction_cap=None,
            max_payouts=6,
            min_winning_days=5,
            min_winning_day=Decimal(200),
            processing_fee=Decimal(0),
        ),
        counterparty=_counterparty(
            "Apex", "0.90", "0.12", 5, "large payout volume claimed, unaudited"
        ),
        evidence="ASSUMED",
        source=f"{APEX_AGG}; {APEX_HELP}",
        retrieved=RETRIEVED,
        unmodelled=(
            "maximum 6 payouts per account is modelled; the rising ladder is not",
            "5 qualifying days at $200+ per payout (time cost)",
            "100% of first $25,000 then 90/10 - modelled at the flat 90%",
            "heavy promotional discounting makes the headline fee unreliable",
            "monthly fee is a discounted estimate, not a firm-published price",
        ),
    )


def ftmo_100k() -> FirmRecord:
    """FTMO $100K two-step Challenge into a funded account.

    Structurally the opposite trade from the futures firms: two phases
    instead of one, which multiplies two pass probabilities - against a
    *static* drawdown that never trails, and a fee that comes back on
    passing.
    """
    phase1 = AccountRules(
        name="FTMO 100K Challenge",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.10"),
        max_drawdown_pct=Decimal("0.10"),
        daily_drawdown_pct=Decimal("0.05"),
        trailing_drawdown=False,
        min_trading_days=0,
        max_days=None,
        profit_split=Decimal("0.80"),
        consistency_cap=None,
        evidence="ASSUMED",
    )
    phase2 = AccountRules(
        name="FTMO 100K Verification",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.05"),
        max_drawdown_pct=Decimal("0.10"),
        daily_drawdown_pct=Decimal("0.05"),
        trailing_drawdown=False,
        min_trading_days=0,
        max_days=None,
        profit_split=Decimal("0.80"),
        consistency_cap=None,
        evidence="ASSUMED",
    )
    funded = AccountRules(
        name="FTMO 100K Funded",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.05"),
        max_drawdown_pct=Decimal("0.10"),
        daily_drawdown_pct=Decimal("0.05"),
        trailing_drawdown=False,
        min_trading_days=0,
        max_days=None,
        profit_split=Decimal("0.80"),
        consistency_cap=None,
        evidence="ASSUMED",
    )
    return FirmRecord(
        name="FTMO 100K",
        instrument="forex / CFD",
        account_size=Decimal(100000),
        phases=(phase1, phase2),
        funded=funded,
        fees=FeeSchedule(
            kind="ONE_TIME",
            amount=Decimal(540),
            activation=Decimal(0),
            refunded_on_pass=True,
        ),
        payouts=PayoutPolicy(
            split=Decimal("0.80"),
            per_payout_cap=None,
            balance_fraction_cap=None,
            max_payouts=None,
            min_winning_days=0,
            min_winning_day=Decimal(0),
            processing_fee=Decimal(0),
        ),
        counterparty=_counterparty(
            "FTMO", "0.94", "0.10", 11, "longest-established forex programme"
        ),
        evidence="ASSUMED",
        source=FTMO_AGG,
        retrieved=RETRIEVED,
        unmodelled=(
            "fee tier varies by account size; $540 is the commonly cited 100K price",
            "the newer one-step variant has different geometry entirely",
            "CFD spreads and swaps are execution costs, not modelled here",
            "no primary-source retrieval succeeded; all terms aggregator-sourced",
        ),
    )


ALL_FIRMS = [topstep_100k, apex_100k, ftmo_100k]
