# Academic Research Pilot: Report (2026-11-11)

**Status:** complete; stopped for owner review.
**Spend:** $0. No paid data, no paid model calls, no protected data opened, no live trading.

| Item | Location |
|---|---|
| Rules frozen | commit `474da11`, before any outcome |
| Frozen rules document | `PILOT_PREREG.md` |
| Results | `pilot_results.json` (single run) |
| Claims, provenance and quotes | `hypotheses.json` |
| Sources and hashes | `paper_registry.json` |
| Ledger rows | `research/two_model/EXPERIMENT_REGISTRY.csv`: `AP-H02a` … `AP-H23` (12 rows) |
| Knowledge-base entries | `research/market_intelligence/knowledge_base/KB-AP-*-2026-11.json` (8 entries) |

**Evidence status.** Every result below is **development evidence** (stage R1) on NQ 2017–2021, data explored by more
than 40 earlier Aurum tests. **Nothing is independently validated.**

---

## 1. Actual coverage

| Measure | Count | Notes |
|---|---|---|
| Papers in the approved batch | 27 | All processed |
| Papers with metadata verified (Crossref) | 27 | All versions linked. 4 wrong-paper version matches rejected (§7) |
| Papers whose legal full text was obtained and read | **9** | W05, W07, W08, W11, W16, W23, W24, W25, W26. Read in the sections needed for rules, data, results and limits; not every appendix |
| Papers with abstract only | 12 | W01–W04, W06, W09, W10, W12, W15, W17, W20, W27. Journal paywall or SSRN only |
| Papers with metadata only (no text) | 6 | W13, W14, W18, W19, W21, W22 |
| Distinct claims (hypotheses) extracted | **34** | One record each in `hypotheses.json` |
| STATED fields with a verified quote | 37 of 37 | Exact match after whitespace normalisation; 0 failures |
| Hypotheses implemented and run | **12** | 11 primary tests plus 1 control |
| Statistical tests executed | **21** | 12 preregistered, plus 9 prespecified sensitivities |
| Synthetic tests | 13 | Specification, leakage, no-edge and planted-edge; all pass |
| Supported in development data | 2 | H23 (forecasting) and H04 (but see §4: equal to buy-and-hold) |
| **Independently validated** | **0** | |

### Departures from the extraction specification
* **One extraction pass, not two.** No model gateway without extra charges was available, so the two-draft
  reconciliation and the 20% second-reviewer audit were not run. Quotes were machine-verified instead. The owner may
  wish to spot-check `hypotheses.json`.
* **Two-column PDFs** (W05) give interleaved text, so some quotes are short fragments that do verify.

---

## 2. Classification of every paper

The classes are those of `AURUM_STRATEGY_EXTRACTION_SPEC.md` §4. Precedence: unavailable text, then theory, then
duplicate, then insufficient detail, then unavailable data, then assumptions, then direct.

