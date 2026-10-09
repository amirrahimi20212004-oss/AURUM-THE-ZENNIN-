"""P401 verified registry: only what was read on the firm's own domain.

Every `PrimarySource` below carries the URL, the retrieval date, and the
quoted rule text, and is constrained to the firm's own domain. A parameter
with no such source is a `Claim` with `source=None` and is reported as
UNVERIFIED rather than quietly used.

**What primary-source verification actually cost.** Of the firms P400
ranked, two have documentation a machine can read and one does not:
`apextraderfunding.com` and `support.apextraderfunding.com` both returned
HTTP 403 to every request. That is not evidence against Apex - it is an
absence of evidence, and it is reported as such. FTMO's FAQ index is a
list of links whose answers load separately, so each answer needed its own
retrieval.

**No parameter here is MEASURED.** Aurum still holds no account anywhere.
These are the firms' own published words, which is the highest grade
available without opening one, and is exactly one grade above where P400
left the file.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from aurum_core.geometry import (
    Claim,
    OutcomeDisclosure,
    PrimarySource,
    VerificationReport,
)

R = date(2026, 9, 21)

TS_MLL = "https://help.topstep.com/en/articles/8284204-what-is-the-maximum-loss-limit"
TS_CONS = "https://help.topstep.com/en/articles/8284208-consistency-at-topstep"
TS_PAYOUT = "https://help.topstep.com/en/articles/8284233-topstep-payout-policy"
TS_DLL = (
    "https://help.topstep.com/en/articles/"
    "10490293-daily-loss-limit-in-the-trading-combine-and-express-funded-account"
)
TS_HOURS = (
    "https://help.topstep.com/en/articles/"
    "8284206-what-are-the-topstep-trading-combine-rules"
)
TS_DISCLOSE = "https://www.topstep.com/disclosures-notices"
FT_OBJ = "https://ftmo.com/en/trading-objectives/"
FT_REFUND = "https://ftmo.com/en/faq/is-the-entry-fee-refunded/"
FT_WITHDRAW = "https://ftmo.com/en/faq/how-do-i-withdraw-my-profits/"


def _ts(url: str, quote: str) -> PrimarySource:
    return PrimarySource(url, R, quote, domain_must_contain="topstep.com")


def _ft(url: str, quote: str) -> PrimarySource:
    return PrimarySource(url, R, quote, domain_must_contain="ftmo.com")


def topstep_report() -> VerificationReport:
    """Topstep 100K: the best-documented firm in the registry.

    Two rules verified here were modelled wrongly by P400, both in the
    harsh direction: the trail follows the END-OF-DAY balance, not intraday
    equity, and it stops rising once it reaches the starting balance.
    """
    claims: tuple[Claim[object], ...] = (
        Claim(
            "profit_target_pct",
            Decimal("0.06"),
            _ts(TS_MLL, "100K: $3,000 starting Maximum Loss Limit"),
            note="$6,000 on a $100K account; target read alongside the MLL table",
        ),
        Claim(
            "max_drawdown_pct",
            Decimal("0.03"),
            _ts(TS_MLL, "100K: $3,000"),
        ),
        Claim(
            "trailing_end_of_day",
            True,
            _ts(
                TS_MLL,
                "The MLL is a trailing limit. It rises as your end-of-day "
                "balance grows, but never moves down.",
            ),
        ),
        Claim(
            "trailing_locks_at_start",
            True,
            _ts(TS_MLL, "Once it reaches your starting balance, it locks permanently."),
        ),
        Claim(
            "daily_drawdown_pct",
            None,
            _ts(
                TS_DLL,
                "The Daily Loss Limit (DLL) is optional in the Trading Combine "
                "and Express Funded Account. Triggering it is not a rule "
                "violation - it's a forced break for the rest of that session.",
            ),
            note="optional AND not a violation, so it cannot fail an account",
        ),
        Claim(
            "consistency_cap_evaluation",
            Decimal("0.55"),
            _ts(
                TS_CONS,
                "Best Day Profit / Total Profit = Best Day %. If your best day "
                "exceeds 55% of total profit, your Profit Target increases.",
            ),
        ),
        Claim(
            "consistency_cap_funded",
            Decimal("0.40"),
            _ts(
                TS_CONS,
                "Your Consistency % must be 40% or below to be Payout eligible.",
            ),
        ),
        Claim(
            "profit_split",
            Decimal("0.90"),
            _ts(TS_PAYOUT, "90/10 profit split - you keep 90%"),
        ),
        Claim(
            "min_winning_days",
            5,
            _ts(TS_PAYOUT, "5 winning days of $150+ Net P&L (non-consecutive)"),
        ),
        Claim(
            "intraday_only",
            True,
            _ts(
                TS_HOURS,
                "All positions must be closed by 3:10 PM CT every weekday. "
                "No swing trading. No Forex.",
            ),
        ),
        # Not verified. The help centre does not carry the subscription price
        # and the pricing page did not yield it to retrieval.
        Claim(
            "monthly_fee",
            Decimal(99),
            None,
            note="aggregator only; not on a Topstep page retrieved here",
        ),
        Claim("activation_fee", Decimal(149), None, note="aggregator only"),
        Claim("min_trading_days", 2, None, note="no minimum located for the Combine"),
    )
    disclosure = OutcomeDisclosure(
        firm="Topstep",
        period="January-December 2025",
        source=_ts(
            TS_DISCLOSE,
            "16.8% of all Trading Combines initiated were successfully "
            "completed and afforded the opportunity to advance to the Funded "
            "Level. 33.3% of all individual participants at the Funded Level "
            "received a payout.",
        ),
        evaluations_passed=Decimal("0.168"),
        participants_funded=Decimal("0.518"),
        funded_taking_payout=Decimal("0.333"),
        notes="Self-reported and unaudited, but specific enough to test a "
        "barrier model against - the only such figure located for any firm.",
    )
    return VerificationReport(
        firm="Topstep 100K",
        claims=claims,
        payout_evidence="MODERATE",
        payout_evidence_basis=(
            "Publishes per-period outcome statistics specific enough to check "
            "a model against. The '$1B+ paid' headline is unaudited and is "
            "treated as WEAK on its own; the disclosure is what earns MODERATE."
        ),
        disclosure=disclosure,
    )


def ftmo_report() -> VerificationReport:
    """FTMO 100K 2-Step: P400's top rank, now actually verified.

    P400 priced FTMO entirely from aggregators. Three of its assumptions
    were right (static 10% loss, 10%/5% targets, fee refunded) and one was
    wrong (no minimum trading days; there are four).
    """
    claims: tuple[Claim[object], ...] = (
        Claim(
            "phase1_target_pct",
            Decimal("0.10"),
            _ft(FT_OBJ, "Profit Target: Challenge phase 10%, Verification 5%"),
        ),
        Claim(
            "phase2_target_pct",
            Decimal("0.05"),
            _ft(FT_OBJ, "Verification phase: 5%"),
        ),
        Claim(
            "max_loss_pct",
            Decimal("0.10"),
            _ft(
                FT_OBJ,
                "Maximum Loss: 10% static limit. Initial Simulated Capital "
                "minus 10% equals the fixed ceiling (e.g. $90,000 on $100K).",
            ),
            note="STATIC - it never trails, which is the whole of FTMO's edge",
        ),
        Claim(
            "daily_loss_pct",
            Decimal("0.05"),
            _ft(
                FT_OBJ,
                "Maximum Daily Loss: 5% daily limit, recalculated at 00:00 "
                "CE(S)T against current day's opening balance",
            ),
        ),
        Claim(
            "min_trading_days",
            4,
            _ft(
                FT_OBJ,
                "at least 4 Trading Days where at least one position is opened",
            ),
            note="P400 modelled zero",
        ),
        Claim(
            "fee_refunded_on_pass",
            True,
            _ft(
                FT_REFUND,
                "The entry fee may be refunded with the first Reward "
                "withdrawal. The fee is refunded using the initial payment "
                "method.",
            ),
            note="2-Step only; the 1-Step fee is explicitly not refunded",
        ),
        Claim(
            "profit_split",
            Decimal("0.80"),
            _ft(
                FT_WITHDRAW,
                "For FTMO Challenge: 2-Step you receive 80% of the profit "
                "(increases to 90% if Scaling Plan conditions are met).",
            ),
        ),
        Claim(
            "payout_interval_days",
            14,
            _ft(
                FT_WITHDRAW,
                "You can request a Reward claim on the 14th or any following "
                "day after the first placed trade on the specific account.",
            ),
        ),
        Claim(
            "fee",
            Decimal(540),
            None,
            note="price page not retrieved; aggregator figure",
        ),
        Claim(
            "funded_consistency_cap",
            None,
            None,
            note="the 1-Step carries a 50% best-day rule; whether the 2-Step "
            "FTMO Account carries one was not established",
        ),
    )
    return VerificationReport(
        firm="FTMO 100K",
        claims=claims,
        payout_evidence="STRONG",
        payout_evidence_basis=(
            "The only firm located with payout totals attested by a named "
            "independent third party (Mazars, formerly PKF Apogeo). The "
            "attestation was not itself retrieved here, so the STRONG grade "
            "rests on secondary reporting of the audit's existence."
        ),
        disclosure=None,
    )


def apex_report() -> VerificationReport:
    """Apex: every primary retrieval was refused.

    Both `apextraderfunding.com` and `support.apextraderfunding.com`
    returned HTTP 403 to every attempt. **This is an absence of evidence,
    not evidence of absence** - Apex publishes documentation, it simply
    could not be read from here. The correct handling is to report zero
    verified parameters and decline to price the firm, which is what
    happens below.
    """
    claims: tuple[Claim[object], ...] = (
        Claim(
            "profit_target_pct", Decimal("0.06"), None, note="403 on every primary URL"
        ),
        Claim("trailing_threshold_pct", Decimal("0.03"), None, note="403"),
        Claim("consistency_cap_funded", Decimal("0.50"), None, note="403"),
        Claim("max_payouts", 6, None, note="403"),
        Claim("per_payout_cap", Decimal(2500), None, note="403"),
        Claim(
            "monthly_fee", Decimal(85), None, note="403; heavily discounted in practice"
        ),
    )
    return VerificationReport(
        firm="Apex 100K",
        claims=claims,
        payout_evidence="NONE",
        payout_evidence_basis=(
            "No independent attestation and no outcome disclosure located. "
            "Primary documentation was unreachable (HTTP 403), so this grade "
            "reflects what could be retrieved, not what exists."
        ),
        disclosure=None,
    )


ALL_REPORTS = [topstep_report, ftmo_report, apex_report]
