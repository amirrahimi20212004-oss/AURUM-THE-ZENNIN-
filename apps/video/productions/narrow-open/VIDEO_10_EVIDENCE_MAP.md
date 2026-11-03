# Aurum Research 10 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `open_start` | 9:30 | the opening range starts (New York time) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p804/00-orb-validation.md#L28 |
| `open_end` | 9:35 | the opening range ends | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p804/00-orb-validation.md#L28 |
| `open_min` | 5 | length of the opening range, minutes | derived: open_end - open_start |
| `target_x` | 10× | the target, in multiples of the entry-to-stop distance | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p804/00-orb-validation.md#L30 |
| `candles` | 2,391,926 | five-minute candles measured | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L295 |
| `years` | 2008–2026 | period | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L295 |
| `trades` | 4,328 | trades analysed | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_definition/trades_analysed |
| `hits` | 109 | trades that reached the 10x target | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_definition/trades_exiting_at_the_target |
| `features` | 53 | conditions measured around every trade | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/family_wise_test/features |
| `rej_trend` | TREND | rejected condition: trend duration | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L131 |
| `rej_vol` | VOLATILITY | rejected condition: realised volatility percentile | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L127 |
| `rej_gap` | GAPS | rejected condition: absolute overnight gap | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L134 |
| `rej_day` | DAY OF THE WEEK | rejected condition: day of week | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L207 |
| `q1_rate` | 4.96% | share of trades reaching the target, opening-range quintile Q1 (Q1 narrowest) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q1/tail_rate<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L188 |
| `q1_cost` | 0.035R | median trading cost as a share of the risk (R), quintile Q1 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q1/median_cost_r |
| `q2_rate` | 3.35% | share of trades reaching the target, opening-range quintile Q2 (Q1 narrowest) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q2/tail_rate<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L189 |
| `q2_cost` | 0.025R | median trading cost as a share of the risk (R), quintile Q2 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q2/median_cost_r |
| `q3_rate` | 1.97% | share of trades reaching the target, opening-range quintile Q3 (Q1 narrowest) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q3/tail_rate<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L190 |
| `q3_cost` | 0.020R | median trading cost as a share of the risk (R), quintile Q3 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q3/median_cost_r |
| `q4_rate` | 1.62% | share of trades reaching the target, opening-range quintile Q4 (Q1 narrowest) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q4/tail_rate<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L191 |
| `q4_cost` | 0.015R | median trading cost as a share of the risk (R), quintile Q4 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q4/median_cost_r |
| `q5_rate` | 0.69% | share of trades reaching the target, opening-range quintile Q5 (Q1 narrowest) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q5/tail_rate<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L192 |
| `q5_cost` | 0.010R | median trading cost as a share of the risk (R), quintile Q5 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/Q5/median_cost_r |
| `ratio` | 7.15× | target-hit rate, narrowest quintile over widest | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/tail-intelligence.json#/tail_rate_by_opening_range_quintile/concentration_ratio_Q1_over_Q5<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p805/00-tail-trade-intelligence.md#L194 |
