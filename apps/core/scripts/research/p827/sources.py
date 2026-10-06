"""P827 Q1 — every information source the brief names, graded.

The brief lists about thirty-seven candidate sources and says "do not
assume importance, measure importance". Measuring importance is only
possible for sources that exist in reachable data, so the first job is
to say which do. The vendor was probed directly for the two most
valuable missing ones:

    VIX    HTTP 404     VIXY, UVXY, VXX, ^VIX all 404 or 400
    DXY    HTTP 404     UUP, USDX also 404

A 404 rather than a 401 or 403 means the endpoint answered and the key
authenticated -- those symbols are simply not served. That is a clean
negative and it is recorded as UNAVAILABLE, not estimated.

WHAT IS ACTUALLY REACHABLE
--------------------------
Two caches, both already fetched by earlier milestones:

  p804/p810   sixteen US equities and ETFs at five minutes, 2008-2026,
              regular hours only: SPY QQQ IWM DIA TLT HYG GLD SLV GDX
              XLF XLE SMH EEM TQQQ SOXL NAS100USD
  p816        thirty-seven CFD and futures instruments at five
              minutes, 2016-2026, including the twelve FX pairs

Between them these cover treasuries, credit, sector rotation, size and
style, emerging markets, the metals complex and leveraged risk
appetite, which is most of what the brief means by intermarket
structure. They do not cover anything defined on an option book or an
exchange's internals.

THE TIMING RULE THAT MAKES THIS CAUSAL
--------------------------------------
The ORB decision is taken at 10:00 Eastern, when the opening range
closes. So for any OTHER instrument, everything up to 10:00 on the
same day is available, including its own 09:30-10:00 window. That is
the interesting part and the programme has never used it: not "what
did treasuries do yesterday" but "what are treasuries doing right now,
while my opening range forms".

Prior-day features are available trivially. Same-day opening-window
features are available because they close at the same moment the
decision is made, not after it.
"""

from __future__ import annotations

MEASURABLE, PROXY, CONSTRUCTED, UNAVAILABLE = (
    "MEASURABLE", "PROXY", "CONSTRUCTED", "UNAVAILABLE")

SOURCES: dict[str, tuple[str, str]] = {
    # --- already in the panel, measured by P812-P826 -------------
    "opening_range": (MEASURABLE, "the incumbent; x_width, x_or_high, "
                                  "x_or_low"),
    "opening_auction": (PROXY, "mic_auction_efficiency and "
                               "mic_discovery_efficiency, which are "
                               "bar-level footprints, not an auction"),
    "gap_structure": (MEASURABLE, "on_gap, on_gap_abs, on_gap_dir, "
                                  "on_gap_fill_prior"),
    "overnight_inventory": (PROXY, "on_inventory, built from bars"),
    "overnight_range": (MEASURABLE, "on_return, on_asia_return, "
                                    "on_london_return"),
    "session_range": (MEASURABLE, "x_width and the volatility layer"),
    "volatility": (MEASURABLE, "vol_atr14, vol_realized20/60, "
                               "vol_parkinson, vol_garman_klass"),
    "atr": (MEASURABLE, "vol_atr14"),
    "volatility_expansion": (MEASURABLE, "vol_expansion"),
    "volatility_compression": (MEASURABLE, "vol_compression"),
    "liquidity": (PROXY, "liq_* levels; no book, so these are price "
                         "levels rather than depth"),
    "participation": (PROXY, "mic_participation, mic_rel_volume"),
    "relative_volume": (MEASURABLE, "mic_rel_volume"),
    "microstructure": (PROXY, "the mic_ layer; P823 graded its parts"),
    "calendar_effects": (MEASURABLE, "the cal_ layer, sixteen fields"),
    "economic_calendar": (MEASURABLE, "cal_fomc, cal_nfp, "
                                      "cal_cpi_window"),
    "expiration_effects": (MEASURABLE, "cal_opex, cal_opex_week, "
                                       "cal_triple_witching"),

    # --- the new layer this milestone builds ---------------------
    "treasuries": (MEASURABLE, "TLT, five-minute, 2008-2026"),
    "credit": (MEASURABLE, "HYG"),
    "sector_rotation": (MEASURABLE, "XLF, XLE, SMH, GDX"),
    "breadth": (PROXY, "IWM against SPY: a size spread, not an "
                       "advance-decline line"),
    "equity_indexes": (MEASURABLE, "SPY, QQQ, IWM, DIA"),
    "emerging_markets": (MEASURABLE, "EEM"),
    "metals_complex": (MEASURABLE, "GLD, SLV, GDX"),
    "energy_complex": (MEASURABLE, "XLE plus WTICO, BCO, NATGAS"),
    "risk_on_risk_off": (CONSTRUCTED, "HYG minus TLT, and the "
                                      "leveraged pairs"),
    "intermarket_structure": (CONSTRUCTED, "the cross-asset opening "
                                           "window, built here"),
    "cross_asset": (CONSTRUCTED, "same"),
    "dollar": (CONSTRUCTED, "no DXY is served, so a dollar factor is "
                            "built from the seven USD pairs in the "
                            "panel"),

    # --- asked for, and not obtainable ---------------------------
    "vix": (UNAVAILABLE, "probed: VIX, ^VIX, VIXY, UVXY, VXX all 404 "
                         "or 400 from the vendor"),
    "yield_curve": (UNAVAILABLE, "TLT is the long end alone; no 2y or "
                                 "10y series is served, so a curve "
                                 "slope cannot be formed"),
    "market_internals": (UNAVAILABLE, "TICK, TRIN and advance-decline "
                                      "are exchange internals and are "
                                      "not served"),
    "dealer_positioning": (UNAVAILABLE, "requires dealer inventory "
                                        "data nobody publishes intraday"),
    "gamma_exposure": (UNAVAILABLE, "requires an option chain with "
                                    "open interest"),
    "options_positioning": (UNAVAILABLE, "same"),
    "macro_regimes": (PROXY, "approximated by the volatility and "
                             "calendar layers; no macro series is "
                             "served"),
}

# Reference instruments for the intermarket layer, and why each is in.
REFERENCES = {
    "TLT": "duration and the long end of the curve",
    "HYG": "credit risk appetite",
    "SPY": "the broad market",
    "QQQ": "growth and large-cap technology",
    "IWM": "small caps",
    "DIA": "old-economy large caps",
    "XLF": "financials",
    "XLE": "energy equities",
    "SMH": "semiconductors, the cyclical bellwether",
    "GDX": "gold miners, a levered proxy for the metal",
    "GLD": "gold",
    "SLV": "silver",
    "EEM": "emerging markets and the dollar's other side",
    "TQQQ": "three-times QQQ: leveraged risk appetite",
    "SOXL": "three-times semis",
}

COMPOSITES = {
    "risk_on": "HYG minus TLT: credit bid against duration bid",
    "breadth_spread": "IWM minus SPY: small caps against the index",
    "growth_spread": "QQQ minus DIA: growth against value",
    "miner_lead": "GDX minus GLD: equity leverage on the metal",
    "dollar_factor": "mean USD-direction return across the seven USD "
                     "pairs, since no dollar index is served",
}


def summary() -> dict:
    out: dict[str, list[str]] = {}
    for name, (grade, _why) in SOURCES.items():
        out.setdefault(grade, []).append(name)
    return {
        "counts": {k: len(v) for k, v in out.items()},
        "total": len(SOURCES),
        "by_grade": out,
        "probe": {"vix": "404", "dxy": "404",
                  "note": "404 not 401: the endpoint answered and the "
                          "key authenticated; the symbols are not "
                          "served"},
    }
