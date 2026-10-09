"""P816 universe — forty-five more instruments, same window, same tape.

P815 ended on one open question. Selectivity destroys payout
probability because a filter that keeps a quarter of the trades leaves
an account too few attempts to reach a target before its deadline. The
state signals are cross-sectional — a weekday, a volatility regime, a
prior-day shape — so they apply to every instrument at once, and a
filter keeping a quarter of the trades on fifteen instruments would
keep the same *number* on sixty.

Testing that needs sixty instruments on the same nineteen years as the
fifteen. It specifically must not be tested against P811's wider
universe, which begins in 2021: a comparison between a wide universe
measured over five years and a narrow one measured over nineteen is a
comparison of eras, not of universes, and it would answer nothing.

So the tape is extended rather than substituted. The forty-five here
are chosen on three rules, all applied before any of them was measured:

* **liquid enough that a resting stop order is realistic** — these are
  the ETFs with continuously quoted penny-wide or near-penny markets,
  not the long tail;
* **history reaching back to at least 2012**, so a majority of each
  instrument's life falls inside the study window;
* **spanning the exposures the existing fifteen leave out** — broad
  beta beyond SPY, the sector complex beyond three, international
  single-country, the credit and rates curve, and the leveraged
  complex, which P814 and P815 both found at the top of the ranking.

Volatility-linked products (VXX, UVXY, SVXY and their kin) are
excluded deliberately. Their price series are dominated by roll decay
and by two structural breaks in the instruments themselves; an opening
range on a product that loses ninety per cent a year for mechanical
reasons is measuring the roll, not the auction.
"""

from __future__ import annotations

# symbol, class, earliest year the instrument plausibly has a full tape
EXPANSION: list[tuple[str, str, int]] = [
    # --- broad beta beyond SPY
    ("IVV", "index", 2008), ("VTI", "index", 2008), ("VOO", "index", 2011),
    ("RSP", "index", 2008), ("MDY", "index", 2008), ("IJH", "index", 2008),
    ("IJR", "index", 2008), ("VB", "index", 2008), ("VTV", "style", 2008),
    ("VUG", "style", 2008),
    # --- the rest of the sector complex
    ("XLK", "sector", 2008), ("XLV", "sector", 2008), ("XLI", "sector", 2008),
    ("XLP", "sector", 2008), ("XLU", "sector", 2008), ("XLY", "sector", 2008),
    ("XLB", "sector", 2008), ("XLRE", "sector", 2016),
    ("IBB", "sector", 2008), ("XBI", "sector", 2008), ("XOP", "sector", 2008),
    ("XME", "sector", 2008), ("XRT", "sector", 2008), ("XHB", "sector", 2008),
    ("KRE", "sector", 2008), ("ITB", "sector", 2008), ("OIH", "sector", 2012),
    # --- international
    ("EFA", "international", 2008), ("VEA", "international", 2008),
    ("VWO", "international", 2008), ("FXI", "international", 2008),
    ("EWJ", "international", 2008), ("EWZ", "international", 2008),
    ("EWG", "international", 2008), ("EWU", "international", 2008),
    # --- rates and credit beyond TLT and HYG
    ("IEF", "rates", 2008), ("SHY", "rates", 2008), ("AGG", "rates", 2008),
    ("LQD", "credit", 2008), ("JNK", "credit", 2008), ("EMB", "credit", 2008),
    ("TIP", "rates", 2008),
    # --- the leveraged complex, which both P814 and P815 rank highly
    ("SPXL", "leveraged", 2009), ("TNA", "leveraged", 2009),
    ("FAS", "leveraged", 2009), ("SQQQ", "leveraged", 2011),
    ("NUGT", "leveraged", 2011), ("ERX", "leveraged", 2009),
]

EXCLUDED_AND_WHY = [
    {"symbols": "VXX, UVXY, SVXY, TVIX and the volatility complex",
     "why": "price is dominated by roll decay and by structural breaks in "
            "the products themselves; an opening range on an instrument "
            "that loses most of its value each year for mechanical reasons "
            "measures the roll, not the auction"},
    {"symbols": "single stocks",
     "why": "earnings gaps and idiosyncratic halts are a different risk "
            "object from an ETF auction, and the prop firms under study "
            "here are futures- and CFD-facing"},
    {"symbols": "the long tail of thematic ETFs",
     "why": "a resting stop order in a product quoting five cents wide is "
            "not the instrument this study has been measuring; the burden "
            "identity assumes a fill at the level"},
]


def classes() -> dict[str, str]:
    """symbol -> exposure class, for the fifteen and the forty-five alike."""
    base = {
        "QQQ": "index", "SPY": "index", "DIA": "index", "IWM": "index",
        "TQQQ": "leveraged", "SOXL": "leveraged",
        "SMH": "sector", "XLF": "sector", "XLE": "sector",
        "EEM": "international",
        "GLD": "commodity", "SLV": "commodity", "GDX": "commodity",
        "TLT": "rates", "HYG": "credit",
    }
    base.update({s: c for s, c, _y in EXPANSION})
    return base
