# P908 — Retail Trend Feasibility

**Run:** 2026-10-08.
**Code:** `apps/core/scripts/research/p908/`
- `model.py`: degradation model, 20,000-draw Monte Carlo per scenario;
- `capital.py`: P906 engine and Registry v2, unchanged;
- `verdict.py`.

**Outputs:** `model.json`, `capital.json`, `verdict.json`.

No backtest, no parameter search, no strategy. Inputs are literature anchors, FTMO's published constraints and stated assumptions, each a (low, mode, high) range. The burden of proof was on trend.

## Verdict

**Trend does not deserve replication funding yet. It deserves one cheap measurement first.**

At retail-typical CFD financing markups, a diversified trend book on FTMO's universe keeps a median net Sharpe of **0.05**. That is **+0.003 R**, against a target of **+0.02 R** (Sharpe 0.32). The edge survives breadth, execution and conduct. It does not survive **financing**.

The arithmetic that kills it is structural:
- A volatility-targeted book carries a notional of **G ≈ 15 × its volatility**, mostly in low-volatility FX.
- Every **1% a year** of average swap markup over futures-equivalent carry therefore costs **~0.15 of Sharpe**.
- The **swap kill threshold** is an average markup of **~0.07% a year** for +0.02 R in the median world, and **~0.9% a year** even in an optimistic (90th-percentile) world.
- Retail CFD markups are typically **1–3% a year**.

FTMO's actual swap tables sit inside its trading platform and could not be read. That single unknown decides the question, and reading it costs nothing (section 11).

| | estimate |
|---|---|
| P(trend viable, ≥ +0.01 R net) | **0.37** |
| P(≥ +0.02 R net) | **0.085** (P907 assumed 0.40) |
| P(≥ +0.05 R net) | **< 0.001** |
| P(becomes a capital-acquisition engine) | **0.07** |
| validation time | **~1 week** (swap ledger), then ~4–5 months historical replication and ~6 months forward |
| annual value if it reaches +0.02 R | **$1,000–2,700 ECAV per $1,000 of fees**, of which only **+$460–700** is the edge's own contribution |

The last row matters. The P906 engine gives *any* compliant zero-net-edge stream a positive FTMO ECAV ($550–2,050), because FTMO's uncapped payouts are a free option. Trend research buys only the increment, about **$460–700 a year per $1,000 of fees at +0.02 R**. At the expected +0.003 R it is about **$70–120**.

## Phase 1 — The institutional edge

| variant | what it is | mechanism | evidence | Sharpe range | known failures | capacity |
|---|---|---|---|---|---|---|
| Time-series momentum (TSMOM) | each market long if its own past return > 0, short otherwise; volatility-scaled | under-reaction then herding; hedgers and slow institutions pay; crisis convexity | Moskowitz-Ooi-Pedersen (2012), 58 futures 1985–2009; Hurst-Ooi-Pedersen, 1880–2016 | 0.7–1.0 gross in-sample; ~0.5 forward | Huang et al. (2020): asset-level predictability is statistically weak, pooled t-stats unreliable under bootstrap. Kim-Tse-Wald (2016): returns driven mainly by volatility scaling | large, but liquid-futures only |
| Cross-sectional momentum | long relative winners, short losers across assets | relative under-reaction | Asness-Moskowitz-Pedersen (2013) | 0.3–0.6 | momentum crashes | moderate |
| Managed futures / CTA | the industry wrapper: mostly TSMOM, some carry, discretion | as TSMOM | SG CTA Index since 2000: Sharpe 0.56 net (CFM) | 0.3–0.6 net of fees | 2009–2018 "lost decade" ≈ flat | $300bn+ industry |
| CTA trend (SG Trend Index) | the trend-only subset | as TSMOM | 2000–2023 Sharpe **0.47** net; 2009–2018 **0.4% a year**; 2019–Feb 2023 Sharpe 1.1; trailing 12 months ≈ −18% in May 2025 | 0.0–1.1 by decade | long flat spells; regime dependence; manager dispersion ~15% in 2024 at 0.78 correlation | crowded |
| Long-term (6–12 months) | slow signals, few trades | as TSMOM | the core of MOP / HOP | higher Sharpe per trade, lower turnover | slow to reverse at turns | high |
| Medium-term (1–3 months) | the bulk of CTA risk | as TSMOM | industry standard | similar | whipsaw in ranges | high |

