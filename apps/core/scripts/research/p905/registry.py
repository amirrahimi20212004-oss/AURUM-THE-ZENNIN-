"""P905 — prop-firm geometry registry (Research Direction 0).

Every account type is written in DOLLARS as the firm states it, and the
engine converts to fractions of account size. Every field that drives the
simulation carries a grade:

    OFFICIAL    read on the firm's own page, 2026-10-08
    P800        P800's registry, retrieved 2026-09-24 (its own grades)
    AGGREGATOR  third-party review / comparison site, 2026; sources disagree
    ASSUMED     not found anywhere; a stated modelling choice

A geometry with `complete=False` is listed but not ranked: a field that
decides the barrier (target, drawdown or price) could not be found.

Drawdown kinds
--------------
    static      floor = start - dd, never moves
    eod_lock    floor = max EOD balance - dd, stops rising at start + lock
    eod         floor = max EOD balance - dd, never stops rising
    intra_lock  as eod_lock, but the high-water mark updates intraday
    intra       as eod, intraday

Payout fields (funded stage)
----------------------------
    first_days   trading days before the first claim
    cycle_days   trading days between claims after the first
    win_days     winning days (net >= win_thr) needed in each cycle
    buffer       profit that must stay in the account (Apex safety net,
                 MFFU buffer); only profit above it is withdrawable
    gate         profit needed before any claim, all of it withdrawable
    pay_frac     share of withdrawable profit a claim may take
    pay_cap      dollar cap per claim
    min_wd       smallest claim the firm will process
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

RETRIEVED = "2026-10-08"


@dataclass(frozen=True)
class Geo:
    key: str
    firm: str
    product: str
    model: str               # two_step | one_step | instant
    market: str              # futures | cfd
    size: float
    fee: float
    monthly: bool            # fee recurs every 21 evaluation days
    reset: float | None      # cost of a retry after an evaluation breach
    activation: float        # paid on reaching funded
    phases: tuple            # ((target $, min trading days), ...)
    eval_dd: float
    eval_kind: str
    eval_daily: float | None
    eval_daily_hard: bool    # True: touching it fails the account
    eval_consistency: float | None
    eval_max_days: int | None
    f_dd: float
    f_kind: str
    f_daily: float | None
    f_daily_hard: bool
    f_consistency: float | None
    first_days: int
    cycle_days: int
    win_days: int
    win_thr: float
    buffer: float            # profit that must stay in the account
    pay_frac: float
    pay_cap: float | None
    min_wd: float
    split: float
    gate: float = 0.0        # profit needed before a claim is allowed at all
    refund: bool = False     # evaluation fee returned with the first payout
    lock: float = 0.0        # $ above start where a *_lock trail stops
    overnight: bool = False
    news: str = "allowed"
    max_pos: str = ""
    scaling: str = ""
    complete: bool = True
    grades: dict = field(default_factory=dict)
    sources: tuple = ()
    notes: str = ""

    def as_dict(self):
        return asdict(self)


FTMO_OBJ = "https://ftmo.com/en/trading-objectives/"
FTMO_SCALE = "https://ftmo.com/en/reward-growth-and-scaling-plan/"
FN_FUT = "https://fundednext.com/futures"
TS_XFA = "https://www.topstep.com/express-funded-account-rules"
AGG = "aggregators (traderspost, proptradingvibes, propfirmmap, fundedtrading.com), 2026"

REGISTRY: list[Geo] = [
    Geo(
        key="ftmo_2step_100k", firm="FTMO", product="2-Step 100K",
        model="two_step", market="cfd", size=100_000, fee=540, monthly=False,
        reset=540, activation=0,
        phases=((10_000, 4), (5_000, 4)),
        eval_dd=10_000, eval_kind="static", eval_daily=5_000,
        eval_daily_hard=True, eval_consistency=None, eval_max_days=None,
        f_dd=10_000, f_kind="static", f_daily=5_000, f_daily_hard=True,
        f_consistency=None, first_days=10, cycle_days=10, win_days=0,
        win_thr=0, buffer=0, pay_frac=1.0, pay_cap=None, min_wd=0,
        split=0.80, refund=True, overnight=True,
        news="restricted on standard funded accounts (P800)",
        scaling="+25% size every 4 months with 10% net profit and 2 rewards",
        grades={"targets": "OFFICIAL", "dd": "OFFICIAL", "daily": "OFFICIAL",
                "min_days": "OFFICIAL", "fee": "P800 (unverified EUR->USD)",
                "split": "P800 (80%; scaling page states 90% for 2-Step)",
                "payout_cycle": "P800 (14 calendar days, then bi-weekly)",
                "scaling": "OFFICIAL"},
        sources=(FTMO_OBJ, FTMO_SCALE),
    ),
    Geo(
        key="ftmo_1step_100k", firm="FTMO", product="1-Step 100K",
        model="one_step", market="cfd", size=100_000, fee=580, monthly=False,
        reset=580, activation=0,
        phases=((10_000, 0),),
        eval_dd=10_000, eval_kind="eod_lock", eval_daily=3_000,
        eval_daily_hard=True, eval_consistency=0.50, eval_max_days=None,
        f_dd=10_000, f_kind="eod_lock", f_daily=3_000, f_daily_hard=True,
        f_consistency=None, first_days=10, cycle_days=10, win_days=0,
        win_thr=0, buffer=0, pay_frac=1.0, pay_cap=None, min_wd=0,
        split=0.90, refund=True, overnight=True,
        grades={"target": "OFFICIAL", "daily 3% of prior close": "OFFICIAL",
                "max loss 10% EOD trailing": "OFFICIAL",
                "trail locks at start": "ASSUMED",
                "best-day 50% (not a breach)": "OFFICIAL",
                "fee EUR499 ~ $580": "AGGREGATOR", "split 90%": "AGGREGATOR",
                "min days": "ASSUMED (none found)",
                "payout cycle bi-weekly": "AGGREGATOR"},
        sources=(FTMO_OBJ, AGG),
    ),
    Geo(
        key="topstep_50k", firm="Topstep", product="50K Combine -> XFA",
        model="one_step", market="futures", size=50_000, fee=49, monthly=True,
        reset=49, activation=149,
        phases=((3_000, 2),),
        eval_dd=2_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.50, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=5, cycle_days=5, win_days=5,
        win_thr=150, buffer=0, pay_frac=0.50, pay_cap=5_000, min_wd=125,
        split=0.90,
        max_pos="5 active XFAs; flat by 15:10 CT",
        grades={"XFA max loss / lock / payout policy": "OFFICIAL",
                "combine price $49/mo + $149 activation": "AGGREGATOR",
                "target $3,000, $2,000 EOD, 50% consistency": "AGGREGATOR",
                "daily limit none on TopstepX": "AGGREGATOR",
                "min_wd": "ASSUMED"},
        sources=(TS_XFA, AGG),
        notes="Back2Funded reactivation $599 (50K), up to twice (OFFICIAL).",
    ),
    Geo(
        key="topstep_100k", firm="Topstep", product="100K Combine -> XFA",
        model="one_step", market="futures", size=100_000, fee=99, monthly=True,
        reset=99, activation=149,
        phases=((6_000, 2),),
        eval_dd=3_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.50, eval_max_days=None,
        f_dd=3_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=5, cycle_days=5, win_days=5,
        win_thr=150, buffer=0, pay_frac=0.50, pay_cap=5_000, min_wd=125,
        split=0.90,
        grades={"XFA rules": "OFFICIAL", "combine": "P800",
                "consistency 50% (P800 had 55%)": "AGGREGATOR"},
        sources=(TS_XFA, "p800/firms.py"),
    ),
    Geo(
        key="apex_50k_eod", firm="Apex", product="50K EOD (4.0)",
        model="one_step", market="futures", size=50_000, fee=197,
        monthly=False, reset=197, activation=99,
        phases=((3_000, 0),),
        eval_dd=2_500, eval_kind="eod", eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=21,
        f_dd=2_500, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=0.50, first_days=5, cycle_days=5, win_days=5,
        win_thr=50, buffer=2_600, pay_frac=1.0, pay_cap=2_000, min_wd=500,
        split=1.00, lock=100,
        grades={"everything": "AGGREGATOR (official pages return 403; "
                "sources disagree on dd $2,000 vs $2,500, consistency 30% "
                "vs 50%, cycle 5 vs 8 days)",
                "pay_cap": "ASSUMED", "30-day limit": "AGGREGATOR"},
        sources=(AGG,),
    ),
    Geo(
        key="apex_50k_intra", firm="Apex", product="50K Intraday",
        model="one_step", market="futures", size=50_000, fee=147,
        monthly=False, reset=147, activation=79,
        phases=((3_000, 0),),
        eval_dd=2_500, eval_kind="intra", eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=21,
        f_dd=2_500, f_kind="intra_lock", f_daily=None, f_daily_hard=False,
        f_consistency=0.50, first_days=5, cycle_days=5, win_days=5,
        win_thr=50, buffer=2_600, pay_frac=1.0, pay_cap=2_000, min_wd=500,
        split=1.00, lock=100,
        grades={"everything": "AGGREGATOR", "pay_cap": "ASSUMED"},
        sources=(AGG, "p800/firms.py"),
    ),
    Geo(
        key="mffu_rapid_50k", firm="MyFundedFutures", product="Rapid 50K",
        model="one_step", market="futures", size=50_000, fee=104.5,
        monthly=True, reset=104.5, activation=0,
        phases=((3_000, 2),),
        eval_dd=2_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.50, eval_max_days=None,
        f_dd=2_000, f_kind="intra_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=1, cycle_days=1, win_days=0,
        win_thr=0, buffer=2_100, pay_frac=1.0, pay_cap=None, min_wd=500,
        split=0.90, lock=100,
        grades={"structure, $0 activation, 50% eval consistency, 24h "
                "payouts, $500 min": "AGGREGATOR",
                "buffer $2,100": "P800", "fee $104.50 (P800 $63)": "AGGREGATOR"},
        sources=(AGG, "p800/firms.py"),
    ),
    Geo(
        key="fn_rapid_50k", firm="FundedNext", product="Futures Rapid 50K",
        model="one_step", market="futures", size=50_000, fee=79.99,
        monthly=False, reset=79.99, activation=0,
        phases=((3_000, 0),),
        eval_dd=2_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=0.40, first_days=3, cycle_days=3, win_days=0,
        win_thr=0, buffer=0, gate=250, pay_frac=1.0, pay_cap=1_500, min_wd=250,
        split=0.90,
        grades={"no eval consistency, no min days, 90%, $1,500 cap, "
                "3-day cycle, $250 min": "OFFICIAL",
                "target / dd / fee": "P800",
                "funded consistency 40%": "ASSUMED (P900 swept 40-50%)"},
        sources=(FN_FUT, "p800/firms.py"),
    ),
    Geo(
        key="fn_flex_50k", firm="FundedNext", product="Futures Flex 50K",
        model="one_step", market="futures", size=50_000, fee=69.99,
        monthly=False, reset=77.99, activation=0,
        phases=((2_500, 0),),
        eval_dd=1_500, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=0.40, eval_max_days=None,
        f_dd=1_500, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=5, cycle_days=5, win_days=0,
        win_thr=0, buffer=0, pay_frac=1.0, pay_cap=1_500, min_wd=250,
        split=0.95, max_pos="3 minis / 30 micros",
        grades={"price, target, EOD max loss, no daily, 40% challenge "
                "consistency, none funded, reset, 5 days, $1,500, 95%":
                "OFFICIAL", "trail locks at start": "ASSUMED"},
        sources=(FN_FUT,),
    ),
    Geo(
        key="etf_50k_intra", firm="Elite Trader Funding", product="50K 1-Step",
        model="one_step", market="futures", size=50_000, fee=165, monthly=True,
        reset=87, activation=177,
        phases=((3_000, 0),),
        eval_dd=2_000, eval_kind="intra", eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=None,
        f_dd=2_000, f_kind="intra_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=8, cycle_days=8, win_days=0,
        win_thr=0, buffer=2_100, pay_frac=1.0, pay_cap=None, min_wd=500,
        split=1.00, lock=100, max_pos="8 minis",
        grades={"price, target, dd, reset, activation, split": "AGGREGATOR",
                "funded payout gate": "ASSUMED (Apex-like)"},
        sources=(AGG,),
    ),
    Geo(
        key="tradeify_50k", firm="Tradeify", product="Growth 50K",
        model="one_step", market="futures", size=50_000, fee=80, monthly=False,
        reset=80, activation=0,
        phases=((3_000, 0),),
        eval_dd=2_000, eval_kind="eod_lock", eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=5, cycle_days=5, win_days=0,
        win_thr=0, buffer=2_100, pay_frac=1.0, pay_cap=None, min_wd=500,
        split=0.90, lock=100,
        grades={"everything": "P800 UNVERIFIED (official page served "
                "template placeholders on 2026-10-08)"},
        sources=("p800/firms.py",),
    ),
    Geo(
        key="fn_stellar_instant_20k", firm="FundedNext", product="Stellar Instant 20K (CFD)",
        model="instant", market="cfd", size=20_000, fee=480, monthly=False,
        reset=480, activation=0, phases=(),
        eval_dd=0, eval_kind="static", eval_daily=None, eval_daily_hard=False,
        eval_consistency=None, eval_max_days=None,
        f_dd=1_200, f_kind="eod", f_daily=None, f_daily_hard=False,
        f_consistency=None, first_days=0, cycle_days=0, win_days=0,
        win_thr=0, buffer=0, gate=1_000, pay_frac=1.0, pay_cap=None, min_wd=0,
        split=0.70, overnight=True,
        grades={"6% trailing, no daily, 5% growth before reward, 70% split, "
                "no consistency, no min days": "AGGREGATOR",
                "price at 20K": "ASSUMED (only the smallest size's $59.99 "
                "was found; $480 scales it at ~2.4% of size)",
                "trail never locks": "AGGREGATOR"},
        sources=(AGG,),
    ),
    Geo(
        key="instant_futures_50k", firm="(archetype)", product="Instant futures 50K",
        model="instant", market="futures", size=50_000, fee=400, monthly=False,
        reset=400, activation=0, phases=(),
        eval_dd=0, eval_kind="static", eval_daily=None, eval_daily_hard=False,
        eval_consistency=None, eval_max_days=None,
        f_dd=2_000, f_kind="eod_lock", f_daily=None, f_daily_hard=False,
        f_consistency=0.40, first_days=5, cycle_days=5, win_days=0,
        win_thr=0, buffer=0, gate=500, pay_frac=1.0, pay_cap=1_500, min_wd=250,
        split=0.90,
        grades={"everything": "ASSUMED -- a synthetic composite of the "
                "named instant futures products (FundedNext Direct, Tradeify "
                "Lightning) whose prices could not be read"},
        sources=(FN_FUT,),
    ),
]

INCOMPLETE: list[dict] = [
    {"firm": "FundedNext", "product": "Futures Bolt 50K", "fee": 99.99,
     "known": "daily payouts, $1,200 per cycle, last cycle $7,700",
     "missing": "target, drawdown", "grade": "OFFICIAL (partial)"},
    {"firm": "FundedNext", "product": "Futures Legacy 25K", "fee": 79.99,
     "known": "up to $6,000 per cycle on 50K/100K, 5 benchmark days",
     "missing": "target, drawdown", "grade": "OFFICIAL (partial)"},
    {"firm": "FundedNext", "product": "Futures Direct 50K (instant)",
     "fee": None, "known": "no target, EOD trailing, 90% split",
     "missing": "price, drawdown", "grade": "OFFICIAL (partial)"},
    {"firm": "Tradeify", "product": "Lightning (instant), Select", "fee": None,
     "known": "named only", "missing": "everything",
     "grade": "UNVERIFIED"},
    {"firm": "MyFundedFutures", "product": "Builder, Pro, Rapid EOD",
     "fee": None, "known": "named by July-Sept 2026 aggregators",
     "missing": "everything", "grade": "AGGREGATOR"},
]


def archetypes():
    """Pure geometries for the barrier surfaces: one 50K account, a 6%
    target, a 4% drawdown, $0 fee, a frictionless funded stage that pays
    every 5 trading days from a 1% buffer at a 90% split. Only the field
    being studied changes."""
    base = dict(  # noqa: C408
        firm="(archetype)", model="one_step", market="futures", size=50_000,
        fee=100, monthly=False, reset=100, activation=0,
        phases=((3_000, 0),), eval_dd=2_000, eval_daily=None,
        eval_daily_hard=False, eval_consistency=None, eval_max_days=None,
        f_dd=2_000, f_daily=None, f_daily_hard=False, f_consistency=None,
        first_days=5, cycle_days=5, win_days=0, win_thr=0, buffer=0, gate=500,
        pay_frac=1.0, pay_cap=None, min_wd=0, split=0.90,
        grades={"all": "ARCHETYPE"},
    )
    out = []
    for key, kind, extra in (
        ("A_static", "static", {}),
        ("A_eod_lock", "eod_lock", {}),
        ("A_eod", "eod", {}),
        ("A_intra_lock", "intra_lock", {}),
        ("A_intra", "intra", {}),
        ("A_static_daily", "static", {"eval_daily": 1_000,
                                      "eval_daily_hard": True,
                                      "f_daily": 1_000, "f_daily_hard": True}),
        ("A_eod_lock_c50", "eod_lock", {"eval_consistency": 0.50,
                                        "f_consistency": 0.50}),
        ("A_eod_lock_c30", "eod_lock", {"eval_consistency": 0.30,
                                        "f_consistency": 0.30}),
        ("A_two_step", "static", {"model": "two_step",
                                  "phases": ((3_000, 0), (1_500, 0))}),
        ("A_instant", "eod_lock", {"model": "instant", "phases": (),
                                   "fee": 400, "reset": 400}),
    ):
        d = dict(base, **extra)
        out.append(Geo(key=key, product=key, eval_kind=kind, f_kind=kind, **d))
    return out


BY_KEY = {g.key: g for g in REGISTRY + archetypes()}