| Work | Paper (first author, year) | Text | Claims and class | Outcome |
|---|---|---|---|---|
| W01 | Gao et al. 2018, *Market intraday momentum* | abstract | H01: **duplicate** of EX1 S2 | Linked; not rerun (EX1: −1.75 pts/trade [−4.36, +0.89]; Holm 1.00) |
| W02 | Baltussen et al. 2021, *Hedging demand and market intraday momentum* | abstract | H02a: **with assumptions**. H02b gamma mechanism: unavailable data. H02c reversal: insufficient detail | H02a inconclusive |
| W03 | Elaut et al. 2018, *Intraday momentum in FX markets* | abstract | H03: **unavailable data** (RUB-USD tick data) | — |
| W04 | Moskowitz, Ooi & Pedersen 2012, *Time series momentum* | AQR summary and data file | H04: **with assumptions** | Passes its rule; equal to buy-and-hold |
| W05 | Hurst, Ooi & Pedersen 2017, *A century of evidence on trend-following* | full | H05: **with assumptions** (single market; volatility estimator) | 17 months: no inference |
| W06 | Brock, Lakonishok & LeBaron 1992, *Simple technical trading rules* | abstract | H06: **insufficient detail** (rule parameters not in accessible text; not taken from memory) | — |
| W07 | Lo, Mamaysky & Wang 2000, *Foundations of technical analysis* | full | H07: **theoretical / method** (kernel pattern detection; related to SDZ and ONZ) | — |
| W08 | Lucca & Moench 2015, *The pre-FOMC announcement drift* | full (working paper SR512) | H08a: **with assumptions**. H08b control: with assumptions | H08a inconclusive; H08b null as predicted |
| W09 | Savor & Wilson 2013, *How much do investors care about macroeconomic risk?* | abstract | H09: **with assumptions** (CPI, NFP and FOMC days; no PPI) | Inconclusive |
| W10 | Bernile, Hu & Tang 2016, *Can information be locked up?* | abstract | H10: **unavailable data** (signed embargo-minute order flow) | — |
| W11 | Ai & Bansal 2018, *Risk preferences and the macroeconomic announcement premium* | full | H11: **theoretical** (equilibrium model for the H09 family) | — |
| W12 | Neuhierl & Weber 2019, *Monetary policy communication, policy slope…* | abstract | H12: **unavailable data** (fed funds futures curve) | — |
| W13 | Lou, Polk & Skouras 2019, *A tug of war* | none | H13: **unavailable text** | — |
| W14 | Hendershott et al. 2020, *Asset pricing: a tale of night and day* | none | H14: **unavailable text** | — |
| W15 | Cliff, Cooper & Gulen 2008, *Like night and day* | abstract | H15a, H15b: **with assumptions** | H15a inconclusive; H15b negative |
| W16 | Boyarchenko, Larsen & Whelan 2023, *The overnight drift* | full (SR917) | H16a: **direct**. H16b: with assumptions (order-imbalance proxy). H16c: unavailable data (VIX) | Inconclusive; not economic |
| W17 | Etula et al. 2019, *Dash for cash* | abstract | H17: **insufficient detail** (dates and windows not in the abstract) | — |
| W18 | Lakonishok & Smidt 1988, *Are seasonal anomalies real?* | none | H18: **unavailable text** | — |
| W19 | Ariel 1987, *A monthly effect in stock returns* | none | H19: **unavailable text** | — |
| W20 | Moreira & Muir 2017, *Volatility-managed portfolios* | abstract | H20: **with assumptions** (functional form) | **Negative** |
| W21 | Harvey et al. 2018, *The impact of volatility targeting* | none | H21: **unavailable text** | — |
| W22 | Corsi 2009, *A simple approximate long-memory model of realized volatility* | none | H22: **unavailable text** (HAR not implemented from memory) | — |
| W23 | Andersen, Bollerslev, Diebold & Labys 2003, *Modeling and forecasting realized volatility* | full (w8160) | H23: **with assumptions** (univariate AR(5); split) | **Supported (development)** |
| W24 | Bollerslev, Tauchen & Zhou 2009, *Expected stock returns and variance risk premia* | full (FEDS 2007-11) | H24: **unavailable data** (implied variance) | — |
| W25 | Nagel 2012, *Evaporating liquidity* | full (w17653) | H25: **unavailable data** (stock cross-section and VIX) | — |
| W26 | Cont, Kukanov & Stoikov 2014, *The price impact of order book events* | full (arXiv) | H26: **duplicate** of MD-F1, MD-F2, E-ECON-0 (closed: not economic) | Linked; not rerun |
| W27 | Kaminski & Lo 2014, *When do stop-loss rules stop losses?* | abstract | H27a: **theoretical**. H27b: insufficient detail (thresholds; needs bond data) | — |

### Claim counts by class (34 claims)

| Class | Claims |
|---|---|
| Directly reproducible | 1 |
| Reproducible with documented assumptions | 11 (10 implemented, plus the H08b control) |
| Requires unavailable data | 7 |
| Requires unavailable text | 6 |
| Insufficient methodological detail | 4 |
| Theoretical, or not a trading strategy | 3 |
| Duplicate, or previously tested | 2 |

---

## 3. Results (frozen run; NQ 2017–2021; development evidence)

**How to read the tables.**
* **Costs.** Base costs are 0.725 points per round trip (1 tick per fill + $4.50). Stress costs are 1.30 points.
* **Intervals.** 95% intervals come from a stationary block bootstrap.
* **p-values.** "p" is one-sided, in the paper's direction. Holm is applied across the 11 primaries.

### Trading-type claims