**What institutions actually harvest:**
- **Universe:** 60–100 futures, of which 20–30 are rates and bonds.
- **Costs:** near-zero financing, since futures embed the rate.
- **Construction:** multi-speed signal blends.
- **Gross result:** forward Sharpe ~0.55 (range 0.30–0.85) **before fees**.

The bond leg was its best single sector over 1980–2020.

## Phase 2 — Retail replication gap

| advantage institutions hold | retail / FTMO position | Sharpe lost (model range, mode) |
|---|---|---|
| universe: rates and bonds, STIR, 60–100 markets | FTMO lists no bonds or rates; ~166 symbols collapse to **~16.6 independent bets** (14 indices ≈ 2.6 bets; 28 FX majors ≈ 5 bets) | breadth ×0.92 vs a 30-bet universe, plus a bond-sector premium −5% to −20%. Net factor ×0.81 (median) |
| financing: futures embed carry; no markup | CFD swaps = benchmark ± markup, on ~15× notional per unit volatility | **−0.28 (median)**; see Phase 4 |
| execution: futures at 1 tick, block trades | CFD spreads (US500 0.55, EURUSD 0.88 pips) on ~150 trades a year | −0.01 to −0.06 (0.03) |
| portfolio construction: multi-speed, risk-parity, regime overlays | a single, unoptimised speed | 0 to −0.12 (0.05) |
| rebalancing at negligible cost | volatility-target turnover at CFD spreads | −0.01 to −0.04 (0.02) |
| data: back-adjusted futures | cash-index CFDs with dividend-adjusted swaps | 0 to −0.03 (0.01) |
| leverage on demand | FTMO Swing caps: FX 1:30, indices 1:15, metals 1:9, **commodities and crypto 1:1** | not a Sharpe cost; a sizing ceiling (Phase 6) |
| liquidity access | retail size is tiny | 0 |

**Decomposition, median world:**

| step | Sharpe |
|---|---|
| institutional gross | **0.56** |
| retail universe (breadth, no bonds) | **0.45** |
| financing | −0.28 |
| execution + construction + rebalancing + data | −0.13 |
| **FTMO net** | **0.05** |

## Phase 3 — FTMO constraint analysis

| constraint | FTMO 1-Step | FTMO 2-Step | FTMO Swing type |
|---|---|---|---|
| overnight holding | allowed | allowed | allowed |
| weekend holding | evaluation: allowed. **Funded Standard: must close before the weekend** | same | **allowed throughout** |
| swap costs | per instrument, "subject to regular changes" (dividends, rate differentials), triple on Wednesday | same | same |
| maximum risk | 3% daily (from the midnight balance), 10% max loss trailing EOD | 5% daily, 10% static | leverage 1:30 FX, 1:15 indices, 1:9 metals, 1:1 commodities and crypto |
| conduct | 1–1.5% recommended per trade *idea*; correlated symbols count as one idea; "full available margin" is flagged | same | same, and no news restriction |
| concentration | correlated exposure = one idea | same | same |
| payout | 90%, on request after 14 days; best day ≤ 50% of positive days' profit | 80%, refund, no consistency rule | follows the base product |

**Most compatible: 2-Step with the Swing type.**
- Swing is required because a funded Standard account must close before the weekend, which costs trend −0.03 to −0.08 of Sharpe.
- 2-Step has a static 10% drawdown, a 5% daily limit and no best-day rule against trend's positive skew.
- The engine (Phase 9) gives 1-Step slightly higher ECAV at the same edge. Whether Swing is offered on 1-Step was not verified.

