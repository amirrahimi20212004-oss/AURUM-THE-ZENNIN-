# Prop-Firm Lifecycle Results (Model A)

## 1. Rule verification status: BLOCKED

Current official rules could not be verified. Firm help-centre hosts (e.g., `help.topstep.com`, `intercom.help`) are
outside this environment's network allowlist, and web-search snippets came from third-party blogs that contradict each
other (for example 50% vs 55% consistency, and intraday vs end-of-day trailing). Under the brief's rules, no named firm
is evaluated and **no account is recommended**. The analysis below uses **generic rule templates** whose structure
matches common futures evaluations; they are not any firm's verified rules.

Fees are not assumed. The output is the **expected cash paid to the trader per evaluation attempt**, which equals the
break-even total fee per attempt (evaluation + resets + activation). A product is EV-positive only if its real total
fee per attempt is below that number.

## 2. Templates and model

| Template | Account | Target | Max loss | Trailing | Daily loss limit | Consistency | Funded payouts |
|---|---|---|---|---|---|---|---|
| T1 | $50K | $3,000 | $2,000 | end-of-day high-water, locks at start balance | none | best day ≤50% of profit | every 5 winning days (≥$150): 50% of profit above start, cap $5,000, 90% split |
| T2 | $50K | $3,000 | $2,000 | closed-trade high-water (intraday proxy) | none | none | as T1 |
| T3 | $50K | $3,000 | $2,000 | end-of-day | $1,000 | 50% | as T1 |

Evaluation horizon: 60 trading days (~3 monthly fees). Funded horizon: 250 trading days; termination on a max-loss
breach. Trade P&L comes from Model A's actual DEV+VAL trades under MNQ costs, resampled in 5-session blocks (sessions
without a trade count as flat). 3,000 lifecycles per cell. Sizing policies: 4 / 6 / 10 MNQ (risk $200 / $300 / $500
per 25-pt stop = 10% / 15% / 25% of the max loss). Baseline: random entries at A1's trade frequency (zero edge).

## 3. Results

