# /docs/87-p837-negative-rr-prop-firm-spec.md

# Project Aurum — P837: Negative-RR Prop-Firm Payout Optimisation

| Field | Value |
|---|---|
| Document ID | DOC-87 |
| Status | **SPECIFICATION ONLY — not implemented, not run.** Activation gate in §10 |
| Written | 2026-10-27 |
| Depends on | DOC-84 (lab), DOC-85 (P836), DOC-86 (real-data runbook), DOC-11 `doc-11-v2` |

## 1. Question

Prop-firm accounts cap the trader's loss at the account fee and pay out a
share of profits above a target, under drawdown, consistency and conduct
rules. Small-target, wide-stop exits ("negative RR") raise the win rate
and change the path a challenge takes. P837 asks two separate questions
and never merges them:

1. **Trade level.** For Aurum's existing entry signals, what is the net
   expectancy at each target/stop ratio, after realistic costs, against
   random entries with the same exits?
2. **Account level.** Over the whole account lifecycle — purchase,
   evaluation, funded trading, payouts, termination, repurchase — what are
   the probabilities and the expected net cash, under each firm's
   verified rules?

A strategy with negative trade expectancy can only look attractive at the
account level because losses are capped by the fee. That is the
hypothesis to test, not to assume, and it is exactly the behaviour many
firms' conduct rules target (§6).

## 2. Ratio convention and what it implies

"1:k" means **risk k units to earn 1**: the stop is k times farther from
the entry than the target. In lab terms the stop distance is set by the
entry signal (1R) and `target_r = 1/k` — already expressible
(`ExitPolicy.target_r` must only be positive).

| Ratio | `target_r` | Break-even win rate, zero cost: k/(k+1) |
|---|---|---|
| 1:1 | 1.000 | 50.0% |
| 1:2 | 0.500 | 66.7% |
| 1:3 | 0.333 | 75.0% |
| 1:5 | 0.200 | 83.3% |
| 1:8 | 0.125 | 88.9% |
| 1:10 | 0.100 | 90.9% |
| 1:15 | 0.0667 | 93.75% |
| 1:20 | 0.050 | 95.2% |

Costs are paid per trade, not per unit of reward. A round-trip cost of c R
is a fraction c / (1/k) = k·c of the target: at 1:20 a cost of 0.02R eats
40% of every win. Spread sensitivity is therefore the first result
reported for every ratio, as a **break-even spread** (the spread at which
net expectancy reaches zero), alongside the measured spread from DOC-86 §9.

Null expectation: with no entry skill, price is close to a martingale at
these horizons, so every ratio has expectancy ≈ −costs. The win rate rises
toward k/(k+1) and expectancy does not improve. **Any improvement that
appears from changing the ratio alone, with random entries showing the
same improvement, is an artefact or a cost-model error, not an edge.**

## 3. Trade-level design

- **Entries.** Reused unchanged: every P836 family that reached at least
  INCONCLUSIVE on real development data, at its best development variant
  (parameters frozen), plus the P836 conditional filters that were PROMISING
  (frozen as fitted). No new entry logic in P837.
- **Exits.** Exit grid = the eight ratios above, each with the
  family's own time/session exit as a backstop. Stop = the signal's stop
  (1R). No trailing, no partials (they change the ratio mid-trade).