## Phase 4 — Swap cost audit and kill threshold

FTMO says its swaps follow interest-rate differentials and dividend adjustments and change regularly. Its swap tables are only visible inside the trading platform, so the markups below are **ASSUMED retail-typical ranges**, annual, over futures-equivalent carry:

| class | markup (low, mode, high) | typical volatility | notional per unit of risk |
|---|---|---|---|
| FX majors / crosses | 0.4%, 1.0%, 2.0% | 7–10% | highest (10–14×) |
| EM FX | 1.0%, 2.0%, 4.0% | 12% | 8× |
| equity indices | 1.5%, 2.5%, 3.5% | 18–20% | 5× |
| metals | 1.0%, 2.5%, 4.0% | 15–25% | 4–7× |
| energies, grains, softs | 0%, 2.0%, 4.0% | 25–50% | 2–4× |
| crypto | 5%, 15%, 30% | 60% | 1.7× |

The identity is: drag = Σ(markup_i / vol_i) / √(N(1+(N−1)ρ)). It does not depend on the volatility target.

| book | notional per unit of volatility (G) | median pre-financing Sharpe | **kill markup for +0.02 R** (median / optimistic world) | kill for > 0 |
|---|---|---|---|---|
| 10 markets | 18.4 | 0.28 | **< 0** / 0.47% | 1.5% |
| 20 markets | 15.5 | 0.33 | **0.07%** / 0.92% | 2.1% |
| 30 markets | 23.1 | 0.33 | **0.06%** / 0.64% | 1.4% |

**Swap kill threshold:** for +0.02 R, the notional-weighted average markup must be **≤ ~0.1% a year** in the median world (≤ ~0.9% in an optimistic one). Retail-typical markups are 1–3%.

Dropping FX does not rescue the book. Indices and commodities carry higher markups, and breadth falls to 12.8 bets, leaving a median net Sharpe of 0.03.

## Phase 5 — Diversification requirements

Bets are FTMO markets chosen most-independent first. Breadth is shown relative to a 30-bet institutional universe.

| markets | effective bets | breadth factor | G | median net Sharpe | P(+0.01 R) | P(+0.02 R) |
|---|---|---|---|---|---|---|
| 5 | 5.0 | 0.68 | 20.2 | −0.05 | 0.005 | 0.000 |
| 10 | 10.0 | 0.83 | 18.4 | −0.02 | 0.026 | 0.000 |
| **20** | **16.6** | 0.92 | 15.5 | **+0.05** | 0.142 | 0.001 |
| 30 | 17.3 | 0.93 | 23.1 | −0.01 | 0.056 | 0.000 |
| 50 | 18.4 | 0.93 | 24.6 | −0.04 | 0.022 | 0.000 |

- **Minimum useful breadth is ~15–20 independent bets.** FTMO offers about **17**, so diversification is just sufficient before costs.
- Adding markets beyond ~20 adds correlated, low-volatility symbols: more notional, more financing, no new bets. Net Sharpe *falls*.

## Phase 6 — Position-sizing feasibility

- **Risk per idea:** FTMO recommends 1–1.5% per trade idea, and correlated symbols count as one idea. A 17-bet trend book at 10–15% annual volatility holds ~0.6–1% open risk per cluster. **This is compliant.**
- **Volatility ceiling from the daily limit:**
  - 1-Step's 3% limit gives ≈ 4σ at **≤ 0.75% daily, ≈ 12% a year**.
  - 2-Step's 5% limit gives **≤ 1.25% daily, ≈ 20% a year**.
