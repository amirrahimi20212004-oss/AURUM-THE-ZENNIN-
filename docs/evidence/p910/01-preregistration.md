# P910 — Preregistration

**Frozen:** 2026-10-09, before any cost metric in this file was computed.
It is committed on its own, before the analysis scripts, so git history
shows the order.

## Disclosure: what had been seen before freezing

Honesty about order matters more than looking clean, so this is stated
first.

1. **P909 reproduction (Phase 0) was already run.** `p909/study.py` and
   `p909/derive.py` were re-executed and both JSON outputs matched the
   committed files byte for byte (details in `00-p909-audit.md`). This
   checks old numbers. It is not a new observation.
2. **FTMO's official symbol table was already fetched.** The source is
   `https://ftmo.com/wp-json/ftmo/symbols`, the JSON behind
   `ftmo.com/en/symbols/`, fetched at 2026-10-09T01:37:02Z and stored as
   `raw/ftmo_symbols_20261009T013702Z.json` (sha256 `ab29745e…11f6b`).
   - While I was checking that the file was parseable and finding field
     names, **the raw `swapLong`, `swapShort` and `commission` values for
     about 20 of the instruments below were printed to the terminal.**
   - No annualised rate, markup, average or R-cost was computed from them.
   - Every decision threshold below is either inherited verbatim from a
     document committed before the fetch (P908, commit b54c883; P909,
     commit 58c51c3) or is a structural rule that holds for any value of
     the data.
   - No threshold was chosen, moved or tuned after seeing those values.
3. **One third-party price was seen:** Coinbase BTC-USD spot 81,678.435.
   I used it only to work out whether FTMO's crypto `commission` field
   is per side or round turn.

## The three categories (never combined into one number)

| cat. | meaning | what P910 can obtain from this environment |
|---|---|---|
| **A: directly measurable** | costs that exist independently of any strategy: commission per lot, published swap rates, spread, slippage, rejected or requoted orders | **Published:** commission and swap rates from FTMO's own symbol table. **Unobserved:** spread, slippage, the swap actually charged, fills. These need the FTMO free trial, which needs a personal sign-up and a desktop or web trading terminal. Neither can be done from this cloud container, and opening an account in the user's name is not something to do without them. |
| **B: strategy-dependent** | the costs in A divided by a trade's initial risk (R), plus financing multiplied by holding time | Computed only as **formulas plus a stated reference stop**. With no strategy there is no actual stop distribution. |
| **C: account mechanics** | the product's rules (limits, payouts, fees) and how the simulator encodes them | Official FTMO pages, quoted and dated, then compared field by field with `p906/registry.py` and `p906/engine.py`. |

## Phase 2: instrument list (25, fixed)

- **FX (10):** EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CAD, USD/CHF,
  NZD/USD, EUR/JPY, EUR/GBP, GBP/JPY
- **Metals (2):** XAU/USD, XAG/USD
- **Indices (9):** US500.cash, US100.cash, US30.cash, US2000.cash,
  GER40.cash, EU50.cash, UK100.cash, JP225.cash, AUS200.cash
- **Energy (2):** USOIL.cash, UKOIL.cash
- **Crypto (2):** BTCUSD, ETHUSD

Copper (XCU/USD) and natural gas (NATGAS.cash) are excluded **before
measurement**. The table does not give their quote units, and I could
not tie them to an unambiguous reference price. Rate and bond CFDs do not
exist at FTMO, as P908 already noted.

## Phase 2: measurement definitions (fixed)

**Reference prices.** Third-party daily closes from the Yahoo Finance
chart API, graded AGGREGATOR. They are used only to turn FTMO's point
units into a share of notional and to compute volatility and ATR. They
are never treated as FTMO's own quotes. Tickers:

| FTMO symbol | Yahoo ticker | FTMO symbol | Yahoo ticker |
|---|---|---|---|
| EUR/USD | EURUSD=X | GBP/USD | GBPUSD=X |
| USD/JPY | JPY=X | AUD/USD | AUDUSD=X |
| USD/CAD | CAD=X | USD/CHF | CHF=X |
| NZD/USD | NZDUSD=X | EUR/JPY | EURJPY=X |
| EUR/GBP | EURGBP=X | GBP/JPY | GBPJPY=X |
| XAU/USD | GC=F | XAG/USD | SI=F |
| US500 | ^GSPC | US100 | ^NDX |
| US30 | ^DJI | US2000 | ^RUT |
| GER40 | ^GDAXI | EU50 | ^STOXX50E |
| UK100 | ^FTSE | JP225 | ^N225 |
| AUS200 | ^AXJO | USOIL | CL=F |
| UKOIL | BZ=F | BTCUSD | BTC-USD |
| ETHUSD | ETH-USD | | |

**Swap.**
- `swapType = points`: USD per lot per night = swap × 10^(−digits) ×
  contractSize × (profit-currency → USD). This is the MT5 "swap in
  points" convention, and that convention is **ASSUMED**.
- `swapType = percentage`: an annual percentage of notional.
- Annualised rate = USD per night × 365 / notional, where 365 nights
  covers the triple-swap day.
- These are **published rates, not charged swaps**. The charged amounts
  stay UNOBSERVED.

**Symmetric financing markup.**
- m = −(L + S) / 2, where L and S are the long and short annual rates
  (positive means a credit).
- Under any swap model of the form "rate differential ± markup", L + S =
  −2m whatever the benchmark rate is. So this measures markup **without
  needing a benchmark-rate assumption**.
- If the markup is asymmetric between long and short, m is its average.

