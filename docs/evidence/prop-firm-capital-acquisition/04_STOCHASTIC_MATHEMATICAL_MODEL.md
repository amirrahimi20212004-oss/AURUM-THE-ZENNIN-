# 04 · Stochastic mathematical model

**Implementation:**
- `pcae/engine.py`: vectorised over Monte Carlo paths and parallel account slots;
- `pcae/models.py`: typed configuration;
- `tests/test_pcae_engine.py`: 28 tests.

## 1. State space

For each account slot, the states and their transitions:

| State | Meaning | Leaves to |
|---|---|---|
| AVAILABLE | no account | EVALUATION_ACTIVE (purchase, if cash ≥ fee and the purchase cap is not reached), or FUNDED_ACTIVE (instant products) |
| EVALUATION_ACTIVE (stage 1) | balance B, floor F, peak P, days d, best day | EVALUATION_PASSED → VERIFICATION_ACTIVE (2-step) or FUNDED_PENDING → FUNDED_ACTIVE; ACCOUNT_BREACHED; expired |
| VERIFICATION_ACTIVE (stage 2) | fresh balance, same rules with a smaller target | FUNDED_ACTIVE; ACCOUNT_BREACHED |
| FUNDED_ACTIVE | trades; payout-cycle counters (days, qualifying days, best day, cycle profit) | PAYOUT_ELIGIBLE (the payout gate holds); ACCOUNT_BREACHED |
| PAYOUT_ELIGIBLE → PAYOUT_REQUESTED | the requested amount leaves the simulated balance; post-payout floor rule applied | PAYOUT_RECEIVED after the processing time + delay; or denial (account terminated, nothing paid) |
| PAYOUT_RECEIVED | **cash += split × amount (+ fee refund on the first payout where the firm refunds)** | FUNDED_ACTIVE; RETIRED (payout cap or operator rule) |
| ACCOUNT_BREACHED / TERMINATED / RETIRED | slot returns to AVAILABLE | RETRY_ELIGIBLE = AVAILABLE with cash ≥ fee |

Only the states a product uses are active. A 1-step product has no VERIFICATION; an instant product has no EVALUATION.

## 2. Intraday mechanics

A trading day is a sequence of up to *K* trades. Trade *j* has a net outcome *X_j* in R, multiplied by the risk *r_j* in currency, plus a floating path summarised by its adverse excursion *L_j ≤ min(0, X_j)* and favourable excursion *H_j ≥ max(0, X_j)*. For empirical strategies these are the trade's measured MAE and MFE.

Before each trade closes:

- **Floating equity:** low *B + L_j r_j*, high *B + H_j r_j*.
- **Intraday trailing:** the peak is reached before the trough (the conservative order):
  P ← max(P, B + H_j r_j); F ← min(max(F, P − D), lock).
- **Closed-balance trailing** (FTMO Instant): P ← max(P, B) after each closed trade.
- **Daily loss limit** (FTMO: equity versus the day's start balance):
  - breach (hard) or day stop (soft) when B₀ − (B + L_j r_j) ≥ DLL.
- **Maximum loss on equity:** breach when B + L_j r_j ≤ F.
- **Close:** B ← B + X_j r_j.
- **End of day:**
  - EOD trailing updates P and F from the closing balance;
  - end-of-day enforcement tests only the closing balance.
- **Pass:** the evaluation stage passes when **all** of these hold:
  - B ≥ target;
  - d ≥ minimum days;
  - best day ≤ c × B (consistency).

## 3. Cash ledger (the invariant)

**cash(t) = budget − Σ fees(≤ t) + Σ received(≤ t)**

- **Fees:** purchase, reset, monthly, activation.
- **Received:** split × the paid amount, plus a refunded fee.

**Net cash = received − fees.** Simulated balances never enter it. The ledger is logged event by event (PURCHASE, MONTHLY_FEE, ACTIVATION_FEE, STAGE_PASSED, PAYOUT_REQUESTED, PAYOUT_RECEIVED, PAYOUT_DENIED, BREACHED, RETIRED). A test reconciles the logged cash events to the path totals exactly.

## 4. Analytical anchors

**(a) Static barrier, fair coin (gambler's ruin).** With unit steps of size r, a target T and an allowance D (T and D multiples of r):

P(pass) = D / (D + T)

The engine matches this to 0.4036 vs 0.4000 (N = 20,000).

**(b) Drift.** With a per-trade win probability q, x = (1 − q)/q, a = D/r and b = T/r:

P = (1 − xᵃ) / (1 − xᵃ⁺ᵇ)

This is tested to within 4 standard errors. In continuous form, with drift μ and variance σ² per trade:

P = (1 − e^(−2μD/σ²)) / (1 − e^(−2μ(D+T)/σ²))

**(c) Optional stopping: why a funded account is an option.** Let the funded balance follow a martingale (zero alpha, zero cost) above a **static** floor −D. Every profit is withdrawn, and trading continues until breach. Then:

E[total withdrawn] = E[D + B_τ] → D as the horizon → ∞

because the account ends at the floor. So under zero alpha the participant's expected gross extraction is the **drawdown allowance itself**, times the split. The fee is the only certain cost. A static-drawdown product therefore has

E[net] ≈ P(funded) · split · D · ρ(H) − E[fees]

where ρ(H) ≤ 1 is the share of D extracted within the horizon. This can be **positive with zero alpha** when the fee is small relative to split × D × P(funded). The engine reproduces E[withdrawn] ≈ D within 8% (test).

**(d) Trailing drawdowns destroy most of that option.** Under an EOD or intraday trailing floor, the floor follows the peak. A martingale that rises first loses the gains it made above the trail until the lock. Withdrawals then reduce the balance toward a floor that has moved up, so the extractable amount shrinks to roughly the lock buffer plus what survives payout gates. This is why P400 found Topstep needed **+0.047 R** of edge while FTMO 2-Step needed −0.029 R.

**(e) Costs are a negative drift.** A per-trade cost c (in R) makes the zero-alpha process a supermartingale with drift −c per trade. Over N trades this costs about N·c·r. With fixed point costs, c falls as the stop widens (c = cost_pts / stop_pts). Wide stops, few trades and large R are therefore cheapest. The measured S1 cost was **0.025 R** at a median 78-point NQ stop; P906 derived **0.061 R** at a 12-point MES stop.

**(f) Minimum required edge.** e* solves E[net cash over 365 days | per-trade net expectancy e] = 0 for a given product, budget and policy (`E14`, bisection over e).
- **e* < 0** means the product's contract structure pays even a mildly losing trader in expectation.
- **e* + c < 0** means it pays at zero gross alpha under cost c.

## 5. Uncertainty

- **Monte Carlo error:** reported as standard errors on every mean and proportion.
- **Strategy-performance uncertainty:** handled separately, by re-running every result on alternative trade distributions:
  - S1's discovery-only versus holdout-only trades;
  - degraded versions;
  - a bootstrap (`07_…`).
- **Contract uncertainty:** rule variants (`E18`).

**A Monte Carlo standard error never stands in for strategy uncertainty.**
