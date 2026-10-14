# 05 · Zero-alpha contract economics (E1, E2, E6, E12, E14)

**Question.** Can a prop-firm contract pay a participant who has **no directional edge**? Here "pay" means positive expected realised cash: payouts received minus all fees.

**Short answer.**
- **Yes, on paper, for FTMO's static and reward-reset geometries, but only if execution costs stay below about 0.04–0.07 R per trade and payouts are honoured.**
- **No, for every priced US futures product.** That holds even at zero cost for most of them.
- In every case the outcome is **heavily right-skewed**. For most sizes the *median* participant loses the whole fee or budget.

**Sources:**
- Generated tables: `results/tables/zero_alpha.md` (E1/E2 and Lucid break-even), `static_vs_trailing.md` (E6), `costs.md` (E12), `min_edge.md` (E14).
- Raw output: `results/e01_e02_zero_alpha.json` and the matching JSON files.

**Setup:**
- 10,000 paths per cell; seed 20261014.
- Horizon: 252 trading days ≈ 365 calendar days.
- Standard risk: 8 consecutive losses exhaust the first stage's max-loss allowance (FTMO 1.25% of size).
- Payout policy: request the maximum at the earliest eligible date.

## 1. Trade models (zero alpha)

| Model | Per-trade net R | Meaning |
|---|---|---|
| **Z0** | 0 | Fair coin, ±1R. Zero alpha, zero cost. Mathematical reference only. |
| **Z0c** | −0.025 | Zero gross alpha **minus the measured S1 MNQ cost** (wide 78-pt stop). |
| **Z0t** | −0.061 | Zero gross alpha minus the P906 tight-stop cost (12-pt MES stop). |
| **T3 / G** | −0.025 | Heavy tails (Student-t, 3 df) / volatility clustering, same mean as Z0c. |

**FTMO's real CFD round-trip cost in R is UNMEASURED.** Z0c and Z0t bracket it; they do not measure it (§5).

## 2. How many products pay a zero-alpha trader? (E1/E2)

Counts are products whose mean net cash is positive beyond 2 Monte Carlo standard errors, out of 66 rows (51 priced plus the Lucid zero-fee rows).

| Trade model | E1: one purchase | E2: £1,000 budget, re-buy on failure |
|---|---|---|
| Z0 (no cost) | 19 | 16 |
| **Z0c (0.025 R)** | **16** | **10** |
| Z0t (0.061 R) | 5 | 2 |

- **Every survivor under Z0c with re-buying is FTMO:**
  - 1-Step 10K, 20K, 35K, 70K and 140K;
  - 2-Step 70K and 140K (35K is positive but within 2 s.e.);
  - Instant 4K, 8K and 20K.
- **The only non-FTMO single-purchase survivor is FN-DIRECT-50K** (+$78 ± 10). It turns negative once re-buying is allowed (−$69 ± 14). Its material evaluation rules are N/A for a direct product, but its reset price is UNKNOWN.
- **Under Z0t only two survive with re-buying:** FTMO 1-Step 140K and 70K (+£276 ± 43 and +£209 ± 28).

### Representative rows (E2, Z0c, £1,000 budget)

| Product | Fee | E[net] | Median | p10 | P(net > 0) | P(first payout) | Median days to 1st payout | P(budget exhausted) |
|---|---|---|---|---|---|---|---|---|
| FTMO 1-Step 70K | £421 | **£1,538 ± 45** | −£843 | −£843 | 32.9% | 35.4% | 83 | 64.3% |
| FTMO 1-Step 10K | £67 | £249 ± 7 | **+£14** | −£400 | 50.7% | 59.9% | 121 | **0.0%** |
| FTMO 2-Step 70K | £456 | £437 ± 31 | −£912 | −£912 | 23.7% | 27.3% | 123 | 59.1% |
| FTMO Instant 20K | £633 | £538 ± 18 | −£523 | −£633 | 36.0% | 57.6% | **18** | 60.6% |
| FTMO Instant 4K | £143 | £63 ± 5 | +£49 | −£513 | 52.9% | 99.4% | 35 | 0.4% |
| TFY Lightning 100K | $660 | −$41 ± 18 (E1) | −$660 | −$660 | 18.2% | 18.2% | 69 | — |

FTMO GBP fees are converted from EUR list prices at 0.8446 (labelled ASSUMED; `03_…`).

## 3. Why FTMO pays and the futures firms do not

**The option view (`04` §4c).** Under zero alpha, a funded account with a **static** floor, or one that **resets after each reward**, is a martingale that is withdrawn until breach. Expected gross extraction tends to the drawdown allowance D times the split:

> E[net] ≈ P(funded) · split · D · ρ(H) − E[fees]

Applied to the FTMO 1-Step 70K:
- **D = £7,000 and split = 90%.**
- **P(pass per attempt)** under Z0c is 30.7%. (The gross fair-coin figure is 39.7%; the static-barrier ideal would be 50%.)
- **Upper bound:** about 0.307 × 0.9 × 7,000 ≈ £1,930 per attempt.
- **Simulated:** £861 per single attempt (E1), net of the £421 fee. So ρ(H) is about 0.6 within 252 days after costs.

**Futures products fail on several counts:**
1. **Trailing floors (EOD or intraday) that lock only at start + $100.** Run-ups before the lock move the floor up and destroy most of the option (E6, below).
2. **Payout buffers, minimum-profit cycles and caps.** Withdrawals are slow and capped, so ρ(H) collapses.
3. **Small allowances relative to the fee.** Examples: $2,000–$2,500 on 50K plans against $150–$300 fees.
4. **Monthly billing and activation fees on some plans.** TradeDay rows pay 1.5–3× the list fee on average.
5. **Whole-contract MNQ sizing.** Some small accounts cannot even size a wide-stop trade (`06_…`).

