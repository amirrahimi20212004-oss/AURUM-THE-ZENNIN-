# 09 · Payout extraction optimisation (E8, E13)

**Sources:**
- `results/tables/payout_policy.md` (E8: 8 FTMO products × 3 trade models × 9 policies, 10,000 paths);
- `payout_reliability.md` (E13).

All figures are E[net cash] over 252 trading days with a £1,000 budget.

## Policies tested

| Policy | Rule |
|---|---|
| `earliest_max` (default) | Request the maximum allowed at the first eligible date. Keep 25% of the max-loss allowance above the floor (`keep_room`). Stop trading while the request is pending. |
| `keep_room_0` / `keep_room_half` | Same, but keep 0% or 50% of the allowance as room. |
| `keep_trading_while_pending` | Continue trading during processing. |
| `half_of_available` | Withdraw only half of what is available. |
| `threshold_2x_min_or_500` / `threshold_1000` | Wait until available profit ≥ max(2 × the firm minimum, 500) or ≥ 1,000. |
| `retire_after_1` / `retire_after_3` | Stop trading the account after the 1st or 3rd received payout. |

## Results (Z0c zero-alpha benchmark)

| Policy | FTMO 1-Step 10K | FTMO 2-Step 70K | FTMO Instant 20K |
|---|---|---|---|
| **earliest_max** | **£249** | £437 | **£538** |
| keep_room_0 | £253 | £437 | £504 |
| keep_room_half | £217 | £437 | £422 |
| keep_trading_while_pending | £260 | £486 | £465 |
| half_of_available | **£62** | £210 | **−£123** |
| threshold_2x_min_or_500 | £174 | £453 | £538 |
| threshold_1000 | **−£310** (never reached) | £481 | £344 |
| retire_after_3 | £151 | −£39 | £393 |
| retire_after_1 | **−£87** | **−£538** | **−£521** |

## Findings

1. **Withdraw the maximum, as early as allowed.**
   - Under zero or small alpha, money left in the account is still exposed to the floor.
   - Money withdrawn is realised cash, and on FTMO 1-Step it also **resets the trailing max loss** below the new balance.
   - `half_of_available` cuts EV by 50–120%.
2. **Never retire a working funded account after the first payout.** `retire_after_1` turns every product negative. The option value is in the *repeat* payouts:
   - 1.6 payouts per path on average for 1-Step 10K;
   - 2.9 for Instant 20K.
3. **Thresholds help only where the payout process itself favours larger requests.**
   - 2-Step 70K: `threshold_1000` gives £481 vs £437. That is within about 1.5 s.e. and not significant.
   - On small accounts a high threshold is never reached.
4. **FTMO Instant needs `keep_room`.**
   - Instant's max loss trails the **highest closed balance and never resets**.
   - Withdrawing everything leaves the balance sitting just above a floor that has ratcheted up.
   - Before `keep_room` was added, Instant paths that kept trading while a payout was pending had P(first payout) ≈ 0.03 (an engine finding, fixed and tested; `01_…`).
   - With 25% room, Instant 20K gives £538. With 0% it gives £504; with 50%, £422.
5. **Trading while a payout is pending:**
   - slightly positive on 1-Step and 2-Step (+£11 and +£49, within noise);
   - negative on Instant (−£73).
   - **Default: stop while pending.** It costs little and avoids a breach that could void the pending payout. The void-on-breach rule is UNKNOWN for FTMO, so it is treated conservatively.

## E13: payout reliability (the extraction policy cannot fix this)

| Product, trades | No denial | 10% denial | 25% denial | 25% denial + 21-day delay |
|---|---|---|---|---|
| FTMO 1-Step 70K, Z0c | £1,538 | £994 | £394 | £223 |
| FTMO 1-Step 70K, S1 | £2,160 | £1,665 | £1,028 | £793 |
| FTMO 1-Step 140K, Z0c | £1,866 | £1,187 | £469 | £357 |
| FTMO 2-Step 70K, Z0c | £437 | £84 | **−£266** | −£362 |
| FTMO 2-Step 70K, S1 | £2,710 | £1,693 | £730 | £400 |
| FTMO Instant 20K, Z0c | £538 | £135 | **−£266** | −£300 |
| FTMO 1-Step 10K, Z0c | £249 | — | £2 | −£50 |

- **Denial is modelled per request:** a denied request pays nothing and the account is closed, which is the conservative case.
- **Zero-alpha extraction is fragile to denial.** A firm that denies about 1 in 4 rewards for "prohibited strategy" or "gambling" removes all of the zero-alpha value except on 1-Step 70K and 140K.
- **FTMO's actual denial rate is UNKNOWN.** It is not published. This is the second gate in `17_…`.

## Extraction policy to use (only if a route's gates pass)

1. **Request the maximum at the first eligible date:**
   - 1-Step and 2-Step: day 10 trading-equivalent;
   - Instant: 14 calendar days.
2. **Keep 25% of the allowance as room** (FTMO Instant mandatory).
3. **Flat while pending.**
4. **Never retire a live funded account voluntarily.** Retire only on a stop condition (`17_…`).
5. **Treat each received payout as realised.** Reinvest only from realised cash, and only into the next purchase in the budget's sequence (`12_…`).
