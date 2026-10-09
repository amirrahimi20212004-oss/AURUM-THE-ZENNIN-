"""P817 inventory — every instrument the target firms trade and the vendor serves.

P816 found the fatal join error: none of the seven prop firms trade US
equity ETFs, which is what P804 to P815 studied. It then re-measured on
sixteen tradeable instruments. This is the complete inventory, probed
symbol by symbol against the vendor rather than assumed.

**What the brief asks for and cannot be had.**

*Micro contracts.* MNQ, MES, M2K, MYM, MCL and MGC all return 404. This
is not a cosmetic gap: micros are how a fifty-thousand-dollar futures
account controls position size, and their absence means every futures
figure in this study is computed on the full-size contract. The R
arithmetic is unaffected - an R is a fraction of the stop either way -
but the *granularity* of real position sizing on a small account is
not, and a 50K account trading one full ES contract is taking far more
risk per trade than the sizing model assumes. This is recorded as a
deployment constraint rather than papered over.

*Rates.* ZN, ZB, ZF, ZT and every CFD spelling of a government bond
return 404. The brief names Rates as an asset class to test and it
cannot be tested. The class is reported as unavailable, not as absent
of effect.

*Two futures that matter.* RTY and YM are not served, so the small-cap
and Dow futures are represented only by their CFD equivalents
(US2000/USD, US30/USD). Copper arrives as XCU/USD rather than HG.

**What the probe did find** beyond P816's sixteen: seven more FX pairs,
platinum, palladium, copper, Brent, the Euro Stoxx, and three more
agricultural contracts. Thirty-seven instruments across six asset
classes, which is enough to ask whether ORB is an equity-index effect
or a market-open effect - the question P816 could not answer with
sixteen.
"""

from __future__ import annotations

# symbol, asset class, which account type can hold it, typical
# round-turn cost in basis points of notional at retail
UNIVERSE: list[tuple[str, str, str, float]] = [
    # --- CME futures: the six futures firms
    ("ES.F", "index", "futures", 0.75),
    ("NQ.F", "index", "futures", 0.75),
    ("GC.F", "metal", "futures", 0.80),
    ("SI.F", "metal", "futures", 1.50),
    # --- index CFDs: the FX/CFD firms
    ("SPX500/USD", "index", "cfd", 1.20),
    ("NAS100/USD", "index", "cfd", 1.40),
    ("US30/USD", "index", "cfd", 1.30),
    ("US2000/USD", "index", "cfd", 2.50),
    ("DE30/EUR", "index", "cfd", 1.50),
    ("UK100/GBP", "index", "cfd", 1.80),
    ("EU50/EUR", "index", "cfd", 2.00),
    ("JP225/USD", "index", "cfd", 2.00),
    ("HK33/HKD", "index", "cfd", 3.00),
    # --- FX
    ("EUR/USD", "fx", "cfd", 0.50),
    ("GBP/USD", "fx", "cfd", 0.70),
    ("USD/JPY", "fx", "cfd", 0.60),
    ("AUD/USD", "fx", "cfd", 0.80),
    ("USD/CAD", "fx", "cfd", 0.90),
    ("NZD/USD", "fx", "cfd", 1.20),
    ("USD/CHF", "fx", "cfd", 0.90),
    ("EUR/JPY", "fx", "cfd", 0.90),
    ("GBP/JPY", "fx", "cfd", 1.30),
    ("EUR/GBP", "fx", "cfd", 1.00),
    ("EUR/CHF", "fx", "cfd", 1.20),
    ("AUD/JPY", "fx", "cfd", 1.20),
    # --- metals. Spot XAU and XAG are **CFD instruments**, not CME
    # products, and are marked accordingly. An earlier version called
    # them "both" on the reasoning that gold is tradeable at either
    # account type, which is true of the *exposure* and false of the
    # *instrument*: a CME account trades GC and SI. Leaving them as
    # "both" put XAU/USD and GC.F into the same futures basket, which
    # is one gold exposure counted twice — P816's error at one level
    # finer, and caught the same way.
    ("XAU/USD", "metal", "cfd", 1.00),
    ("XAG/USD", "metal", "cfd", 2.00),
    ("XPT/USD", "metal", "cfd", 3.00),
    ("XPD/USD", "metal", "cfd", 5.00),
    ("XCU/USD", "metal", "cfd", 3.00),
    # --- energy. Same reasoning: WTI's CME contract is CL, which the
    # vendor does not serve, so WTICO/USD is a CFD instrument only.
    ("WTICO/USD", "energy", "cfd", 2.00),
    ("BCO/USD", "energy", "cfd", 2.00),
    ("NATGAS/USD", "energy", "cfd", 4.00),
    # --- agriculture
    ("CORN/USD", "agriculture", "cfd", 4.00),
    ("WHEAT/USD", "agriculture", "cfd", 4.00),
    ("SOYBN/USD", "agriculture", "cfd", 4.00),
    ("SUGAR/USD", "agriculture", "cfd", 5.00),
]

# Probed 2026-09-29 against the vendor and returning HTTP 404.
UNAVAILABLE: list[dict[str, str]] = [
    {"symbols": "MNQ, MES, M2K, MYM, MCL, MGC",
     "class": "micro futures",
     "consequence": "every futures figure here is on the full-size "
                    "contract; a 50K account cannot size a full ES "
                    "position at 1% risk, so the futures arm of the "
                    "deployment needs micros the vendor cannot price"},
    {"symbols": "ZN, ZB, ZF, ZT, DE10YB, UK10YB, USB02Y/05Y/10Y/30Y",
     "class": "rates",
     "consequence": "the brief names Rates as an asset class to test and "
                    "it cannot be tested at all; reported as unavailable, "
                    "never as no-effect"},
    {"symbols": "RTY, YM, HG, 6A, 6B",
     "class": "further CME contracts",
     "consequence": "small-cap and Dow exposure comes only through the "
                    "CFD wrappers US2000/USD and US30/USD, and copper "
                    "only through XCU/USD"},
]

CLASSES = ("index", "fx", "metal", "energy", "agriculture")
FUTURES = tuple(s for s, _c, who, _b in UNIVERSE if who in ("futures", "both"))
CFD = tuple(s for s, _c, who, _b in UNIVERSE if who in ("cfd", "both"))
COST_BPS = {s: b for s, _c, _w, b in UNIVERSE}
ASSET_CLASS = {s: c for s, c, _w, _b in UNIVERSE}
ACCOUNTS = {s: w for s, _c, w, _b in UNIVERSE}


def slug(symbol: str) -> str:
    return symbol.replace("/", "").replace(".", "")
