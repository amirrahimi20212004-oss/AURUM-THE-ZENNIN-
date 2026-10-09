# P910 Phase 2 — Measurement Methodology

All definitions were fixed in `01-preregistration.md` before any metric
was computed. Scripts: `apps/core/scripts/research/p910/snapshot.py`
(fetch and hash) and `costs.py` (ledger).

## What was and was not accessed

| source | accessed? | what it gives | grade |
|---|---|---|---|
| `https://ftmo.com/wp-json/ftmo/symbols` | **yes**, 2026-10-09T01:37:02Z, sha256 `ab29745e…11f6b`, 232,494 bytes | per symbol: contract size, digits, profit currency, Standard and Swing leverage, commission (field and USD round turn), **swap long and short**, swap type | PRIMARY (the firm's own data feed for its symbols page) |
| Yahoo Finance chart API, 1y daily, 25 tickers | **yes**, 2026-10-09 (hashes in `raw/manifest.json`) | reference closes, highs and lows for notional, volatility and ATR20 | AGGREGATOR. **Not FTMO quotes** |
| FTMO free trial (MT5, cTrader or web terminal) | **no** | bid and ask, spreads, fills, slippage, the swap actually charged, the triple-swap day, rejections | — |

**Blocker for the free trial.** It needs a personal FTMO sign-up (name,
email and terms acceptance) and an interactive trading-terminal session.
- This cloud container has neither a GUI terminal nor the user's
  identity.
- Opening an account in the user's name is an outward-facing act I did
  not take.
- Every per-trade observation field in the ledger is therefore
  `UNOBSERVED`. None is estimated, interpolated or borrowed from another
  firm.

## Ledger layout (`02-instrument-cost-ledger.csv`)

There is one row per instrument (25), with `record_type =
published_spec`. The columns fall into four groups.

1. **Provenance:**
   - record id;
   - spec source URL and fetch time;
   - reference source, ticker and date (epoch seconds UTC).
2. **Category A, published:**
   - contract size, digits and profit currency;
   - leverage;
   - commission field and type;
   - `commission_rt_usd_per_lot`;
   - swap type, `swap_long_raw` and `swap_short_raw`.
3. **Derived** (published value combined with the reference price):
   - notional per lot;
   - swap in USD per lot per night;
   - annual swap long and short;
   - **symmetric markup**;
   - commission as a share of notional;
   - volatility and ATR20.
4. **Category B at a reference stop of 1 × ATR20:**
   - initial risk per lot in USD;
   - commission in R;
   - one night's swap in R, long and short;
   - **break-even spread** at 0.03 R and 0.06 R.

**Per-trade observation fields.** `obs_timestamp_utc`, `obs_platform`,
`obs_account_type`, `obs_side`, `obs_volume_lots`, `obs_bid`, `obs_ask`,
`obs_spread`, `obs_intended_price`, `obs_fill_price`, `obs_slippage`,
`obs_commission_charged`, `obs_swap_charged`, `obs_stop_distance`,
`obs_initial_risk_ccy`, `obs_total_cost_ccy` and `obs_total_cost_R` are
all `UNOBSERVED`. A test (`test_ledger_never_invents_observations`) fails
if any of them is filled without a real observation.

## Conventions

**Currency.**
- Account currency is USD.
- The profit currency converts to USD at the Yahoo reference close:
  EUR via EUR/USD, GBP via GBP/USD, AUD via AUD/USD, JPY via 1/USD-JPY.

**Commission.**
- `usdCommission` is the **round-turn** USD cost per lot.
- Evidence for this reading:
  - FX shows 5, which equals FTMO's announced "$2.50 per lot per side"
    (trading update, 25 Sep 2025).
  - For BTCUSD, 106.35 / 81,800 = 0.130% = 2 × the 0.065% field. This
    is checked by a test.
- Index CFDs carry 0. Metals carry 0.0014% (the field), which is 0.0028%
  round turn.

**Swap.**
- `points`: USD per lot per night = swap × 10^(−digits) × contract size ×
  FX. This is the MT5 "swap in points" convention, **ASSUMED**.
- `percentage` (crypto): an annual percentage of notional.
- Annual rate = USD per night × 365 / notional.
- **These are published rates. Whether FTMO charges exactly these
  amounts is UNOBSERVED.**

**Checking the points convention.**
- Under the usual swap model, (L − S)/2 is the rate differential. The
  FX rows give:
  - EUR vs USD −1.44% a year;
  - USD vs JPY +2.31%;
  - USD vs CHF +3.42%;
  - GBP vs USD −0.30%.
- These signs and magnitudes are plausible for 2026 policy-rate gaps. A
  wrong unit (×10 or ÷10) would give implausible values (±14% or
  ±0.14%).
- The convention is therefore supported for FX.
- For indices the implied "differential" does not follow a simple model,
  because FTMO's index swaps are not symmetric.
- For oil, (L − S)/2 = +55% to +59% a year. This reflects futures roll or
  a different unit convention, so the **oil rows are LOW CONFIDENCE**
  (section "Robustness" in 04).

**Symmetric markup.**
- m = −(L + S)/2.
- If L = d − m and S = −d − m for any differential d, then m comes out
  exactly, whatever the benchmark (tested over a grid of d).
- Where FTMO's markup is asymmetric, m is the average of the two sides.

**Weighting.**
- The primary figure uses P908's equal-risk weighting:
  Σ(m_i/vol_i) / Σ(1/vol_i).
- It covers the 23 non-crypto instruments.
- vol_i = sd(daily log returns) × √252 (√365 for crypto, which trades
  daily).

## Spread side and double counting

**Long trades** enter at the ask and exit at the bid. **Short trades**
enter at the bid and exit at the ask.
- Against mid, each fill pays half the spread.
- A round trip therefore costs **one** full spread, never two.

**Stops.**
- On MT5 a long's stop triggers on the bid and fills at or below it.
- The half-spread is already in the exit price, so adding a separate
  "stop spread" would double count it.
- Slippage is the fill minus the trigger price on the executable side,
  recorded separately from spread.

**Swap** is charged on positions open at the rollover. It is recorded
once per night held, never folded into the spread.

**Commission** is recorded once per round trip from the published
figure. On an observation row it would be read from the account
statement instead.

## Costs in R

R is the initial monetary risk of that trade: stop distance × contract
size × lots × FX.
- A cost in R is the cost in USD divided by that amount. It does not
  depend on lot size.
- With no strategy there is no stop distribution, so a reference stop of
  1 × ATR20 (daily) is used to compare instruments.
- A strategy with a stop of k × ATR divides every R figure by k.

## Reproduction

```
python3 apps/core/scripts/research/p910/snapshot.py   # re-fetches Yahoo only: a NEW observation
python3 apps/core/scripts/research/p910/costs.py      # deterministic from raw/
```

Running `costs.py` twice gave byte-identical ledger and JSON outputs
(hashes in 08).