### E6: the same stylised 50K account, varying only the drawdown type (Z0c, £1,000 budget)

| Drawdown type | 0.5% risk | 1.0% risk |
|---|---|---|
| Static | +$131 ± 11 | **+$2,098 ± 30** |
| EOD trailing, lock at start + 100 | −$144 ± 10 | +$239 ± 18 |
| EOD trailing, no lock | −$173 ± 10 | +$87 ± 17 |
| Intraday trailing, lock + 100 | −$186 ± 10 | +$2 ± 17 |
| Intraday trailing, no lock | −$226 ± 10 | −$201 ± 15 |

**The drawdown geometry alone moves EV by about $2,300.** That is the single largest lever in the study.

## 4. Lucid: break-even fee only (price UNKNOWN)

Every Lucid price is UNKNOWN: the site returned HTTP 403 to automated access. The engine therefore reports the **expected cash received per purchase at zero fee**, which is the highest price at which a zero-alpha trader breaks even.

| Lucid product | Break-even fee, Z0 | **Z0c** | Z0t | P(first payout), Z0c |
|---|---|---|---|---|
| LucidPro 25K / 50K | $79 / $130 | **$36 / $59** | $11 / $18 | 3.8% / 3.9% |
| LucidFlex 25K / 50K | $97 / $139 | **$56 / $83** | $23 / $34 | 7.2% / 9.8% |
| LucidDaily 25K / 50K | $81 / $143 | **$35 / $61** | $11 / $17 | 3.6% / 3.7% |
| LucidDirect 25K / 50K | $306 / $661 | **$208 / $426** | $108 / $220 | 18.6% / 18.8% |

- **How to use this table:** if Lucid's checkout price for a product exceeds the Z0c column, that product is negative-EV for a trader without an edge.
- **Futures evaluation fees in this market** are $100–$300 for 25–50K plans. So LucidPro, Flex and Daily are very likely negative.
- **LucidDirect is the only Lucid product that could plausibly clear.** That is not confirmed until its price is verified.

## 5. Costs decide everything (E12) and the minimum edge (E14)

### E12: E[net] by per-trade cost (Z0 gross, £1,000 budget)

| Product | 0.00 R | 0.01 R | **0.025 R** | 0.04 R | 0.061 R | 0.10 R | **Break-even cost** |
|---|---|---|---|---|---|---|---|
| FTMO 1-Step 140K | £4,057 | £2,807 | £1,866 | £1,146 | £276 | −£397 | **0.077 R** |
| FTMO 1-Step 70K | £3,203 | £2,266 | £1,538 | £929 | £209 | −£398 | **0.074 R** |
| FTMO 1-Step 35K | £1,714 | £1,164 | £742 | £369 | −£86 | −£488 | 0.057 R |
| FTMO 1-Step 20K | £1,000 | £644 | £372 | £124 | −£188 | −£513 | 0.048 R |
| FTMO 1-Step 10K | £566 | £384 | £249 | £122 | −£44 | −£241 | 0.055 R |
| FTMO 2-Step 140K | £2,364 | £1,384 | £700 | £212 | −£282 | −£704 | 0.049 R |
| FTMO 2-Step 70K | £1,655 | £926 | £437 | £58 | −£332 | −£715 | 0.043 R |
| FTMO Instant 20K | £1,031 | £815 | £538 | £239 | −£64 | −£378 | 0.057 R |

**E14 (bisection on net expectancy per trade):**
- **Zero gross alpha is enough at 0.025 R cost for 11 FTMO products.** That is all of 1-Step; 2-Step 35K, 70K and 140K; and Instant 4K, 8K and 20K.
- **FTMO 2-Step 10K needs +0.000 R gross** (exactly at the boundary), and 2-Step 20K needs +0.011 R.
- **Every futures product needs real gross alpha.** The least demanding:
  - FN-DIRECT-50K: +0.006 R;
  - Tradeify Lightning 100K/150K: +0.014 / +0.016 R;
  - most evaluation plans: +0.05 to +0.20 R gross.
- **FN-FLEX-50K hit the bisection ceiling (+0.30 R).** Its $187.50 standard risk cannot fund one MNQ contract at the benchmark $200 stop, so its "edge needed" is a sizing incompatibility, not a market fact.

**Win rate needed at 1:1 payoff (gross, after 0.025 R cost):** 47.6% (FTMO 1-Step 140K) to 50.0% (FTMO 2-Step 10K). Futures need 51.3%–58%. Win rate and payoff ratio alone do not describe a strategy (`06`/`07`). These are given only as an intuition aid.

## 6. What this does *not* establish

1. **A positive zero-alpha EV is not a trading strategy.** It is the value of a free option written by the firm, and it is realised only if the firm honours payouts.
   - At **25% payout denial**, FTMO 1-Step 70K falls from £1,538 to £394. With a 21-day delay as well, it falls to £223 (E13; `14_…`).
2. **FTMO's actual US100 CFD costs, in R, at the stops traded, are not measured.**
   - If they are about 0.06 R, only 1-Step 70K and 140K survive.
   - The decision therefore hinges on a **free measurement** (`18_…`).
3. **Conduct.** Firms judge behaviour, not models. A fixed 1–1.5% risk on one intraday position is inside FTMO's published guidance. Any pattern that looks like "gambling", "all-in" or hedging across accounts is grounds for denial. That is modelled only as a denial probability.
4. **The median outcome is a loss for every account of 20K and above.** Positive EV here is a portfolio property. A single operator with a single budget experiences the median far more often than the mean.
