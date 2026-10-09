# P910 Phase 0 — Audit of P909

**Date:** 2026-10-09. **Inputs:** P909 commit 58c51c3. **Machine-readable
output:** `audit.json`, produced by `apps/core/scripts/research/p910/audit.py`.

Every P909 number was treated as a hypothesis. The verdict on each is
below.

## 1. What was inspected

| item | path | state |
|---|---|---|
| P909 document and report | `docs/evidence/p909/00-capital-acquisition-reality-check.md`, `report.html` | read |
| P909 simulation and derivation | `apps/core/scripts/research/p909/study.py`, `derive.py` | read, re-run |
| P906 account simulator | `apps/core/scripts/research/p906/engine.py` (P905 engine, extended) | read line by line against FTMO's rules (section 4) |
| P906 registry, conduct and friction | `p906/registry.py`, `conduct.py`, `friction.py` | read |
| **Simulator tests** | none existed for P905–P909 | **gap.** Added in `apps/core/tests/test_p910_capital_gate.py` |
| P908 cost assumptions | `p908/model.py` (`CLUSTERS`: markups ASSUMED, "FTMO's swap tables … could not be read") | read |
| P833 and P834 friction | P833 stop-exit audit (MES futures tape); P834 ORB (+0.0014 R, t +0.36) | read |
| Infrastructure | Python 3.11, no numpy; `apps/core/.venv` (pytest, ruff, black, mypy) | used |

## 2. Reproduction

| check | result |
|---|---|
| Full re-run of `p909/study.py` then `p909/derive.py` (seed 909, 80 s on 4 cores) | **byte-identical.** `study.json` sha256 `ca7162da…a948b7` and `derived.json` sha256 `71c00025…48b7` match the committed files |
| Independent single-job re-run of the decisive row (FTMO 1-Step, edge −0.06, n 1) | **exact match** (`audit.json: rerun_matches_committed_row`) |
| Different seed (910) and N (5,000), same policy (Phase 4 row "P909 1.43%/1.0%") | **+$133 ± 34** against P909's +$134 ± 46: reproduced |

The critical simulator calculations reproduce, so this audit may proceed
to the later phases.

## 3. Where each P909 figure comes from, and what it actually means

### +$134 (FTMO 1-Step, "no edge", base world)

- **Source:** `study.json` row: FTMO 1-Step, **net edge −0.06 R**, 1 trade
  a day, k_eval 7, k_funded 10, $1,000 budget, seed 909, N 3,000. Picked by
  `derive.py` as the best account in the "base friction 0.06 R / no edge"
  world.
- **What it means:** a **losing** trade stream (gross 0, minus the 0.06 R
  MES friction proxy) still shows positive EV. The fee caps losses at
  $579, while payouts are uncapped.
- **Uncertainty:** SE $45.8, 95% CI **+$44 to +$224**.
- **Selection bias:** P909 reported the better of n = 1 and n = 3 after
  seeing both. At n = 3 the same row is **−$524**.
- **Verdict: reproduces, but mislabelled.** It is the value of a payout
  option on a losing synthetic stream, not "geometry with no edge".

### 15% (P(any payout within 12 months))

- **Source:** the same row, p_pay 0.149, SE 0.0065.
- **Verdict:** reproduces. It is conditional on the synthetic i.i.d.
  stream and on the judgement-based denial table.

### $1,885 ("friction removal is worth +$1,885")

- **Source:** frictionless no-edge ECAV (+$2,019) minus base no-edge ECAV
  (+$134) on the same account. SE $113.
- **What it means:** this is the value of **+0.06 R of net edge**. It is
  called "friction removal" only because 0.06 R was the friction proxy.
- **Verdict: wrong as a cost claim.**
  - No FTMO friction had been measured.
  - Removing all friction is impossible.
  - The proxy was built for a **different product**: MES futures with a
    12-point stop, a $1.22 commission and a CME tape (P906 `friction.py`).
  - FTMO CFDs have different commissions (zero on indices, $5 per lot
    round turn on FX), spreads and swaps.
  - P910 measured that FTMO index commission at a 1-ATR stop is
    0.0000 R. The 0.06 R figure has no FTMO basis in either direction.

### 0.06 R (base friction)

- **Source:** P906 `friction.py` base case for MES at a 12-point stop with
  w 0.5, = 0.0613 R.
- **Verdict:** a **product mismatch** when applied to FTMO. As an MES
  number it is traceable to P833's measured stop exits.

### 0.03 R (P909's purchase threshold)