- **Volatility ceiling from the max loss:** the SG Trend Index has drawn down 21–23% at fund volatility. To keep a 10% max loss rare, book volatility must sit near **8–12%**.
- **Margin (Swing):** notional ≈ G × volatility = 1.5× equity at 10% vol, 2.3× at 15%. Commodities at 1:1 margin take ~0.3–0.6× equity. That is feasible, but approaches FTMO's "full available margin" warning at 15%.
- **Maximum deployable risk:** **~10–12% annual volatility** (2-Step Swing), below the engine's 22.7% reference. Capital accrues more slowly.

## Phase 7 — Cost survivability

P(net edge ≥ target) after all costs, by financing world:

| world (prior weight) | median net Sharpe | P(+0.01 R) | P(+0.02 R) | P(+0.03 R) | P(+0.05 R) |
|---|---|---|---|---|---|
| retail-typical markups (0.6) | 0.05 | 0.14 | 0.001 | 0.000 | 0 |
| half of retail-typical (0.3) | 0.19 | 0.62 | 0.10 | 0.000 | 0 |
| near-zero, futures-like (0.1) | 0.33 | 0.97 | 0.54 | 0.07 | 0 |
| **weighted** | — | **0.37** | **0.085** | **0.007** | **< 0.001** |
| no Swing (Friday flat), retail-typical | −0.01 | 0.06 | 0 | 0 | 0 |
| plus crypto, retail-typical | 0.03 | 0.11 | 0 | 0 | 0 |

Spread, commission, slippage and rebalancing together cost 0.06–0.25 of Sharpe and do not decide anything. **Swaps decide everything.**

## Phase 8 — Edge degradation model

| stage | median Sharpe | ≈ R per trade |
|---|---|---|
| **institutional trend edge** | 0.56 (0.30–0.85) | — |
| × breadth and missing bonds (×0.81) → **retail gross trend edge** | 0.45 | +0.028 |
| − financing (median 0.28) | 0.17 | +0.011 |
| − execution 0.03, construction 0.05, rebalancing 0.02, data 0.01 → **FTMO trend edge** | **0.05** (p10 −0.08, p90 +0.18) | **+0.003** (−0.005 to +0.011) |

Expected net edge range at FTMO: **−0.005 to +0.011 R (80% interval)**. Even the upper tail misses +0.02 R.

## Phase 9 — Capital acquisition model

P906 engine and Registry v2, unchanged:
- one daily P&L draw per day;
- win rate 0.45, a fat left tail (+0.3 R mean gap on losers);
- per-claim denial 0.02, payout delay 5 days;
- 12 months, $1,000 fee budget; N = 6,000 per cell.

| account, volatility | net edge | P(first payout ≤ 90d) | P(any payout in 12 months) | programme ECAV | P(fee loss) | single-account EV |
|---|---|---|---|---|---|---|
| 2-Step, 10% | 0 | 0.01 | 0.20 | $548 | 0.80 | $565 |
| | +0.01 | 0.01 | 0.23 | $779 | 0.77 | $753 |
| | **+0.02** | 0.01 | **0.26** | **$1,009** | 0.74 | $1,058 |
| | +0.03 | 0.01 | 0.30 | $1,470 | 0.70 | $1,336 |
| | +0.05 | 0.02 | 0.36 | $2,112 | 0.64 | $1,968 |
| 2-Step, 15% | 0 | 0.06 | 0.25 | $1,554 | 0.75 | $1,551 |
| | **+0.02** | 0.07 | 0.28 | **$2,256** | 0.72 | $2,325 |
| | +0.05 | 0.10 | 0.36 | $3,530 | 0.64 | $3,704 |
| 1-Step, 10% | 0 | 0.07 | 0.31 | $1,522 | 0.72 | $1,543 |
| | **+0.02** | 0.09 | 0.36 | **$2,201** | 0.67 | $2,219 |
| | +0.05 | 0.12 | 0.45 | $3,516 | 0.57 | $3,561 |
| 1-Step, 15% | 0 | 0.19 | 0.28 | $2,050 | 0.73 | $2,115 |
| | **+0.02** | 0.21 | 0.32 | **$2,738** | 0.69 | $2,962 |
| | +0.05 | 0.26 | 0.38 | $4,106 | 0.64 | $3,982 |

