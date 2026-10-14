# Next decision: US100 proxy screen on LSE data (2026-10-13)

## Verdict

**No configuration shows a credible advantage. Every configuration that could be tested is REJECTED** under the frozen §7 rules (`REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET`).

| Experiment | Data | P0 base net (trades) | All six configs | Status |
|---|---|---|---|---|
| E-LSE-2 | `NQ.F` 1-minute bars, 2016-05 → 2026-09, 1,982 sessions; **assumed costs** | **−4,744 pts (5,918)**; −3,772 even at zero cost | all negative at every cost level and in every period | REJECTED, PROVISIONAL (assumed costs) |
| E-LSE-1 | `NAS100/USD` ticks, observed bid/ask, as declared | — | — | **stopped** by integrity hard stops (duplicates, null asks) |
| E-LSE-1b | as E-LSE-1, with exact duplicates and the 9 outside-RTH null asks removed; 2026-04-30 → 09-30, 65 sessions | **−499 pts (193)**; gross +62, spread cost 560 | all negative at base | REJECTED, PROVISIONAL (relaxed hard stops, 5 months) |

## What this establishes

- **E-LSE-2:** on ten years of Nasdaq-100 futures prices, the frozen session fair-price reversion entries **lose before costs**:
  - in all six configurations;
  - in 10 of 11 years;
  - in the discovery, validation and holdout periods;
  - against random timing, doing worse than 97.9% of random entries.
  
  Bar ambiguity (14 trades) and the cost assumption (negative at zero cost) cannot explain the loss.
- **E-LSE-1b:** on five months of observed vendor quotes:
  - the gross movement captured is about 0.3 points per trade;
  - crossing the quoted spread costs about 2.9 points per trade;
  - the entries are statistically indistinguishable from random timing (54% of random runs did as well).

## What remains unverified

- **The FTMO US100.cash screen itself:** different spreads and quote source. Its single local step is unchanged (`../us100-cfd-proxy-screen/NEXT_DECISION.md`).
- **MNQ contract-level behaviour:** `NQ.F` is a continuous ticker with an undocumented roll and modelled fills.
- **Weaknesses of the tick evidence:** E-LSE-1 is stopped, and E-LSE-1b relaxes two hard stops and covers only 5 months.
- **The LSE licence**, which is unverified. The trade logs in this folder contain vendor bid/ask values at each fill, so check the licence before committing them.

## Single highest-value next action

**Stop spending on this hypothesis.**
- Do **not** buy CME MNQ data for the session fair-price reversion idea.
- Do **not** proceed to Phase 2 (that needed a CANDIDATE).
- The only remaining check worth its cost is the **free, already-built FTMO run on the Mac** (`python3 backtest_us100_proxy.py --raw-dir …`). It would confirm or contradict the LSE result on the exact broker feed. Unless it produces a §7 CANDIDATE that also passes the robustness tests here, the hypothesis should be retired.

## Housekeeping

- **Rotate the LSE API key:** it was pasted into chat.
- **Raw data** (about 220 MB of ticks and 41 MB of candles) is only in the session scratchpad, outside the repo, and will be discarded with the session.
- **Nothing has been committed or pushed.**