**Commission.** `usdCommission` is read as the USD round-turn cost per
lot. Two checks support this reading:
- For FX it equals FTMO's announced $2.50 per lot per side (trading
  update of 25 Sep 2025).
- For BTCUSD, 106.35 / 81,678 = 0.130% = 2 × the 0.065% `commission`
  field.

**Volatility and ATR.** From the last 252 (or fewer, stated) daily closes
and highs and lows:
- vol = sd(log returns) × √252.
- ATR20 = mean of the last 20 true ranges.

**Category B reference conversion.**
- Commission in R = USD round turn per lot / (ATR20 × contractSize ×
  FX).
- One night's financing in R uses the same denominator, so a 1-ATR stop
  is the reference R. The reference stop is a convention for comparing
  instruments. It is not a strategy.
- I also report the **break-even spread**: the round-trip spread, in
  price units and as a share of ATR20, at which commission plus spread
  reaches 0.03 R and 0.06 R. This is computed from the unobserved
  quantity; it does not assume a value for it.

## Phase 2 decision rule (inherited from P908, committed before any data)

> "Decision rule: notional-weighted markup ≤ 0.5% a year → fund trend
> replication; 0.5–1% → fund only daily index mean reversion; > 1% →
> terminate trend and all multi-week FTMO families"
>
> (`docs/evidence/p908/00-retail-trend-feasibility.md`, Phase 11)

**"Notional-weighted" uses P908's own weighting.** Equal-risk positions
carry notional in proportion to 1/vol, so the average is
Σ (m_i / vol_i) / Σ (1 / vol_i). The universe is the 23 non-crypto
instruments, matching P908's base case, which excluded crypto. The
equal-weight average and the with-crypto average are reported as
secondary figures and **do not drive the decision**.

**P908's own swap-kill figures are recorded here for comparison, before
any measurement** (`p908/model.json`, 20 markets, median world):
- 0.067% a year takes net trend to +0.02 R.
- 2.1% a year takes it to zero.

The 0.5% threshold in the decision rule is looser than P908's own
+0.02 R kill level. This inconsistency is inherited. It is flagged, not
repaired after the fact.

## Phase 3: replay rule (fixed)

- The strategy to replay is the one P909 named: "the admissible FTMO
  1-Step policy (1.4% per trade, one trade a day, wide stops)".
- **If that specification has no entry, exit and instrument rules, the
  replay is BLOCKED.** No strategy may be invented or substituted to
  unblock it.
- In that case, Phase 3 reports the blocker and evaluates the policy
  only as what it is: a sizing rule applied to a hypothetical return
  stream.

## Phase 4: risk audit (fixed)

**Product and engine.**
- FTMO 1-Step 100K, simulated on the P906 engine with the official rules
  re-verified in Phase 0.
- Risk per trade 0.25%, 0.50% and 1.00% of initial balance. 1.40% is run
  only if Phase 0 finds no rule that forbids it.
- The same risk applies to the evaluation and funded stages. P909's
  mixed 1.43% / 1.0% is also run as a reproduction row.

**Edge.** The net-edge scenarios are −0.10, −0.06, −0.03, 0.00 and
+0.02 R per trade.
- None of them is a measured edge. They are conditional scenarios.
- **Correlated rebuys:** a mixture row draws one net edge per path from
  {−0.10, −0.06, −0.03, 0, +0.02} with weights {0.2, 0.3, 0.3, 0.15,
  0.05}. That edge is shared by every ticket in the path, so a rebuy
  repeats the same unknown edge and is not an independent draw.
- The weights are a stated illustration of "no validated edge, unknown
  friction". They are not an estimate and do not enter the gate.

**Budget and rebuys.** $1,000.
- At $579 per ticket that buys one ticket. A second purchase is allowed
  only from paid-out rewards (`reinvest=True`), as a sensitivity.
- Fees are counted on every attempt.

**Simulation settings.** N = 5,000 paths per cell, seed 910, H = 252
days, 5-day payout delay. Review denial uses P906's conduct table and is
labelled JUDGEMENT.

**Outputs per cell:**
- P(breach before pass)
- P(pass)
- P(first payout within 12 months)
- P(≥ 3 payouts)
- E[net $] after fees and rebuys, with its standard error
- P(net loss)

## Phase 5: decision rules (fixed)

**The 0.03 R and 0.06 R friction thresholds.**
- If Phase 0 finds no derivation for them, they are retired as decision
  thresholds.
- **Replacement, derived from structure rather than data:** friction is
  never gated on its own. The only admissible test is on the **net**
  edge of a specified strategy: the lower 95% bound of (gross R −
  measured friction R) on held-out data must be > 0, and the point
  estimate must be ≥ +0.02 R (P907's minimum useful target, committed
  before P910).
- Without a validated gross edge this test cannot be passed, whatever
  the friction is.

**Purchase gate: all seven must hold, otherwise "NO PURCHASE /
INSUFFICIENT EVIDENCE":**
1. The rules are verified and the simulator is reproduced.
2. Costs are measured, with category A observed rather than published or
   assumed.
3. A positive net expectancy is validated independently on chronological
   holdout data.
4. The drawdown distribution of that strategy is compatible with the
   3% daily and 10% maximum loss limits.
5. EV is positive under conservative assumptions, including failed
   attempts.
6. Affordability: the fee is payable from existing money without
   assuming future profits.
7. No prohibited conduct is involved.

**Final decision labels:**
- **NO PURCHASE** when any gate condition fails.
- Within that, **CONTINUE MEASURING** when the main missing input is
  category A observation.
- **RESEARCH EDGE** when the main missing input is a validated edge.
- If both are missing, the one with the higher value of information is
  named as the next action, with its reasoning.