**Reading the table:**
- **Zero net edge already shows $550–2,050.** That is FTMO's payout option, not trend. The same holds for any compliant stream.
- **Trend buys only the increment:** +$230–400 at +0.01 R, +$460–700 at +0.02 R, +$1,560–2,060 at +0.05 R.
- **First payout within 90 days is rare (1–26%)** at trend volatilities. Fee loss stays at 57–80% at every edge.
- **The engine is optimistic for trend.** It has no autocorrelation and no multi-month flat spells.

## Phase 10 — Attempt to kill trend: top 20 reasons it may fail

| # | reason | evidence | severity | probability |
|---|---|---|---|---|
| 1 | **CFD financing markup × ~15× notional per unit of volatility** | identity in Phase 4; retail markups 1–3% vs a 0.1% kill line | **critical** | 0.60 |
| 2 | **No rates or bonds at FTMO** | instrument list (Propvator, Aug 2026): no bonds; the bond sector carried trend for 40 years | high | 1.00 (certain loss) |
| 3 | **Lost decade recurs** | SG Trend 2009–2018 ≈ +0.4% a year | high | 0.35 |
| 4 | **The edge is statistically weak** | Huang et al. (2020, JFE): little asset-level TSMOM evidence; pooled t-stats fail bootstrap | high | 0.30 |
| 5 | **Returns come from volatility scaling, not momentum** | Kim-Tse-Wald (2016): alpha 1.27% → 0.41% a month without scaling | medium | 0.30 |
| 6 | **Thin breadth** | ~17 effective bets vs ~30 institutional | medium | 1.00 |
| 7 | **Clustered symbols** | 14 indices ≈ 2.6 bets; FX dominated by the USD factor | medium | 1.00 |
| 8 | **10% max loss vs trend drawdowns** | SG Trend max DD 21–23% at fund volatility | high | 0.50 at 15% vol |
| 9 | **1-Step trailing max loss + 3% daily** | Registry v2 | medium | 0.40 |
| 10 | **Best-day rule vs positive skew (1-Step)** | best day ≤ 50% of positive days | medium | 0.50 |
| 11 | **Weekend holding needs Swing; 1:1 commodity margin** | FTMO leverage table | medium | 0.30 |
| 12 | **Correlated positions = one idea** | FTMO forbidden-practices page | medium | 0.40 |
| 13 | **Lumpy payouts** | P(any payout in 12 months) ≤ 0.45 even at +0.05 R | high | 0.90 |
| 14 | **Crowding / post-publication decay** | $300bn+ industry; P907 decay assumptions | medium | 0.40 |
| 15 | **Recent fragility** | trailing 12 months ≈ −18% in May 2025 | medium | 0.30 |
| 16 | **CFD series ≠ futures** | cash index + swap adjustments for dividends | low | 0.50 |
| 17 | **Unvalidatable at +0.02 R** | 62–69 years for 80% power (P907) | high | 1.00 |
| 18 | **Swap rule changes** | FTMO: swaps "subject to regular changes" | medium | 0.50 |
| 19 | **Single-replication dispersion** | SG constituents spread 15% in 2024 at 0.78 correlation | medium | 0.40 |
| 20 | **Zero-edge confound** | the engine pays $550–2,050 at zero net edge; trend adds only +$460–700 at +0.02 R | high | 1.00 |

## Phase 11 — Final verdict