| ID | Claim | Effect (paper's direction) | Gross per trade | Net, base | Net, stress | p | Holm | Verdict |
|---|---|---|---|---|---|---|---|---|
| H02a | Rest-of-day → last 30 minutes | +1.67 pts [−0.22, +3.53] | +1.67 pts | +0.95 [−0.95, +2.81] | +0.37 | 0.042 | 0.37 | INCONCLUSIVE |
| H08a | Pre-FOMC 24 hours vs other days | +27.9 bp [−11.9, +66.9] | +37.5 pts (40.9 bp; paper 49 bp) | +36.8 [+18.0, +56.0] | +36.2 | 0.079 | 0.54 | INCONCLUSIVE |
| H08b | Control: pre-NFP/CPI | −15.3 bp [−48.0, +12.0] | — | — | — | two-sided 0.31 | — | NULL, AS THE PAPER PREDICTS |
| H09 | Announcement days vs other days | +7.7 bp [−16.2, +31.6] | +15.0 pts | +14.3 [+0.5, +27.5] | +13.7 | 0.27 | 1.00 | INCONCLUSIVE |
| H15a | Night minus day | +4.8 bp [−1.8, +12.0] | — | — | — | 0.077 | 0.54 | INCONCLUSIVE |
| H15b | First hour declines | +2.3 bp (opposite sign) | −2.19 pts (short) | −2.92 | −3.49 | 0.93 | 1.00 | **NEGATIVE** |
| H16a | 02:00–03:00 ET hour | +0.89 bp [−0.14, +2.03] (paper 1.48) | +0.74 pts | +0.02 [−0.97, +1.06] | −0.56 | 0.055 | 0.44 | INCONCLUSIVE |
| H16b | That hour, after a sell-off vs after an up day | +0.92 bp [−1.57, +3.28] | +1.05 pts | +0.32 | −0.25 | 0.23 | 1.00 | INCONCLUSIVE |

**Reading the event-only nets.** The positive net for H08a and H09 (holding only on event days) is mostly the
market's general rise. The comparison the papers make, event days against other days, is not significant.

### Forecasting claim (H23): out of sample 2020–2021, 403 days; parameters frozen on 2017–2019

| Model | QLIKE (lower is better) | Mincer–Zarnowitz R² | Slope |
|---|---|---|---|
| Long-memory realized volatility, d estimated (0.535) | **0.220** | **0.571** | 0.96 |
| Long-memory realized volatility, d = 0.401 (the paper's value) | 0.219 | 0.572 | 0.99 |
| GARCH(1,1) on daily returns | 0.283 | 0.498 | 0.89 |
| RiskMetrics (λ = 0.94) | 0.358 | 0.333 | 0.72 |
| Same model fitted to log absolute daily returns (VAR-ABS analogue) | 0.498 | 0.310 | 0.61 |

* Diebold–Mariano test against GARCH: t = 3.68, p = 0.0001, Holm 0.0013. Verdict **SUPPORTED_DEV**.
* This is the paper's result, transferred to NQ. ABDL report R² near 0.5 for FX in 1996–1999.

### Risk claim (H20): 52 months, equal volatility

| Measure | 1/RV managed | 1/vol (sensitivity) | Buy-and-hold |
|---|---|---|---|
| Sharpe ratio | 1.02 | 1.44 | 1.86 |
| Sharpe gain (95% interval) | −0.84 [−1.39, −0.30] | −0.42 [−0.74, +0.04] | — |
| Annual alpha | −2.0% [−10.6, +8.1] | −1.5% | — |
| Maximum drawdown | −13.0% | −12.8% | −11.4% |
| Worst month | −11.5% | −12.2% | −9.5% |
| 5% expected shortfall (monthly) | −7.7% | −8.5% | −7.2% |

Verdict **NEGATIVE**.

### Trend claims (monthly)

| Claim | Result | Verdict |
|---|---|---|
| H04 | 41 months: net +238 bp per month [+143, +343], p = 0.0002, Holm 0.002, so the rule's verdict is **SUPPORTED_DEV**. But the rule was **long in 100% of months**, with correlation 1.00 to buy-and-hold | See §4 |
| H05 | 17 usable months; no interval is possible (n < 20) | INCONCLUSIVE |

---

## 4. Findings: promising, inconclusive and negative

### Promising (development evidence only)
**H23: realized-volatility forecasting.** This is a methodology result, not a trading edge. On NQ, intraday
realized-volatility forecasts beat GARCH on daily returns by every measure. The result holds whether d is estimated
or set to the paper's value.

Recommendation: adopt it, labelled as development evidence, as the preferred **volatility input** for future Aurum
risk and sizing research. That use needs its own test.

Caveats:
* The out-of-sample window includes the 2020 volatility shock.
* The realized-volatility target excludes the 17:00–18:00 halt and the reopening gap, which favours models built on
  intraday data. QLIKE is sensitive to this; Mincer–Zarnowitz R² is not, and agrees.

### Not evidence of skill: H04
The rule passed its frozen test only because NQ rose. A 12-month trend rule in a five-year bull market is the same
as being long. The preregistered comparison against zero was a **design weakness**. Future trend tests must compare
with passive exposure. It is recorded as passing its stated rule, with this interpretation alongside.

### Inconclusive, with the more interesting point estimates

| ID | What was seen | Why it stays inconclusive |
|---|---|---|
| H08a pre-FOMC | Size near the published 49 bp (40.9 bp gross per window) | Only 22 meetings; the excess over other days was not significant; dominated by 2020 and by 2 drawdown meetings (+180 bp); most quarter-end meetings were lost to roll weeks |
| H16a European-open hour | The right sign, about 60% of the published size | Even if real, one NQ round trip costs about as much as the gross effect (break-even 0.74 pts against a 0.725 cost) |
| H02a rest-of-day momentum | Gross effect concentrated on high-volatility days | Same pattern as EX1 on the same data, which had no survivor. Same family; not independent |

### Negative (development data)

| ID | Result | Likely reason |
|---|---|---|
| H20 volatility management | Lowered NQ's Sharpe ratio and deepened its drawdown | The sample's one large volatility spike (March 2020) was followed by a fast rebound, which the rule under-owned |
| H15b first-hour decline | Did not appear; the sign was reversed | — |

---

## 5. Failure investigation (protocol §10; diagnosis only, no parameter changes)

| ID | Costs | Timing or look-ahead | Publication decay | Market transfer | Regime | Implementation | Fragility | Assumptions |
|---|---|---|---|---|---|---|---|---|
| H02a | Net interval spans 0; stress +0.37 | Strict 15:31 entry; the 15:30 variant gives the same result | Paper 2021; data partly before publication | Paper covers 60+ futures; NQ is one | Concentrated in high volatility (+5.0 bp vs −0.6 bp low) | Spec tests pass | Holm 0.37; same family as EX1 (fail) | Previous-close definition, entry time |
| H08a | Not cost-limited (37 pts gross) | 13:45 cut (stricter than the paper's 2:00 pm before 2:15 pm); the 13:30 variant: p = 0.038 | Post-sample (2017–2021 is after 2011), so decay is possible | SPX → NQ | 2020 = 129 bp per event; high-volatility events +88 bp | Roll-week exclusion removed 15 of 37 meetings | n = 22 | Window end time |
| H09 | Not cost-limited | 16:00 → 16:00 | Post-sample | Stocks → NQ | — | PPI missing | Difference interval −16 to +32 bp | Event set, window |
| H15a | Long-night net positive (market drift) | 16:00 → 09:30 | Paper 2008 | Stocks, ES → NQ | Day session positive in a bull market | — | Night − day interval spans 0 | NYSE hours |
| H15b | Losing at every cost | 09:30 → 10:30 | Paper 2008; the opening pattern may have changed | — | The short trade lost in every year (2017–2021) | — | — | — |
| H16a | **Cost-limited**: gross ≈ base cost | 02:00 → 03:00 last-trade prices | Paper sample includes 2017–2020: decay is not testable here | ES → NQ | High volatility +2.9 bp; drawdown +6.2 bp; low and normal ≈ 0 | Spec and planted-edge tests pass | Holm 0.44 | — |
| H16b | Stress net negative | — | — | — | — | Proxy, not order imbalance | — | Order-imbalance proxy (main limitation) |
| H20 | Turnover costs small | Uses the previous month's RV only (tested) | Paper 2017 | Equity factors → one index | One V-shaped crash in 52 months | Weight scaling preserves volatility (vol 14.67% vs 14.67%) | Sign holds for 1/vol too | Functional form |

**Programme-level lessons**
* **Compare against the right baseline.** Unconditional NQ drift in 2017–2021 is large: buy-and-hold had a Sharpe
  ratio of 1.86. Any long-biased rule tested against zero looks good. Event, session and trend claims must be tested
  against the same exposure on other days or against passive holding. This pilot did that for H08, H09, H15 and H16
  but not for H04.
* **The roll-week exclusion distorts event studies.** The held grid drops about 7 sessions per quarter. Any event
  tied to quarterly dates is under-sampled.
* **Many published intraday effects are at or below one NQ round trip.** The European-open hour is one example. The
  break-even cost should be checked first.

---

## 6. Exclusions and blockers

| Blocker | Claims affected | What would unblock it (owner decision; none taken) |
|---|---|---|
| No legal full text: SSRN blocks automation, which was not circumvented; journal paywalls | W01–W04, W06, W09, W10, W12, W15, W17, W20, W27 (abstract only); W13, W14, W18, W19, W21, W22 (none) | Copies the owner is entitled to; an Unpaywall contact address; an OpenAlex key |
| Options, implied-variance and VIX data | H02b, H16c, H24, H25 | CBOE or a vendor licence; not in the $0 scope |
| Signed order flow, embargo-minute data | H10, H16b (proper test) | Trades or MBO data with aggressor side (Databento has it; paid) |
| Fed funds futures curve | H12 | ZQ futures history (paid) |
| FX, bonds and the stock cross-section | H03, H25, H27b | Not held |
| Rule parameters not in accessible text | H06, H17, H27b, H02c | The full text |
| Duplicates of closed Aurum work | H01 (EX1 S2), H26 (MD-F1, MD-F2, E-ECON-0) | Only a new economic hypothesis and data not yet used |
| Theory or method only | H07, H11, H27a | Used as methodology, not as tests |

---

## 7. Integrity notes and disclosures
* **Freeze, then one run.** The rules were frozen at `474da11`. The run happened once afterwards. Before the freeze,
  only structural counts on real data were seen; no return statistics.
* **H05 p-value.** With n < 20 the bootstrap returns no interval. The NaN p-value is turned into 1.0 by the
  `min`/`max` arithmetic. That is conservative, and it is disclosed here.
* **Post-freeze metadata correction** (no rule changed). Four Crossref "versions" were different papers and are now
  rejected in `build_registry.py`:
  * W04 *Nonlinear Time Series Momentum* (2025);
  * W23 *Roughing it Up*;
  * W24 *Roughing up Beta*, two records.

  Five cached arXiv and NBER files from title searches were also different papers and are marked rejected:
  * W04 arXiv 1702.07374 and 1904.04912;
  * W23 arXiv 2504.15985 and NBER w11775;
  * W26 arXiv 0904.0900.
* **Knowledge-base schema.** Four lesson types were added to `mr1/knowledge.py`:
  * `DEVELOPMENT_SUPPORT_NOT_VALIDATED`;
  * `EFFECT_SMALLER_THAN_COSTS`;
  * `EXPOSURE_NOT_TIMING`;
  * `INCONCLUSIVE_UNDERPOWERED`.

  A replay test that assumed exactly one finding now counts all findings. A new test checks every claim of every
  entry against the frozen output it cites.
* **Knowledge-base scope.** The pilot did not compute M-R1's governed regime. Every pilot advisory is therefore
  `OUT_OF_SCOPE`, a conservative default, until that label is added.
* **Text storage.** No copyrighted text is committed. The cache, with full texts and abstracts, stays outside the
  repository. The repository holds metadata, SHA-256 hashes and quotes of at most 50 words.
* **Previous work.** Earlier research history and the protected periods are untouched. VAL 2022–2023 and the holdout
  2024–2026 were not read.

---

## 8. Recommendation for the next batch (not started)

**1. Before any new papers: fix the access gap.** Only 9 of 27 papers had a legal full text. Three owner decisions
would raise this the most:
* an OpenAlex free key;
* a role (non-personal) contact address for Crossref's polite pool and Unpaywall;
* or owner-supplied copies of key papers.

**2. Next batch: about 25 papers chosen for testability on held or cheap data.** Prefer:
* **open versions** (NBER, Fed, arXiv, author pages);
* **forecasting and risk papers**, which build on H23:
  * HAR (Corsi), whose full text is needed;
  * realized-measure loss functions and volatility-forecast evaluation;
  * jump-robust realized measures;
* **event-time papers** whose events avoid roll weeks, or a roll-inclusive grid;
* papers whose rules are fully stated.

Deprioritise:
* cross-sectional stock anomalies;
* options-based claims, until data exists;
* further intraday-momentum or overnight-pattern work on 2017–2021 NQ. That family is now tested three times on
  this data.

**3. Candidates for independent testing** (each needs its own preregistration and owner approval):

| Candidate | Data | Cost | Notes |
|---|---|---|---|
| H23 volatility input | NQ 1-minute 2010-06 → 2016-12 | Quoted $9.05 | Never used by Aurum; R3 for this mechanism |
| H08a pre-FOMC | The same data, 2011-04 → 2016 | Same purchase | After the paper's sample; never used by Aurum for this mechanism; about 45 meetings, still few |
| H08a, cheaper | The M-R2 hourly data | Quoted $0.739 | A 13:00 → 13:00 window. That dataset is also M-R2's discovery set, so sharing it must be accounted for in both Holm families |

**4. Data infrastructure ($0).** Check whether the held raw data includes the roll-week sessions for the next
contract. If it does, build a roll-inclusive grid, so that event studies stop losing quarter-end dates.

**5. Do not open VAL or the holdout** for any pilot result. None meets the programme's bar (t ≥ 3.0 on unused data,
Holm across a batch, deflated Sharpe ratio). H23 is a forecasting method, and its natural next test is the 2010–2016
data above.