| Strategy | Sizing | Rulebook template | P(pass) | P(≥1 payout) | E[cash to trader] per attempt (= break-even total fee) | 5–95% | median eval days |
|---|---|---|---|---|---|---|---|
| A1 | MNQx4 | T1 50K EOD-trailing, 50% consistency | 0.000 | 0.000 | $0 | $0–$0 | 60 |
| A1 | MNQx4 | T2 50K closed-trade trailing, no consistency | 0.000 | 0.000 | $0 | $0–$0 | 60 |
| A1 | MNQx4 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.000 | 0.000 | $0 | $0–$0 | 60 |
| A1 | MNQx6 | T1 50K EOD-trailing, 50% consistency | 0.013 | 0.007 | $4 | $0–$0 | 60 |
| A1 | MNQx6 | T2 50K closed-trade trailing, no consistency | 0.012 | 0.007 | $4 | $0–$0 | 60 |
| A1 | MNQx6 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.013 | 0.007 | $4 | $0–$0 | 60 |
| A1 | MNQx10 | T1 50K EOD-trailing, 50% consistency | 0.093 | 0.039 | $45 | $0–$0 | 35 |
| A1 | MNQx10 | T2 50K closed-trade trailing, no consistency | 0.095 | 0.039 | $44 | $0–$0 | 35 |
| A1 | MNQx10 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.093 | 0.039 | $45 | $0–$0 | 35 |
| A3 | MNQx4 | T1 50K EOD-trailing, 50% consistency | 0.003 | 0.002 | $2 | $0–$0 | 60 |
| A3 | MNQx4 | T2 50K closed-trade trailing, no consistency | 0.003 | 0.002 | $2 | $0–$0 | 60 |
| A3 | MNQx4 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.003 | 0.002 | $2 | $0–$0 | 60 |
| A3 | MNQx6 | T1 50K EOD-trailing, 50% consistency | 0.026 | 0.017 | $18 | $0–$0 | 60 |
| A3 | MNQx6 | T2 50K closed-trade trailing, no consistency | 0.026 | 0.017 | $18 | $0–$0 | 60 |
| A3 | MNQx6 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.026 | 0.017 | $18 | $0–$0 | 60 |
| A3 | MNQx10 | T1 50K EOD-trailing, 50% consistency | 0.155 | 0.067 | $92 | $0–$354 | 31 |
| A3 | MNQx10 | T2 50K closed-trade trailing, no consistency | 0.156 | 0.067 | $92 | $0–$360 | 31 |
| A3 | MNQx10 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.155 | 0.067 | $92 | $0–$354 | 31 |
| A4 | MNQx4 | T1 50K EOD-trailing, 50% consistency | 0.043 | 0.028 | $20 | $0–$0 | 53 |
| A4 | MNQx4 | T2 50K closed-trade trailing, no consistency | 0.044 | 0.027 | $20 | $0–$0 | 51 |
| A4 | MNQx4 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.043 | 0.028 | $20 | $0–$0 | 53 |
| A4 | MNQx6 | T1 50K EOD-trailing, 50% consistency | 0.133 | 0.077 | $69 | $0–$343 | 27 |
| A4 | MNQx6 | T2 50K closed-trade trailing, no consistency | 0.130 | 0.076 | $68 | $0–$342 | 26 |
| A4 | MNQx6 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.133 | 0.077 | $69 | $0–$343 | 27 |
| A4 | MNQx10 | T1 50K EOD-trailing, 50% consistency | 0.201 | 0.083 | $113 | $0–$701 | 12 |
| A4 | MNQx10 | T2 50K closed-trade trailing, no consistency | 0.206 | 0.082 | $111 | $0–$698 | 11 |
| A4 | MNQx10 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.201 | 0.083 | $113 | $0–$701 | 12 |
| RANDOM-ENTRY(A1 frequency) | MNQx4 | T1 50K EOD-trailing, 50% consistency | 0.005 | 0.005 | $6 | $0–$0 | 60 |
| RANDOM-ENTRY(A1 frequency) | MNQx4 | T2 50K closed-trade trailing, no consistency | 0.005 | 0.005 | $6 | $0–$0 | 60 |
| RANDOM-ENTRY(A1 frequency) | MNQx4 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.005 | 0.005 | $6 | $0–$0 | 60 |
| RANDOM-ENTRY(A1 frequency) | MNQx6 | T1 50K EOD-trailing, 50% consistency | 0.050 | 0.033 | $46 | $0–$0 | 60 |
| RANDOM-ENTRY(A1 frequency) | MNQx6 | T2 50K closed-trade trailing, no consistency | 0.050 | 0.032 | $47 | $0–$0 | 60 |
| RANDOM-ENTRY(A1 frequency) | MNQx6 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.050 | 0.033 | $46 | $0–$0 | 60 |
| RANDOM-ENTRY(A1 frequency) | MNQx10 | T1 50K EOD-trailing, 50% consistency | 0.200 | 0.098 | $197 | $0–$1,296 | 38 |
| RANDOM-ENTRY(A1 frequency) | MNQx10 | T2 50K closed-trade trailing, no consistency | 0.207 | 0.102 | $205 | $0–$1,322 | 37 |
| RANDOM-ENTRY(A1 frequency) | MNQx10 | T3 50K EOD-trailing, $1,000 daily loss limit | 0.200 | 0.098 | $197 | $0–$1,296 | 38 |

## 4. Interpretation

* Every Model A cell has a lower expected cash per attempt than the **zero-edge random-entry baseline** at the same
  size (e.g., at 10 MNQ under T1: A1 ≈ $45 vs random ≈ $197). The strategy subtracts value relative to coin-flip entries.
* Any non-zero pass rate comes from the payoff convexity of the evaluation (capped loss = fee, uncapped funded
  upside), not from an edge. That convexity is available to any random strategy, and is priced in by the firm's fees.
* A1 trades about once every three sessions, so most 60-day evaluations time out (median 60 days). Larger size passes
  faster but fails more often.
* The daily loss limit (T3) never binds at these sizes (≤2 trades × ≤$500 per day), so T3 equals T1.
* **Decision:** no account, sizing policy or attempt budget is recommended. With fees in the usual tens-to-hundreds of
  dollars per attempt, every configuration here is expected to lose money once real, verified fees are applied. That
  last step must be checked against real fees before it is treated as final.

## 5. Not modelled

Intraday unrealised drawdown (T2 uses closed trades only, which makes it lenient), news-time trading restrictions,
scaling plans, payout minimum balances, inactivity rules and firm-specific termination clauses. All require the
verified rulebooks.