- **Sequencing and ambiguity.** Small targets sit close to the entry, so
  stop and target often fall inside the same bar. DOC-11 §4.5 /
  lab engine v2 resolve this against the trader (stop first; no target on
  a limit's fill bar) and report the optimistic bound beside it. Rules:
  - Bar size: **1-minute bars are required** for 1:8 and smaller targets;
    on 5-minute bars these ratios are reported but cannot be judged.
  - A variant whose same-bar ambiguity share exceeds the existing 25% limit
    (`MAX_AMBIGUOUS_SHARE`) is INCONCLUSIVE, never PROMISING.
  - **Geometric feasibility.** A variant is excluded if the median target
    distance is less than 3× (spread + 2 ticks). A target inside the spread
    is not tradeable.
- **Costs.** The measured spread and commission from DOC-86 §9; results at
  0.5×–3× costs; the 1.5× stress rule applies unchanged.
- **Controls.** Random entries matched on count, direction share,
  time of day and stop distance, run with **the same ratio** (the existing
  matched controls already do this per exit policy), plus direction-random
  entries on the strategy's own timing.
- **Measured per ratio.** Realised win rate (and its CI), mean net and
  gross R, break-even spread, ambiguity share, optimistic-bound gap, time
  to exit, worst losing streak, and the per-trade cost as a share of the
  target.

## 4. Account-lifecycle model

The existing `portfolio.prop_firm.evaluate` models the evaluation phase
only, from daily R aggregates, with the daily-loss check applied to the
day's closing P&L. That is not enough for P837, where one stop can be ten
or twenty times a win and limits are breached intraday. The P837 model
(to be built after the gate) must:

1. **Replay trade sequences intraday.** Equity is updated at every trade
   exit, and on open positions by bar (mark-to-market on the conservative
   bar extreme), so daily-loss and maximum-loss limits are tested where a
   firm tests them. Whether a firm measures equity or balance is a rule
   field, never a default.
2. **Model every stage.** Purchase (fee) → evaluation phase(s) (target,
   limits, minimum and maximum days) → funded account (the same or
   different limits) → payout requests (first-payout delay, frequency,
   minimum, cap, split, buffer left in the account) → termination on any
   breach → repurchase (with or without reset discounts, only if sourced).
3. **Sample sequences honestly.** Block bootstrap of whole trading days
   (preserving intraday order and loss clustering) from the real trade
   lists, on development and validation partitions separately. Never the
   holdout (§8).
4. **Size by rule, never by drawdown.** Risk per trade is a grid of a few
   fractions of the account (for example 0.25%, 0.5%, 1%), each capped by:
   the firm's own maximum-risk rule if it has one; a stop never exceeding a
   pre-registered share of the daily limit; and the position-size
   increments the account allows. **Sizing a trade to risk the entire
   remaining drawdown is never assumed to be permitted**; a firm whose rules
   are silent on it is treated as prohibiting it until the owner confirms
   otherwise in writing.
5. **Report distributions, not just means.** For each strategy × ratio ×
   risk fraction × firm plan:
   - P(pass each evaluation phase);
   - P(terminated), by stage and by which rule;
   - P(at least one payout);
   - the number of attempts before the first payout (distribution and
     median);
   - cumulative fees paid until the first payout (distribution);
   - expected payouts per attempt and in total over a fixed budget of
     attempts;
   - expected net cash (payouts − fees) with a bootstrap CI;
   - P(net loss) over that budget;
   - time to first payout.

**An advertised payout is not a guaranteed payout.** Payout refusal (for a
consistency breach found at review, a conduct-rule finding, or the firm
not paying) is a parameter with no reliable estimate. Results are
therefore reported at refusal rates of 0%, 10% and 25%, and a plan is
called attractive only if expected net cash stays positive at 25%.

## 5. Rules data — verified or blocked

Every firm and plan is a record extending `AccountRules`:

- source URL or document, `verified_on` date, plan name, fee;
- profit target(s) per phase;
- daily loss: amount, balance or equity basis, reset time and timezone;
- maximum loss: static or trailing, trailing on what (equity high, end of
  day), and when it stops trailing;
- minimum and maximum days;
- consistency rules (best-day share, lot-size consistency);
- payout delay, frequency, minimum, cap, split and buffer;
- maximum risk per trade or lot size;
- news, overnight and weekend rules;
- every prohibited-strategy clause, quoted.

A field that cannot be sourced makes that plan **BLOCKED**; it is never
filled with a typical value. Rules change, so `verified_on` older than 30
days at run time also blocks.

## 6. Prohibited strategies and conduct rules

Before any lifecycle number is computed, each strategy × ratio × sizing
variant is checked against the plan's quoted clauses. A clause that
plausibly covers the variant makes it **INELIGIBLE** for that plan, and it
is reported as such, not optimised around. Clauses to check include:

- minimum holding times, or bans on "tick scalping" and "high-frequency" trading;
- martingale, grid, averaging-down or "all-in"/gambling bans;
- hedging and cross-account rules;
- exploiting price or latency errors;
- news-window trading;
- maximum risk per trade;
- "strategies designed to pass the evaluation rather than trade
  consistently".

Wide-stop, tiny-target variants are the ones most likely to fall under
these clauses; that is a finding to report, not a constraint to evade.

## 7. Conditional entry filters

The P836 conditional study (DOC-85 §5) is reused as is. A filter that
was PROMISING on P836 real data is applied, frozen, to P837 entries; P837
does not fit new filters to account outcomes (that would optimise on
lifecycle noise). Whether a filter that improved trade expectancy also
improves lifecycle economics is one of P837's reported comparisons.

## 8. Governance

- **Partitions.** Development: exploration of ratio × risk × plan.
  Validation: one pre-registered look at the frozen best combination per
  strategy, the same rule as every lab family. **The holdout is never read**;
  it stays behind `unlock-holdout`.
- **Multiple testing.** The trials are ratios × risk fractions × plans ×
  strategies. Benjamini–Hochberg runs across all of them on the primary
  metric — expected net cash per attempt at the 10% refusal rate — and the
  number of trials is reported beside every result.
- **Primary metric pre-registered here**: expected net cash per attempt
  (payouts × split − fees), development first, then validation.
  Secondary metrics are descriptive.
- **No live accounts.** P837 is research. It buys no account and places no
  order. Any real purchase is the owner's decision outside the lab.

## 9. What P837 must not assume

- That negative-RR targets have any edge without entry skill (the null
  says they do not).
- That a firm permits risking the remaining drawdown, any lot size, or any
  strategy its rules do not explicitly allow.
- That a payout will be paid, or paid on time.
- That 5-minute bars can judge targets of a few ticks.
- That spot or CFD gold results transfer to a futures-based firm without
  retesting.
- That fees, splits or rules seen on a website today will hold.

## 10. Activation gate

P837 stays in specification until all of these are true:

1. A real-market P836 campaign has completed (DOC-86 steps 12–13): at
   least one `real_market` experiment, zero code errors, ledgers verified,
   holdout summary all zeros.
2. Costs in that campaign come from measured evidence (DOC-86 §9).
3. 1-minute XAU/USD bars are exported and audited (needed for the small
   targets in §3).
4. At least one firm plan's rules are recorded with sources (§5).

Then the build is small and bounded:

- an exit grid of eight `target_r` values on frozen entries (no engine change);
- an intraday lifecycle simulator extending `portfolio.prop_firm` (§4);
- a rules-record schema with the conduct-rule check (§5–6);
- tests, including the null: random entries must show no lifecycle edge
  beyond what the fee cap alone produces.

## 11. Deliverables when run

Per strategy × ratio:

- the trade-level table (§3);
- break-even spread against the measured spread;
- the random-entry comparison.

Per strategy × ratio × risk × plan:

- the lifecycle distributions (§4) at three refusal rates;
- the eligibility verdict (§6).

Also:

- a ranked list of eligible combinations with q-values;
- the validation look for each frozen best combination;
- a limitations section.