- **Source:** none. No script, JSON or derivation produces it. It first
  appears in P909's prose as a condition ("only if the measurement shows
  friction ≤ 0.03 R").
- **Verdict: unsupported.** It is retired as a decision threshold
  (Phase 5).
- **Structural objection:** friction can only be judged against a gross
  edge. With no validated gross edge, every friction level fails.

### 1.4% risk per trade

- **Source:** FTMO's "maximum recommended risk … 1% to 1.5% of the initial
  account balance" (blog, quoted in section 4). P909's ADM policy sets
  k_eval = 7, which gives **1.43% in the evaluation**.
- **What was actually simulated:** in the funded stage
  `kf = min(10, int(0.8 × f_dd / win_thr))`, and FTMO's win_thr is 0, so
  kf = 10, i.e. **1.0% funded**.
- **Verdict: partly misreported.** P909's text says "1.4% per trade"
  throughout; the simulated policy was 1.43% and then 1.0%. Phase 4
  re-runs every level as a single constant risk.

### Ticket cost "~£460" and fee $579

- **Source:** fee = €499 × 1.16 (P906 `EURUSD = 1.16`). The £ figure has
  no source in code.
- **At today's reference rates** (Yahoo, 2026-10-09): EUR/USD 1.1230 and
  GBP/USD 1.3244, so **€499 = $560 = £423**.
- **Verdict:** $579 overstates the fee by 3.3% and "~£460" overstates it
  by 8%.
- **Further caveats:**
  - FTMO also showed €399 and €439 promotional prices (PRIMARY-SNIP).
  - The price paid depends on the account currency and the checkout
    date. It is UNKNOWN until checkout.
  - Phase 4 keeps $579 for comparability. The conclusions do not depend
    on the $19 difference.

### $1,000 fee budget

- **Source:** an assumption carried from P905.
- **Verdict:** a modelling choice, not an affordability fact. P909 itself
  starts "from £0". At $579 a ticket the budget buys **one** ticket, so
  "programme" and "single ticket" rows are identical for FTMO 1-Step.
  P909's two columns for this account show the same +$134 for that
  reason.

## 4. Current official FTMO 1-Step rules versus the simulator

All rules were read on 2026-10-09 from ftmo.com.

