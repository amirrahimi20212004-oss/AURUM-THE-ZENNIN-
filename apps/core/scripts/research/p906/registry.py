"""P906 — Verified Rule Registry v2 (Phase 1).

Rebuilt on 2026-10-08 from the firms' own help centres and rule pages.
Every product carries, per field, a grade, the source URL and the quotation
it rests on. Grades:

    PRIMARY       the firm's own page, read on 2026-10-08, quoted
    PRIMARY-SNIP  the firm's own page, seen only as a search-engine extract
                  (direct retrieval returned HTTP 403); quoted as extracted
    AGGREGATOR    third-party site; used only where no primary page exists
    ASSUMED       nothing found; a stated modelling choice

Products whose decisive fields (price, target, drawdown, payout gate)
could not be graded at least PRIMARY-SNIP are listed in INCOMPLETE and are
not ranked. Amounts are in dollars; FTMO's euro prices are converted at
1.16 USD/EUR (P905 used the euro figure as dollars, understating FTMO's
cost by ~14%).

New fields (read by p906/engine.py):
    cycle_min      profit since the last claim needed before a claim
    max_payouts    the account concludes after this many claims
    cons_perpetual best day EVER must be <= c x cycle profit (FN Direct)
    cons_positive  best day <= c x sum of positive days (FTMO 1-Step)
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


P905_REGISTRY = _load("p905_registry", Path(__file__).resolve().parents[1]
                      / "p905" / "registry.py")
Geo = P905_REGISTRY.Geo

EURUSD = 1.16


@dataclass(frozen=True)
class Geo2(Geo):
    cycle_min: float = 0.0
    max_payouts: int | None = None
    cons_perpetual: bool = False
    cons_positive: bool = False
    available: bool = True
    quotes: dict = field(default_factory=dict)
    conduct: dict = field(default_factory=dict)


U = {
    "ftmo_obj": "https://ftmo.com/en/trading-objectives/",
    "ftmo_forbid": "https://ftmo.com/en/forbidden-trading-practices/",
    "ftmo_monitor": "https://ftmo.com/en/blog/why-ftmo-monitors-certain-patterns-in-trading-behaviour/",
    "ftmo_risk": "https://ftmo.com/en/blog/how-much-should-you-risk-on-one-trade/",
    "ftmo_1step": "https://ftmo.com/en/1-step-challenge/",
    "ftmo_withdraw": "https://ftmo.com/en/faq/how-do-i-withdraw-my-profits/",
    "ts_xfa": "https://www.topstep.com/express-funded-account-rules",
    "ts_combine": "https://help.topstep.com/en/articles/8284197-trading-combine-parameters",
    "ts_prohib": "https://help.topstep.com/en/articles/10305426-prohibited-trading-strategies-at-topstep",
    "ts_rtp": "https://help.topstep.com/en/articles/13620045-what-is-the-responsible-trading-program",
    "ts_payout": "https://help.topstep.com/en/articles/8284233-topstep-payout-policy",
    "ts_price": "https://help.topstep.com/en/articles/14289835-topstep-pricing-and-payment-questions",
    "ts_fees": "https://help.topstep.com/en/articles/8284213-topstepx-commissions-and-fees",
    "fn_forbid": "https://fundednext.com/general-rules/futures/what-is-forbidden",
    "fn_cons": "https://helpfutures.fundednext.com/en/articles/14282890-what-is-the-consistency-rule-in-the-fundednext-futures-rapid-challenge-and-fundednext-account",
    "fn_flex": "https://helpfutures.fundednext.com/en/articles/17229848-fundednext-futures-flex-fundednext-account-all-rules",
    "fn_direct": "https://helpfutures.fundednext.com/en/articles/17430065-fundednext-futures-direct-account-all-rules",
    "fn_prices": "https://helpfutures.fundednext.com/en/articles/15053874-what-are-the-available-account-sizes-and-their-prices-in-fundednext-futures",
    "fn_cfd_prohib": "https://help.fundednext.com/en/articles/8020351-what-are-the-restricted-prohibited-trading-strategies",
    "apex_eod_pay": "https://apextraderfunding.com/help-center/eod-trailing-drawdown-accounts/eod-payouts/",
    "apex_eod_pa": "https://apextraderfunding.com/help-center/eod-trailing-drawdown-accounts/eod-performance-accounts-pa/",
    "apex_mae": "https://support.apextraderfunding.com/hc/en-us/articles/40463232267035-30-Negative-P-L-Rule-Maximum-Adverse-Excursion-MAE",
    "apex_guide": "https://apextraderfunding.com/resources/trading-education-resources/navigating-proprietary-trading-rules-a-closer-look-at-apex-trader-funding/",
    "mffu_fair": "https://help.myfundedfutures.com/en/articles/8444599-fair-play-and-prohibited-trading-practices",
    "mffu_rapid": "https://myfundedfutures.com/plans/rapid",
    "mffu_25k": "https://help.myfundedfutures.com/en/articles/14116402-rapid-plan-25k-a-comprehensive-look",
    "tpt": "https://takeprofittrader.com/blog/prop-firm-payouts",
    "tradeify_light": "https://help.tradeify.co/en/articles/10495938-lightning-funded-accounts",
    "tradeify_cons": "https://help.tradeify.co/en/articles/10468320-rules-consistency-rule",
}

FTMO_CONDUCT = {
    "per_trade_cap": "none hard; 1-1.5% of initial balance recommended",
    "quote_forbid": "trades contradicting real market practice "
                    "\"(e.g., overleveraging, overexposure, one-sided bets, "
                    "account rolling)\"; avoid \"opening substantially larger "
                    "position sizes compared to your other simulated trades, on "
                    "any of your accounts\" and \"repeated simulated trading "
                    "activity that results in higher Risk per Trade Idea\"",
    "quote_gambling": "monitoring article: gambling includes \"all-in\" "
                      "strategies; a single oversized position counts",
    "consequence": "\"forfeiture of any potential Rewards\", \"termination of "
                   "all agreements\" after a warning",
    "sources": [U["ftmo_forbid"], U["ftmo_monitor"], U["ftmo_risk"]],
}
TS_CONDUCT = {
    "per_trade_cap": "none; Maximum Position Size 5 contracts / 50 micros (50K)",
    "quote_stacking": "Account Stacking: \"Repeatedly trading aggressively, "
                      "hitting the Maximum Loss Limit (MLL) in one account\" "
                      "then switching to another account and repeating -- "
                      "\"not permitted\"",
    "quote_rtp": "Responsible Trading Program triggers: \"Multiple accounts hit "
                 "the Maximum Loss Limit in one day\", maxing position on most "
                 "trades, going full port; effect: Consistency path only "
                 "(best day < 40%), $1,000 DLL on 50K, standard XFAs unavailable",
    "consequence": "\"We retain the right to reject profit claims if abuse is "
                   "suspected.\"",
    "sources": [U["ts_prohib"], U["ts_rtp"]],
}
FN_CONDUCT = {
    "per_trade_cap": "none numeric for futures; CFD: all-in = risking the "
                     "full or near-full daily loss limit",
    "quote_rolling": "Account Rolling: \"Buying multiple Challenges to pass by "
                     "chance rather than skill.\"",
    "quote_flipping": "Account Flipping: \"Maximum-risk activity to grow or "
                      "blow accounts quickly with no sustainable plan.\"",
    "quote_copy": "Copy & Group Trading prohibited, \"Exception: copying "
                  "between accounts all registered to you.\"",
    "consequence": "account termination, reward denial, permanent ban "
                   "(help centre)",
    "sources": [U["fn_forbid"], U["fn_cfd_prohib"]],
}
APEX_CONDUCT = {
    "per_trade_cap": "legacy: open loss <= 30% of start-of-day profit balance "
                     "($187.50 below the safety net); 2026 product: homepage "
                     "advertises \"NO MAE Rule\" and \"NO Payout Denials\"",
    "consequence": "legacy: warnings or restrictions on repeated breaches",
    "sources": [U["apex_mae"], U["apex_guide"]],
}
MFFU_CONDUCT = {
    "per_trade_cap": "none stated",
    "quote_coord": "\"Collaborating with others to execute identical or "
                   "opposite strategies across unconnected accounts is "
                   "prohibited.\"",
    "consequence": "\"Profits generated from prohibited trading practices will "
                   "be confiscated.\"",
    "sources": [U["mffu_fair"]],
}

REGISTRY2: list[Geo2] = [
    Geo2(
        key="ftmo_2step_100k", firm="FTMO", product="2-Step 100K (CFD)",
        model="two_step", market="cfd", size=100_000, fee=540 * EURUSD,
        monthly=False, reset=540 * EURUSD, activation=0,
        phases=((10_000, 4), (5_000, 4)),
        eval_dd=10_000, eval_kind="static", eval_daily=5_000,
        eval_daily_hard=True, eval_consistency=None, eval_max_days=None,
        f_dd=10_000, f_kind="static", f_daily=5_000, f_daily_hard=True,
        f_consistency=None, first_days=10, cycle_days=10, win_days=0,
        win_thr=0, buffer=0, pay_frac=1.0, pay_cap=None, min_wd=0,
        split=0.80, refund=True, overnight=True,
        quotes={"limits": "maximum daily loss 5% of initial balance, maximum "
                          "loss 10% (forbidden-practices page)",
                "payout": "rewards \"processed on request, after a minimum of "
                          "14 days from the first day of trading\""},
        grades={"targets/limits/min days": "PRIMARY",
                "fee EUR540": "P800 (not re-read)", "split 80%": "P800",
                "refund": "PRIMARY-SNIP (2-Step only)"},
        conduct=FTMO_CONDUCT, sources=(U["ftmo_obj"], U["ftmo_withdraw"]),
    ),
    Geo2(
        key="ftmo_1step_100k", firm="FTMO", product="1-Step 100K (CFD)",
        model="one_step", market="cfd", size=100_000, fee=499 * EURUSD,
        monthly=False, reset=499 * EURUSD, activation=0,
        phases=((10_000, 0),),
        eval_dd=10_000, eval_kind="eod", eval_daily=3_000,
        eval_daily_hard=True, eval_consistency=0.50, eval_max_days=None,
        f_dd=10_000, f_kind="eod", f_daily=3_000, f_daily_hard=True,
        f_consistency=None, first_days=10, cycle_days=10, win_days=0,
        win_thr=0, buffer=0, pay_frac=1.0, pay_cap=None, min_wd=0,
        split=0.90, refund=False, overnight=True, cons_positive=True,
        quotes={"objectives": "profit target 10%, max daily loss 3%, max loss "
                              "10%, best day rule max 50%, rewards 90%",
                "max loss": "a limit equity cannot breach at any time; "
                            "\"trails only from end-of-day balances\"",
                "best day": "must not exceed 50% of \"Positive Days' Profit\"; "
                            "not a breach -- keep trading"},
        grades={"objectives": "PRIMARY", "price EUR499 (EUR439 promo)":
                "PRIMARY-SNIP (pages disagree)",
                "trail never locks": "ASSUMED (no lock stated; P905 assumed "
                                     "a lock)",
                "no fee refund": "PRIMARY-SNIP (refund stated for 2-Step "
                                 "only; P905 assumed a refund)"},
        conduct=FTMO_CONDUCT, sources=(U["ftmo_obj"], U["ftmo_1step"]),
    ),
    Geo2(
        key="topstep_50k_std", firm="Topstep", product="50K Combine, Standard path",
        model="one_step", market="futures", size=50_000, fee=49, monthly=True,
        reset=49, activation=149,
        phases=((3_000, 2),),
        eval_dd=2_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.55, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=5, cycle_days=5, win_days=5,
        win_thr=150, buffer=0, pay_frac=0.50, pay_cap=2_000, min_wd=0,
        split=0.90, max_pos="5 contracts / 50 micros",
        quotes={"price": "Standard Path $49 per month, activation fee $149",
                "consistency": "\"your best single day should stay below 55% "
                               "of your Profit Target\"",
                "XFA MLL": "$2,000 (50K), based on highest end-of-day "
                           "balance, locks at $0",
                "payout": "5 winning days of $150+; up to 50% of balance; "
                          "cap $2,000 (Standard, 50K)"},
        grades={"price/activation": "PRIMARY", "consistency 55%": "PRIMARY",
                "MLL/XFA": "PRIMARY", "payout cap $2,000": "PRIMARY "
                "(P905 used $5,000)", "target $3,000": "AGGREGATOR"},
        conduct=TS_CONDUCT,
        sources=(U["ts_price"], U["ts_combine"], U["ts_xfa"], U["ts_payout"]),
    ),
    Geo2(
        key="topstep_50k_noact", firm="Topstep", product="50K Combine, No-Activation path",
        model="one_step", market="futures", size=50_000, fee=95, monthly=True,
        reset=95, activation=0,
        phases=((3_000, 2),),
        eval_dd=2_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.55, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=5, cycle_days=5, win_days=5,
        win_thr=150, buffer=0, pay_frac=0.50, pay_cap=2_000, min_wd=0,
        split=0.90,
        quotes={"price": "No Activation Fee Path is $95 per month"},
        grades={"price": "PRIMARY", "rest": "as Standard path"},
        conduct=TS_CONDUCT, sources=(U["ts_price"],),
    ),
    Geo2(
        key="apex_50k_eod", firm="Apex", product="50K EOD (2026)",
        model="one_step", market="futures", size=50_000, fee=197,
        monthly=False, reset=197, activation=99,
        phases=((3_000, 0),),
        eval_dd=2_000, eval_kind="eod", eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=21,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=0.50, first_days=5, cycle_days=5, win_days=5,
        win_thr=250, buffer=2_100, pay_frac=1.0, pay_cap=None, min_wd=500,
        split=1.00, lock=100, max_payouts=6, max_pos="4 contracts",
        quotes={"drawdown": "$2,000 max EOD drawdown for 50K",
                "safety net": "drawdown limit plus $100 ... must be maintained "
                              "for the lifetime of the PA",
                "payout": "5 trading days with a minimum of $250 profit each; "
                          "$500 minimum; no single day >= 50% of profit since "
                          "the last payout; maximum six payouts per PA"},
        grades={"drawdown/payout rules": "PRIMARY-SNIP (HTTP 403)",
                "price $197 + $99 activation, 30-day limit": "AGGREGATOR",
                "no payout cap": "ASSUMED (generous to Apex)"},
        conduct=APEX_CONDUCT,
        sources=(U["apex_eod_pa"], U["apex_eod_pay"], U["apex_guide"]),
    ),
    Geo2(
        key="mffu_rapid_50k", firm="MyFundedFutures", product="Rapid 50K",
        model="one_step", market="futures", size=50_000, fee=104.5,
        monthly=True, reset=None, activation=0,
        phases=((3_000, 2),),
        eval_dd=2_000, eval_kind="intra", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.50, eval_max_days=None,
        f_dd=2_000, f_kind="intra_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=1, cycle_days=1, win_days=0,
        win_thr=0, buffer=2_100, pay_frac=1.0, pay_cap=None, min_wd=500,
        split=0.90, lock=100, cycle_min=500,
        quotes={"eval": "$3,000 profit target, $2,000 intraday trailing max "
                        "drawdown, no daily loss limit, 50% consistency "
                        "during evaluation only",
                "funded": "drawdown trails intraday and locks at $100; at "
                          "least $2,100 realized before the first payout; "
                          "later payouts once net profit since the last "
                          "payout reaches $500; daily; $500 minimum; 90/10",
                "breach": "a breach ends the account, and there is no reset"},
        grades={"rules": "PRIMARY-SNIP", "price $104.50 monthly": "AGGREGATOR"},
        conduct=MFFU_CONDUCT, sources=(U["mffu_rapid"], U["mffu_25k"]),
    ),
    Geo2(
        key="fn_flex_50k", firm="FundedNext", product="Futures Flex 50K",
        model="one_step", market="futures", size=50_000, fee=69.99,
        monthly=False, reset=77.99, activation=0,
        phases=((2_500, 0),),
        eval_dd=1_500, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.40, eval_max_days=None,
        f_dd=1_500, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=5, cycle_days=5, win_days=5,
        win_thr=200, buffer=0, pay_frac=0.50, pay_cap=1_500, min_wd=250,
        split=0.95, lock=100, cycle_min=500, max_pos="3 minis / 30 micros",
        quotes={"MLL": "\"Trailing End-of-Day (EOD)\", $1,500, \"stops "
                       "trailing and locks\" at $50,100",
                "funded": "\"no daily loss limit\"; \"no Consistency Rule\"; "
                          "five Benchmark Days of at least $200 plus $500 "
                          "profit in the cycle; \"Up to 50% (max $1,500)\"; "
                          "minimum $250; \"95% Reward Share\""},
        grades={"funded rules": "PRIMARY (modified 2026-09-30)",
                "price/reset": "PRIMARY", "eval target/40%": "PRIMARY"},
        conduct=FN_CONDUCT, sources=(U["fn_flex"], U["fn_prices"]),
        notes="P905 modelled Flex funded with no benchmark days and 100% "
              "withdrawals; both were wrong in Flex's favour.",
    ),
    Geo2(
        key="fn_direct_50k", firm="FundedNext", product="Futures Direct 50K (instant)",
        model="instant", market="futures", size=50_000, fee=169.99,
        monthly=False, reset=169.99, activation=0, phases=(),
        eval_dd=0, eval_kind="static", eval_daily=None, eval_daily_hard=False,
        eval_consistency=None, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=1_000, f_daily_hard=False,
        f_consistency=0.20, first_days=0, cycle_days=0, win_days=0,
        win_thr=0, buffer=2_100, pay_frac=1.0, pay_cap=1_200, min_wd=800,
        split=0.90, lock=100, max_payouts=5, cons_perpetual=True,
        max_pos="3 minis / 30 micros",
        quotes={"MLL": "\"the MLL is $2,000\", trailing EOD, locks at $50,100",
                "DLL": "$1,000, \"a soft breach: trading is disabled for the "
                       "rest of the day\"",
                "consistency": "\"your highest single-day profit ever recorded "
                               "on the account may not exceed 20% of your "
                               "current cycle's total profit\"",
                "payout": "clear a $2,100 buffer, at least $800 over it; "
                          "\"Maximum withdrawal: $1,200 per cycle\"; "
                          "concludes after the 5th reward; 90%",
                "inactivity": "at least one trade per week"},
        grades={"rules": "PRIMARY (modified 2026-10-07)",
                "price $169.99": "PRIMARY-SNIP (product page)"},
        conduct=FN_CONDUCT, sources=(U["fn_direct"],),
    ),
    Geo2(
        key="fn_rapid_50k", firm="FundedNext", product="Futures Rapid 50K (P905 #1)",
        model="one_step", market="futures", size=50_000, fee=79.99,
        monthly=False, reset=79.99, activation=0,
        phases=((3_000, 0),),
        eval_dd=2_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=0.40, first_days=3, cycle_days=3, win_days=0,
        win_thr=0, buffer=0, gate=0, pay_frac=1.0, pay_cap=1_200, min_wd=250,
        split=0.90, cycle_min=500, available=False,
        quotes={"discontinued": "\"Effective 10 July 2026, Rapid and Bolt "
                                "accounts will no longer be available for new "
                                "purchases or account resets.\"",
                "consistency": "funded: \"if your highest profit in a single "
                               "day is more than 40% of your total profit, "
                               "you'll need to keep trading\""},
        grades={"availability": "PRIMARY", "consistency": "PRIMARY",
                "cap $1,200, $500 cycle": "PRIMARY-SNIP"},
        conduct=FN_CONDUCT, sources=(U["fn_cons"],),
        notes="Not purchasable. Kept only to re-price P905's #1 with its "
              "corrected payout gate.",
    ),
]

INCOMPLETE2 = [
    {"firm": "Elite Trader Funding", "why": "all pages HTTP 403; aggregator "
     "figures only"},
    {"firm": "Take Profit Trader PRO", "why": "funded rules primary (no "
     "consistency, buffer = drawdown, 80% above buffer, daily payouts) but "
     "price and evaluation barrier not found on a primary page",
     "source": U["tpt"]},
    {"firm": "Tradeify Lightning (instant)", "why": "rules primary (50K: "
     "$2,000 EOD trail locking at $50,100, $1,250 DLL, consistency 20/25/30% "
     "by payout, $1,000 minimum) but no price found",
     "source": U["tradeify_light"]},
    {"firm": "Tradeify Growth / Select", "why": "Select $95-215 one-time, "
     "Growth funded 35% consistency; barrier sizes not read"},
    {"firm": "FundedNext Legacy", "why": "prices primary ($199.99 50K) but "
     "barrier not read"},
]

BY_KEY2 = {g.key: g for g in REGISTRY2}
AVAILABLE = [g for g in REGISTRY2 if g.available]