| question | answer |
|---|---|
| 1. Can a retail trader replicate enough trend edge? | **Before costs, mostly.** Retail gross ≈ 0.45 Sharpe, about 81% of institutional |
| 2. Can that edge survive costs? | **Not at retail-typical swap markups** (median net 0.05). Only if FTMO's average markup is ≤ ~0.1% a year (median world) or ≤ ~0.9% (optimistic world) |
| 3. Can it survive FTMO restrictions? | **Yes, with 2-Step Swing at 10–12% volatility.** Conduct, concentration and margin are manageable. The 10% max loss and lumpy payouts slow it but do not kill it |
| 4. Can it reach +0.02 R net? | **Unlikely: P = 0.085** |
| 5. Can it reach +0.05 R net? | **No: P < 0.001** |
| 6. Is trend genuinely the best remaining direction? | **Not on current information.** Its P907 ERV falls from 0.225 to ~0.05 (P(+0.02 R) 0.40 → 0.085). That ties daily index mean reversion (0.058), which holds positions 1–5 nights in indices only and pays far less financing |
| 7. If not, what replaces it? | **No FTMO multi-day family is funded until swaps are measured.** Financing scales with holding time and notional and hits trend hardest. If swaps are retail-typical, daily index mean reversion is the least exposed FTMO family. If the objective admits own capital, the same trend book on **CME micro futures** (no markup, micro Treasury futures for the bond leg) recovers most of the institutional edge, but it is not a prop engine |
| 8. Next single highest-value milestone | **P909 — FTMO Cost Ledger.** Open a free FTMO trial and read, from the MT5 symbol specifications, the long and short swap points, spreads and commissions for the ~25 candidate symbols across 2–3 weeks (including a triple-swap Wednesday). Convert them to annual markup over benchmark rates and rerun `model.py`. Cost $0, about 1 week of work. **Decision rule:** notional-weighted markup ≤ 0.5% a year → fund trend replication (P910); 0.5–1% → fund only daily index mean reversion; > 1% → terminate trend and all multi-week FTMO families |

| | estimate |
|---|---|
| P(trend viable) | **0.37** (≥ +0.01 R) |
| P(+0.02 R net) | **0.085** |
| P(+0.05 R net) | **< 0.001** |
| P(becomes a capital-acquisition engine) | **0.07** |
| expected validation time | ~1 week to the go/no-go (P909); if go, ~4–5 months historical and ~6 months forward |
| expected annual value if successful (+0.02 R) | $1,000–2,700 ECAV per $1,000 of fees (engine, optimistic); **+$460–700 attributable to trend's edge** |

**Recommendation:** suspend trend; do not terminate it. Spend one week measuring FTMO's swaps. That measurement alone moves P(+0.02 R) from 0.085 to either about 0.001 or above 0.10, so its value of information exceeds any other next step.

## Limits

- **Markups.** All the class ranges are assumed: FTMO swap tables could not be read. That is why P909 comes first.
- **Institutional Sharpe.** Its range blends sources with different fee and cost conventions.
- **Breadth model.** Cluster bet counts and ρ = 0.10 between positions are assumptions.
- **Capital model.** It reuses an i.i.d. engine; no trend-shaped stream was simulated, under the no-backtest rule.
- **Sources:**
  - [SG/CFM CTA notes](https://www.cfm.com/is-trend-really-having-a-bad-year/)
  - [Price Action Lab](https://www.priceactionlab.com/Blog/2023/02/trend-ctas-momentum/)
  - [Top Traders Unplugged](https://www.toptradersunplugged.com/trend-following-performance-report-december-2025/)
  - [Huang et al. (2020)](https://ideas.repec.org/a/eee/jfinec/v135y2020i3p774-794.html)
  - [Kim-Tse-Wald via Alpha Architect](https://alphaarchitect.com/2016/12/time-series-momentum-volatility-scaling-and-crisis-alpha/)
  - [FTMO account specifications](https://ftmo.com/en/faq/what-are-the-account-specifications/)
  - [FTMO weekend holding](https://ftmo.com/en/faq/do-i-have-to-close-my-positions-overnight-or-before-the-weekend/)
  - [FTMO trading update, Feb 2026](https://ftmo.com/en/blog/trading-updates/trading-update-2-feb-2026/)
  - [FTMO instrument list (Propvator)](https://propvator.com/blog/ftmo-instruments/)
