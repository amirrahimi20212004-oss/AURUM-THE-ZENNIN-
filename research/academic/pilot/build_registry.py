"""Academic pilot — hypothesis extraction registry (deterministic; quotes verified against the local text cache).

Every STATED field carries a quote of at most 50 words. A quote is accepted only if it occurs, after whitespace
normalisation, in the cached open text or the Crossref/arXiv abstract of that work (EXTRACTION_SPEC §2). A quote that
fails is turned into MISSING and the build reports it. The cache (texts, abstracts) lives outside the repository and is
never committed; only quotes, hashes and metadata are.

Extraction was a single manual pass (one reader). The spec's two-draft reconciliation could not be run at $0: no
model gateway without additional charges was available for automated drafts. This is a recorded deviation.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = Path("/home/user/aurum_data/academic_cache")

# text sources accepted per work (open full texts and abstracts); rejected false matches are listed separately
TEXTS = {
    "W05": ["W05_aqr_jpm2017.txt"], "W07": ["W07_nber_w7613.txt"], "W08": ["W08_nyfed_sr512.txt"],
    "W11": ["W11_nber_w22527.txt"], "W16": ["W16_nyfed_sr917.txt"], "W23": ["W23_nber_w8160.decoded.txt"],
    "W24": ["W24_feds_2007_11.txt"], "W25": ["W25_nber_w17653.txt"], "W26": ["W26_arxiv_1011.6402v3.txt"],
    "W04": ["W04_aqr_page.txt"],
}
REJECTED = {
    "W04_arxiv_1702.07374v1": "different paper (time-series momentum in Chinese stock indices); title-search false match",
    "W04_arxiv_1904.04912v3": "different paper (deep-learning momentum); title-search false match",
    "W23_arxiv_2504.15985v2": "different paper; title-search false match",
    "W23_nber_w11775": "different paper ('Roughing it up', Andersen, Bollerslev & Diebold); same authors, not W23",
    "W26_arxiv_0904.0900v3": "different paper (Eisler, Bouchaud & Kockelkoren, order-book events); not W26",
}
REJECTED_VERSIONS = {   # Crossref title-search matches that are different papers (post-freeze metadata correction)
    "10.2139/ssrn.5933974": "W04: 'Nonlinear Time Series Momentum' (2025), a different paper",
    "10.3386/w11775": "W23: 'Roughing it Up' (2005), a different paper",
    "10.2139/ssrn.2534007": "W24: 'Roughing up Beta' (2014), a different paper",
    "10.1016/j.jfineco.2016.02.001": "W24: 'Roughing up beta' (2016), a different paper",
}
REJECTED_ABSTRACT_SOURCES = {"arxiv:1702.07374v1", "arxiv:1904.04912v3", "arxiv:2504.15985v2", "arxiv:0904.0900v3"}


def norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\ufb01", "fi").replace("ﬂ", "fl").replace("&amp;", "&")
    return re.sub(r"\s+", " ", s).strip()


def corpus(work: str) -> dict:
    out = {}
    for f in TEXTS.get(work, []):
        out[f] = norm((CACHE / f).read_text(errors="ignore"))
    A = json.load(open(CACHE / "abstracts.json")).get(work, [])
    for a in A:
        if a["source"] not in REJECTED_ABSTRACT_SOURCES:
            out["abstract:" + a["source"]] = norm(a["text"])
    return out


def S(q, where="text"):
    return dict(kind="STATED", quote=q)


def D(rule, q=None):
    return dict(kind="DERIVED", rule=rule, **({"quote": q} if q else {}))


def A(why, choice, alt):
    return dict(kind="ASSUMED", why=why, choice=choice, alternative=alt)


def M(what):
    return dict(kind="MISSING", note=what)


TA = "full text (open)"
AB = "abstract only"
NT = "metadata only"

# ------------------------------------------------------------------ per-work access and claims
WORKS = {
 "W01": dict(text=AB, why_text="journal paywalled; working paper on SSRN (automated access blocked, not circumvented)"),
 "W02": dict(text=AB, why_text="journal paywalled; working paper on SSRN only"),
 "W03": dict(text=AB, why_text="journal paywalled; working paper on SSRN only"),
 "W04": dict(text=AB, why_text="journal paywalled; AQR summary page and AQR-published data file read; arXiv title matches were different papers"),
 "W05": dict(text=TA, why_text="AQR-hosted PDF of the JPM article"),
 "W06": dict(text=AB, why_text="Wiley paywall; no open version found"),
 "W07": dict(text=TA, why_text="NBER working paper w7613"),
 "W08": dict(text=TA, why_text="New York Fed Staff Report 512 (working-paper version; journal JF 2015 paywalled)"),
 "W09": dict(text=AB, why_text="journal paywalled; SSRN-only working paper; Crossref abstract is a project description"),
 "W10": dict(text=AB, why_text="journal paywalled; SSRN only"),
 "W11": dict(text=TA, why_text="NBER working paper w22527"),
 "W12": dict(text=AB, why_text="journal paywalled; SSRN only"),
 "W13": dict(text=NT, why_text="no open version or abstract reachable"),
 "W14": dict(text=NT, why_text="no open version or abstract reachable"),
 "W15": dict(text=AB, why_text="SSRN working paper only (abstract via Crossref)"),
 "W16": dict(text=TA, why_text="New York Fed Staff Report 917 (working-paper version; journal RFS 2023 paywalled)"),
 "W17": dict(text=AB, why_text="journal paywalled; SSRN only"),
 "W18": dict(text=NT, why_text="no open version or abstract reachable"),
 "W19": dict(text=NT, why_text="no open version or abstract reachable"),
 "W20": dict(text=AB, why_text="journal paywalled; NBER/SSRN versions not reachable as open text from here"),
 "W21": dict(text=NT, why_text="no open version or abstract reachable"),
 "W22": dict(text=NT, why_text="no open version or abstract reachable"),
 "W23": dict(text=TA, why_text="NBER working paper w8160 (glyph-encoded PDF, decoded deterministically)"),
 "W24": dict(text=TA, why_text="FEDS 2007-11 working paper (two-author version; journal RFS 2009 has three authors)"),
 "W25": dict(text=TA, why_text="NBER working paper w17653"),
 "W26": dict(text=TA, why_text="arXiv 1011.6402v3"),
 "W27": dict(text=AB, why_text="journal paywalled; SSRN abstract via Crossref; MIT author page had no PDF link"),
}

FAM = {
 "IM": "intraday momentum (last half hour)", "TS": "time-series momentum / trend", "TR": "technical trading rules",
 "PA": "price-pattern recognition", "FOMC": "pre-scheduled-announcement drift", "ANN": "announcement-day premium",
 "INF": "informed trading before announcements", "MP": "monetary-policy expectations", "ON": "overnight vs intraday returns",
 "OD": "overnight drift at the European open", "CAL": "calendar / payment-cycle effects", "VM": "volatility management",
 "VF": "realized-volatility forecasting", "VRP": "variance risk premium", "LIQ": "liquidity provision returns",
 "OFI": "order-flow imbalance price impact", "SL": "stop-loss rules",
}

C_DIRECT, C_ASSUMED, C_DATA, C_DETAIL, C_THEORY, C_DUP, C_TEXT = (
    "directly_reproducible", "reproducible_with_documented_assumptions", "requires_unavailable_data",
    "insufficient_methodological_detail", "theoretical_or_not_a_trading_strategy", "duplicate_or_previously_tested",
    "requires_unavailable_text")

CLAIMS = [
 # ---------------- intraday momentum
 dict(id="H01", work="W01", family="IM", cls=C_DUP,
      claim="The first half-hour return since the previous close predicts the last half-hour return (SPY 1993-2013).",
      fields=dict(signal=S("the first half-hour return on the market since the previous day's market close predicts the last half-hour return"),
                  conditions=S("stronger on more volatile days, on higher volume days, on recession days, and on major macroeconomic news release days"),
                  sample=S("S&P 500 ETF from 1993–2013")),
      aurum="EX1 strategy S2 (same signal on 2017-2021 NQ: -1.75 pts/trade [-4.36, +0.89]; high-volatility conditional H1 +2.98, Holm p = 1.00). Linked, not rerun.",
      implemented=False),
 dict(id="H02a", work="W02", family="IM", cls=C_ASSUMED,
      claim="The rest-of-day return (previous close to 30 minutes before the close) positively predicts the last-30-minute return.",
      fields=dict(signal=S("The return during the last 30 minutes before the marketclose is positively predicted by the return during the rest of the day (from previous marketclose to the last 30 minutes)"),
                  markets=S("intraday returns on over 60 futures on equities,bonds, commodities, and currencies between 1974 and 2020"),
                  close_time=D("NQ's regular-session reference close is 16:00 ET (cash close; CME equity-index settlement window), so 'last 30 minutes' = 15:30-16:00"),
                  entry=A("the abstract does not say how the prediction is traded", "enter at 15:31 (close of the 15:30 bar, after the signal is known) in the sign of the signal, exit 16:00", "enter at 15:30 using the 15:29 close as signal (sensitivity)"),
                  sizing=A("not stated in the abstract", "one contract per day", "none (sign-only rule has no free size parameter)"),
                  previous_close=A("paper's 'previous market close' for futures is not defined in the abstract", "previous session 16:00 ET price", "previous 17:00 Globex close")),
      aurum="Same family as EX1 S2 (intraday momentum on 2017-2021 NQ). Not independent evidence.",
      implemented=True),
 dict(id="H02b", work="W02", family="IM", cls=C_DATA,
      claim="Intraday momentum is linked to gamma hedging demand of option market makers and leveraged ETFs.",
      fields=dict(mechanism=S("links marketintraday momentum to the gamma hedging demand from market participants such as marketmakers of options and leveraged ETFs")),
      blocker="needs options open interest / dealer gamma and leveraged-ETF flows (not held, not free)", implemented=False),
 dict(id="H02c", work="W02", family="IM", cls=C_DETAIL,
      claim="The last-30-minute move reverts over the next days.",
      fields=dict(statement=S("reverts over the next days"), horizon=M("number of days and measurement of the reversal not in the abstract")),
      implemented=False),
 dict(id="H03", work="W03", family="IM", cls=C_DATA,
      claim="Intraday momentum (first half hour -> last half hour) in RUB-USD; consistent with liquidity providers' overnight risk aversion.",
      fields=dict(sample=S("Moscow Interbank Currency Exchange (MICEX) for the period 2005 to 2014")),
      blocker="RUB-USD MICEX tick data not held", implemented=False),
 # ---------------- trend
 dict(id="H04", work="W04", family="TS", cls=C_ASSUMED,
      claim="A security's own past 12-month excess return predicts its future return (time-series momentum).",
      fields=dict(signal=S("We find that the past 12-month excess return of each instrument is a positive predictor of its future return"),
                  persistence=S("persists for about a year and then partially reverses over longer horizons"),
                  holding=A("holding period per position not quoted from accessible text", "one month, rebalanced monthly", "none run (monthly is the only horizon testable on 57 months)"),
                  sizing=A("journal scales by ex-ante volatility; exact estimator not in accessible text", "unit position (sign only); the volatility-scaled H05 covers scaling", "volatility-scaled (H05)")),
      aurum="No prior Aurum test of monthly NQ trend. Same family as H05.", implemented=True,
      note="Single market and ~45 testable months: the test has almost no power; reported as descriptive."),
 dict(id="H05", work="W05", family="TS", cls=C_ASSUMED,
      claim="Equal-weight blend of 1-, 3- and 12-month time-series momentum signals, scaled to 10% annualized ex-ante volatility, rebalanced monthly.",
      fields=dict(signal=S("bination of 1-month, 3-month, and 12-month time-"), rebalance=S("The strategy is rebalanced each month"),
                  target_vol=S("target of 10% annualized"), universe=S("67 markets across four major asset classes"),
                  vol_history=S("requires three years of past data to estimate volatilities"),
                  vol_estimator=A("estimator form (weighting, return frequency) not legible in the accessible text", "standard deviation of the last 36 monthly returns, equally weighted", "none run (20 testable months)"),
                  signal_sign=D("time-series momentum is long after a positive and short after a negative past return (W04 stated definition: past excess return is a positive predictor)"),
                  universe_nq=A("paper diversifies across 67 markets; only NQ is held", "NQ alone", "none")),
      aurum="No prior Aurum test. Single-market NQ version is a deviation (paper diversifies across 67 markets).", implemented=True,
      note="After 36 months of volatility history only ~20 months remain: descriptive only."),
 dict(id="H06", work="W06", family="TR", cls=C_DETAIL,
      claim="Moving-average and trading-range-break rules on the Dow 1897-1986 earn returns inconsistent with random walk, AR(1), GARCH-M and EGARCH nulls.",
      fields=dict(rules=S("moving average and trading range break"), parameters=M("rule lengths and bands are not in the accessible abstract; not taken from memory")),
      implemented=False),
 dict(id="H07", work="W07", family="PA", cls=C_THEORY,
      claim="Kernel-regression detection of technical patterns; conditional return distributions after patterns differ from unconditional ones.",
      fields=dict(method=S("nonparametric kernel regression")),
      aurum="Related to SDZ and ONZ (price-structure zones; no incremental edge). Methodology only; no trading rule to test.", implemented=False),
 # ---------------- announcements
 dict(id="H08a", work="W08", family="FOMC", cls=C_ASSUMED,
      claim="U.S. equities rise in the 24 hours before scheduled FOMC announcements.",
      fields=dict(window=S("24-hour period from 2 pm on the day before a scheduled FOMC announcement until 2 pm on the day of a scheduled FOMC announcement, or about fifteen minutes before the announcement"),
                  size=S("increased 49 basis points in the 24 hours before scheduled FOMC announcements"),
                  sample=S("From September 1994 to March 2011, FOMC statements were regularly released at, or a few minutes after, 2:15 pm"),
                  window_2017=A("statements moved to 14:00 ET in 2013; the paper's window ends ~15 minutes before release", "13:45 -> 13:45 ET (15 minutes before the 14:00 release)", "14:00 -> 14:00 is not causal-safe; 13:30 -> 13:30 (sensitivity)"),
                  instrument=A("paper uses SPX; NQ is a transfer", "NQ front contract", "none (ES not held)")),
      aurum="No prior Aurum test of pre-FOMC drift. Post-publication period (2017-2021 after 2011 sample end) but Aurum DEV data: development evidence.",
      implemented=True),
 dict(id="H08b", work="W08", family="FOMC", cls=C_ASSUMED,
      claim="No comparable pre-announcement drift before other major U.S. macro releases (control claim).",
      fields=dict(window=A("paper's comparison window for other releases not quoted", "08:15 -> 08:15 ET before 08:30 NFP and CPI", "none"),
                  statement=S("none of the other macroeconomic releases feature statistically significant pre-announcement returns in the 1994-2011 sample")),
      implemented=True, note="Control: expected null."),
 dict(id="H09", work="W09", family="ANN", cls=C_ASSUMED,
      claim="Average stock-market excess returns are much higher on days of scheduled inflation, unemployment and interest-rate announcements.",
      fields=dict(mechanism=S("Risk-averse investors who know that they will be exposed to higher risk should then demand, and in equilibrium receive, a higher expected excess return during those times"),
                  event_days=A("calendar held: CPI, NFP, FOMC; PPI not held", "CPI, NFP, scheduled FOMC days", "FOMC only, NFP+CPI only (reported by subgroup)"),
                  return_window=A("abstract does not define the daily window for futures", "16:00 -> 16:00 ET close-to-close", "none")),
      aurum="No prior Aurum test of the announcement-day premium; MR2 uses a release flag as a feature (not run).", implemented=True),
 dict(id="H10", work="W10", family="INF", cls=C_DATA,
      claim="E-mini order imbalances during FOMC embargoes predict the policy surprise.",
      fields=dict(statement=S("The E-mini S&P 500 futures' abnormal order imbalances are in the direction of subsequent policy surprises")),
      blocker="needs signed order flow in the embargo minutes and policy-surprise measures (fed funds futures); trade signs not in held 1-min OHLCV", implemented=False),
 dict(id="H11", work="W11", family="ANN", cls=C_THEORY,
      claim="An equilibrium model in which the announcement premium reflects generalized risk sensitivity.",
      aurum="Theory for the H09 family.", implemented=False),
 dict(id="H12", work="W12", family="MP", cls=C_DATA,
      claim="A slope factor from fed funds futures of different horizons predicts weekly stock returns.",
      fields=dict(signal=S("The slope factor is constructed from changes in federal funds futures of different horizons")),
      blocker="fed funds futures term structure not held", implemented=False),
 dict(id="H13", work="W13", family="ON", cls=C_TEXT, claim="Overnight vs intraday cross-sectional return components (title only).", implemented=False),
 dict(id="H14", work="W14", family="ON", cls=C_TEXT, claim="Asset pricing differs between night and day (title only).", implemented=False),
 dict(id="H15a", work="W15", family="ON", cls=C_ASSUMED,
      claim="The U.S. equity premium is earned overnight (close to open); returns during the day are close to zero.",
      fields=dict(statement=S("the returns during the night are strongly positive, and returns during the day are close to zero and sometimes negative"),
                  scope=S("futures contracts on equity indexes"),
                  times=D("night = previous 16:00 ET close to 09:30 ET open; day = 09:30 -> 16:00 (NYSE hours: 'day (open to close) and night (close to open)')", None),
                  instrument=A("paper covers equity-index futures broadly", "NQ", "none")),
      aurum="Related to ONZ (overnight zones; no edge) but a different claim (unconditional session premium).", implemented=True),
 dict(id="H15b", work="W15", family="ON", cls=C_ASSUMED,
      claim="High opening prices subsequently decline in the first hour of trading.",
      fields=dict(statement=S("The effect is driven in part by high opening prices which subsequently decline in the first hour of trading"),
                  window=D("first hour = 09:30 -> 10:30 ET")),
      implemented=True),
 dict(id="H16a", work="W16", family="OD", cls=C_DIRECT,
      claim="U.S. equity-index futures earn positive returns in the 02:00-03:00 ET hour (European open).",
      fields=dict(window=S("paying special attention attention to 2:00 – 3:00, which in economic and statistical terms is the salient hour of the day"),
                  size=S("averaging 3.7% on an annualized basis (1.48 basis points per day)"),
                  persistence=S("they are positive in 20 out of 23 years since 1998")),
      aurum="ONZ studied overnight price zones (no edge); this hour-of-day claim is new to Aurum. Overlaps the paper's own sample (1998-2020) for 2017-2020: R1, also partly R0.",
      implemented=True),
 dict(id="H16b", work="W16", family="OD", cls=C_ASSUMED,
      claim="Overnight reversals are much stronger after U.S. sell-offs (negative closing order imbalance).",
      fields=dict(statement=S("price reversals following market sell-offs are much stronger"),
                  proxy=A("closing order imbalance needs signed volume (not in held OHLCV)", "previous regular-session return 09:30 -> 16:00 < 0", "none")),
      implemented=True),
 dict(id="H16c", work="W16", family="OD", cls=C_DATA,
      claim="Overnight drift is larger after days with higher end-of-day VIX.",
      fields=dict(statement=S("average overnight returns are higher following days with greater end-of-day levels of the VIX")),
      blocker="VIX not reachable (CBOE not on the allowlist)", implemented=False),
 dict(id="H17", work="W17", family="CAL", cls=C_DETAIL,
      claim="Month-end cash needs of institutions create systematic price patterns around payment dates.",
      fields=dict(dates=M("key dates and windows are not in the abstract")), implemented=False),
 dict(id="H18", work="W18", family="CAL", cls=C_TEXT, claim="Seasonal anomalies over ninety years (title only).", implemented=False),
 dict(id="H19", work="W19", family="CAL", cls=C_TEXT, claim="A monthly effect in stock returns (title only).", implemented=False),
 dict(id="H20", work="W20", family="VM", cls=C_ASSUMED,
      claim="Portfolios that take less risk when volatility is high raise Sharpe ratios and produce alphas.",
      fields=dict(statement=S("Managed portfolios that take less risk when volatility is high produce large alphas, substantially increase factor Sharpe ratios"),
                  weight=A("functional form not in the abstract", "weight ∝ 1 / previous-month realized variance (sum of squared daily returns), scaled to equal full-sample volatility", "1 / previous-month realized volatility (sensitivity)"),
                  rebalance=A("not in the abstract", "monthly", "none")),
      aurum="No prior Aurum test of volatility management.", implemented=True,
      note="Risk-management claim: evaluated on Sharpe, alpha vs buy-and-hold, drawdown and tails, not on a trading threshold."),
 dict(id="H21", work="W21", family="VM", cls=C_TEXT, claim="Volatility targeting reduces tail risk (title only).", implemented=False),
 dict(id="H22", work="W22", family="VF", cls=C_TEXT, claim="HAR model of realized volatility (title only; methodology widely known but text not accessed).", implemented=False),
 dict(id="H23", work="W23", family="VF", cls=C_ASSUMED,
      claim="A long-memory model fitted to realized volatility from 30-minute returns forecasts better than GARCH-type models on daily returns.",
      fields=dict(sampling=S("equally-spaced thirty-minute returns strikes a satisfactory balance"),
                  filter=S("the filter (1-L)0.401. It is evident that this single fractional differencing operator eliminates the bulk of the serial dependence"),
                  benchmark=S("highly influential RiskMetrics"),
                  evaluation=S("out-of-sample forecast evaluation period covering the 596 days from December 2, 1996 through June 30, 1999"),
                  model_order=A("paper fits a fifth-order VAR on two FX rates; NQ is univariate", "AR(5) on fractionally differenced log realized standard deviation", "d fixed at the paper's 0.401 (sensitivity) vs d estimated by GPH on the estimation sample"),
                  split=A("paper: 10 years in-sample, 2.5 years out-of-sample", "estimate before 2020-01-01, evaluate 2020-01-01 -> 2021-12-31 one-step-ahead with frozen parameters", "none")),
      aurum="No prior Aurum volatility-forecasting test.", implemented=True,
      note="Forecasting claim: evaluated with QLIKE, Mincer-Zarnowitz R2 and Diebold-Mariano, not trading metrics."),
 dict(id="H24", work="W24", family="VRP", cls=C_DATA,
      claim="The variance risk premium (implied minus realized variance) predicts quarterly stock returns.",
      blocker="needs VIX or option-implied variance (not reachable)", implemented=False),
 dict(id="H25", work="W25", family="LIQ", cls=C_DATA,
      claim="Returns of short-term reversal strategies (liquidity provision) rise with the VIX.",
      blocker="needs the stock cross-section and VIX", implemented=False),
 dict(id="H26", work="W26", family="OFI", cls=C_DUP,
      claim="Order-flow imbalance at the best quotes explains contemporaneous price changes linearly.",
      aurum="MD-F1, MD-F2, E-ECON-0 (order-flow imbalance on NQ; closed: economically non-viable). Linked, not rerun.", implemented=False),
 dict(id="H27a", work="W27", family="SL", cls=C_THEORY,
      claim="Under a random walk, simple 0/1 stop-loss rules always reduce expected return; with momentum they can add value.",
      fields=dict(statement=S("We show that under the Random Walk Hypothesis, simple 0/1 stop-loss rules always decrease a strategy's expected return, but in the presence of momentum, stop-loss rules can add value")),
      implemented=False),
 dict(id="H27b", work="W27", family="SL", cls=C_DETAIL,
      claim="Empirical stop-loss rules switching from equities to bonds add value (1950-2004 working paper; 1950-2008 journal).",
      fields=dict(parameters=M("thresholds and re-entry rules not in the abstract"), data=M("needs long-bond returns (not held)")),
      implemented=False),
]


def build():
    log, n_ok, n_bad = [], 0, 0
    for c in CLAIMS:
        cor = corpus(c["work"])
        for k, f in c.get("fields", {}).items():
            q = f.get("quote")
            if not q:
                continue
            hits = [src for src, t in cor.items() if norm(q) in t]
            if len(q.split()) > 50 or not hits:
                log.append(f"{c['id']}.{k}: quote not verified -> MISSING")
                c["fields"][k] = M(f"quote failed verification: {q[:60]}")
                n_bad += 1
            else:
                f["verified_in"] = hits[0]
                n_ok += 1
    works = json.load(open(HERE / "paper_registry.json"))["works"]
    for w in works:
        meta = WORKS[w["work_id"]]
        w["text_access"], w["text_access_note"] = meta["text"], meta["why_text"]
        for t in w.get("open_texts", []):
            stem = Path(t.get("file", t.get("path", ""))).stem
            if stem in REJECTED:
                t["rejected"] = REJECTED[stem]
        w["abstract_sources_rejected"] = [s for s in w.get("abstract_sources", []) if s in REJECTED_ABSTRACT_SOURCES]
    out = dict(built_utc="2026-11-11", spec="research/academic/AURUM_STRATEGY_EXTRACTION_SPEC.md",
               families=FAM, claims=CLAIMS, works=[{k: w[k] for k in ("work_id", "title", "first_author", "journal_doi",
               "text_access", "text_access_note")} | dict(versions=[v["doi"] for v in w["versions"] if v["doi"] not in REJECTED_VERSIONS],
               open_texts=w.get("open_texts", []), abstract_sources_rejected=w["abstract_sources_rejected"]) for w in works],
               rejected_false_matches=REJECTED, rejected_versions=REJECTED_VERSIONS, quote_check=dict(verified=n_ok, failed=n_bad, log=log),
               extraction_passes="one manual pass (deviation from the two-draft rule; see module docstring)")
    json.dump(out, open(HERE / "hypotheses.json", "w"), indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    o = build()
    print(json.dumps(o["quote_check"], indent=1))
    from collections import Counter
    print(Counter(c["cls"] for c in o["claims"]), len(o["claims"]), sum(c["implemented"] for c in o["claims"]))