| rule | official text | `registry.py` / `engine.py` | match |
|---|---|---|---|
| Profit target | "The Profit Target for the FTMO Challenge is calculated as 10% of the Initial Simulated Capital" ([trading objectives](https://ftmo.com/en/trading-objectives/)) | phases ((10,000, 0),) | ✓ |
| Minimum trading days | the minimum-days rule "applies to both phases … of the FTMO Challenge: 2-Step" only | 0 | ✓ |
| Time limit | Trading Period "Unlimited" ([1-Step page](https://ftmo.com/en/1-step-challenge/)) | eval_max_days None | ✓ (the 12-month horizon truncates; open accounts are not lost, see 06) |
| Max daily loss | equity "(i.e., Balance + Open Positions P/L ± Swaps – Commissions) cannot drop" below "the account balance recorded at 00:00 CE(S)T of the current day" minus "3% of the Initial Simulated Capital" | hard limit at 3% of the day's P&L from the prior close; the intraday low includes winners' MAE | ✓ for flat-overnight trading. Swaps and commissions are not in the barrier, only in the mean via the edge shift (small at 1 trade a day) |
| Max loss | "end-of-day trailing limit": "the highest account balance achieved at 00:00 CE(S)T of any preceding trading day" or, "if higher, the amount of Initial Simulated Capital", minus 10%. "The limit can only increase, but never decrease." | `eod`: floor = max(hwm, 0) − 10%, with hwm updated on closing balances | ✓ (tested) |
| Max loss after reward | "the Maximum Loss Limit fully resets, returning the first-day limit to 90% of the Initial Simulated Capital" | after a claim on `eod`, hwm = p, so the floor = p − 10% | ✓ (tested) |
| Best Day | "your Best Day does not represent more than 50% of your Positive Days' Profit"; "Exceeding the Best Day limit is not treated as a rule breach" | evaluation: `cons_positive`, pass is delayed and not breached | ✓ (tested) |
| Best Day on the funded account | "For FTMO Account, continuous compliance with applicable Trading Objectives is required"; whether Best Day gates rewards is not stated | not applied | **UNKNOWN.** Sensitivity in 06: P(≥ 3 payouts) falls from 0.105 to 0.066 at 1% risk under the mixture |
| First reward | "on the 14th or any following day after the first placed trade" ([withdrawals FAQ](https://ftmo.com/en/faq/how-do-i-withdraw-my-profits/)) | first_days 10 trading days | ✓ |
| Later reward cycles | not stated on any page found | cycle_days 10 | **UNKNOWN (decisive for repeat payouts)** |
| Split | "90% of your simulated profits" | 0.90 | ✓ |
| Fee refund | 1-Step: fee "not refunded" (FAQ, search extract; PRIMARY-SNIP) | refund False | ✓ |
| Price | €499 list; €399 and €439 promotions seen | $579 (= €499 × 1.16) | ≈ (see section 3) |
| Overnight and weekend | evaluation: no restriction. FTMO Account, Standard type: close "shortly before the markets close for the weekend" or if the rollover "lasts longer than 2 hours". **Swing "is not offered for the FTMO Challenge: 1-Step."** | not modelled (the policy is intraday) | ✓ for intraday. **✗ for P908's trend book**, which assumed FTMO Swing: no 1-Step trend route exists |
| Leverage (Standard) | FX 1:100, metals and indices 1:50, US2000 1:30, crypto 1:3.33 (symbol table, `leverageStandard`) | not modelled | a 1.4% stop-out risk on a 1-ATR index stop needs ≈ 1.4% / (ATR/price) notional. For US500, ATR/price = 0.91%, giving ≈ 1.5 × equity, well inside 1:50 |
| Per-trade risk | no numeric cap. "we can generally recommend … not to risk more than 1% per trade idea"; "The maximum recommended risk on one trading position is … 1% to 1.5% of the initial account balance" ([blog, modified 2025-12-05](https://ftmo.com/en/blog/how-much-should-you-risk-on-one-trade/)) | k = 7 gives 1.43% | **1.4% is permitted**: inside the "maximum recommended" band but above the general 1% guidance |
| Conduct | forbids "overleveraging, overexposure, one-sided bets, account rolling" and "opening substantially larger position sizes compared to your other simulated trades, on any of your accounts"; sanctions: "forfeiture of any potential Rewards, or even termination of all agreements" ([forbidden practices, modified 2026-02-02](https://ftmo.com/en/forbidden-trading-practices/)) | deny_p from P906's **JUDGEMENT** table (1.5% per claim at ≤ 14% of drawdown) | judgement, not measurement |
| Free trial | "See if the 1-Step FTMO Challenge fits your strategy with a 14-day Free Trial"; rewards not offered; target reportedly halved | — | exists. **Not accessible from this environment** (needs a personal sign-up and a trading terminal) |

### Engine assumptions that no rule page can confirm

These belong to the synthetic stream, not to FTMO:
- one i.i.d. Bernoulli trade a day, with w 0.5;
- winners' MAE ~ U(0, 0.6 R);
- losers lose exactly 1 R: no slippage through the stop, no gaps;
- continuous position sizes;
- friction modelled only as a shift in the mean.

## 5. Discrepancies found

1. **"$1,885 from friction removal"** is the value of 0.06 R of edge,
   computed from a futures friction proxy (section 3).
2. **"1.4% per trade"** was 1.43% in the evaluation and 1.0% when funded.
3. **The fee is overstated:** $579 against $560 at spot; "~£460" against
   £423 at spot.
4. **The best of n = 1 and n = 3 was selected after both were seen.** The
   n = 3 row is −$524.
5. **The 0.03 R threshold** has no derivation anywhere in the repository.
6. **P908's trend route assumed FTMO Swing**, which FTMO 1-Step does not
   offer. The funded 1-Step must be flat before weekends.
7. **P908 said FTMO swap tables were unreadable.** They are published as
   JSON at `ftmo.com/wp-json/ftmo/symbols`, the data behind
   `ftmo.com/en/symbols/`. P910 read them (02, 04).
8. **P908 is internally inconsistent.** Its decision rule funds trend at a
   markup ≤ 0.5% a year, but its own swap-kill figure for +0.02 R is
   0.067% a year (`p908/model.json`). Flagged, not repaired.
9. **No simulator tests existed.** Nineteen tests were added: closed-form
   gambler's ruin, FTMO trailing, daily, best-day and reset rules, cost
   conventions and the gate.

## 6. Unknowns carried forward

- The payout cycle after the first reward. This is decisive for "repeat
  payouts", so gate condition 1 is UNKNOWN.
- Whether Best Day applies on the funded account (sensitivity reported).
- The review and denial probability (judgement).
- The exact checkout price and account currency.
- Every observed execution cost: spread, slippage and the swap actually
  charged.
