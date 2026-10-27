# Aurum Research 04 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `ticks` | 9,554,056 | usable XAU/USD quotes (ticks) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-a-quote-corpus-audit.md#L7 |
| `ticks_m` | 9.55 million | the same, in millions | derived: ticks / 1e6, two places |
| `ticks_short` | 9.5 million | the same, for the title | derived: ticks / 1e6, truncated to one place |
| `span` | MAY–AUG 2026 | quote window | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-a-quote-corpus-audit.md#L8 |
| `med` | 60¢ | median spread, whole sample | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L11 |
| `p95` | $2.75 | 95th-percentile spread, whole sample | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L15 |
| `may_med` | 61¢ | median spread, 2026-05 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L32 |
| `may_p90` | 64¢ | 90th-percentile spread, 2026-05 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L32 |
| `jun_med` | 66¢ | median spread, 2026-06 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L33 |
| `jun_p90` | $2.87 | 90th-percentile spread, 2026-06 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L33 |
| `jul_med` | 58¢ | median spread, 2026-07 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L34 |
| `jul_p90` | 64¢ | 90th-percentile spread, 2026-07 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L34 |
| `aug_med` | 54¢ | median spread, 2026-08 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L35 |
| `aug_p90` | 71¢ | 90th-percentile spread, 2026-08 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L35 |
| `asia_p90` | 86¢ | 90th-percentile spread, asia session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L49 |
| `london_p90` | 77¢ | 90th-percentile spread, london session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L50 |
| `ny_p90` | $2.10 | 90th-percentile spread, new_york session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L52 |
| `assumed` | 25¢ | the spread Aurum's cost model had assumed | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/README.md#L29 |
| `ratio` | 2.4× | measured median over the assumed spread | derived: med / assumed |
| `friction_verdict` | NOTHING PAID ITS COSTS | M82-M86: nothing came close to paying trading costs | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/README.md#L54 |
| `exits` | 347 | real afternoon stop exits measured on the one-second tape | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/01_the_hole/afternoon_stop_exits |
| `at_price` | 5 in 8 | share of stop exits where price traded through the stop (filled at the level) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/02_three_prices/distribution/traded_through/share |
| `at_price_n` | 217 | those exits, counted | derived: at_price × exits |
| `gap_median` | ZERO | median gap beyond the stop, bp | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/02_three_prices/distribution/gap_bp/median |
| `cost_r` | 0.0082R | mean total stop-exit cost (gap + half spread), in R | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/02_three_prices/raw_tables/total_r/mean<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p833/stopfill.py#L103 |
| `stake_usd` | $1,000 | illustrative risk per trade: 1R as $1,000 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p833/stopfill.py#L103 |
| `cost_usd` | $8 | mean stop-exit cost on a trade risking $1,000 | derived: cost_r × stake_usd, to the dollar |
| `bad_open` | $4,536 | the bad print's one-second open | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/03_two_defects/bad_print/below_session_low_bp |
| `bad_prev` | $4,862 | the previous close | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/03_two_defects/bad_print/below_session_low_bp |
| `bad_low` | $4,803 | that day's lowest five-minute price | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/03_two_defects/bad_print/five_minute_session_range |
| `bad_high` | $4,870 | that day's highest five-minute price | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/03_two_defects/bad_print/five_minute_session_range |
| `bad_drop` | 6.7% | the fall the bad print implies, % | derived: (previous_close − one_second_open) / previous_close |
| `bad_day` | 2026-04-14 | date of the bad print | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p833/p833_atlas.json#/03_two_defects/bad_print/below_session_low_bp |
