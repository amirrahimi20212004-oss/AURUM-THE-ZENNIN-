# Aurum Research 09 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `ticks` | 9,554,056 | usable XAU/USD quotes (ticks) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-a-quote-corpus-audit.md#L7 |
| `ticks_m` | 9.55 million | the same, in millions | derived: ticks / 1e6, two places |
| `ticks_short` | 9.5 million | the same, for the title | derived: ticks / 1e6, truncated to one place |
| `span` | MAY–AUG 2026 | quote window | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-a-quote-corpus-audit.md#L8 |
| `med` | 60¢ | median spread, whole sample | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L11 |
| `p95` | $2.75 | 95th-percentile spread, whole sample | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L15 |
| `may_p90` | 64¢ | 90th-percentile spread, 2026-05 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L32 |
| `jun_p90` | $2.87 | 90th-percentile spread, 2026-06 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L33 |
| `jul_p90` | 64¢ | 90th-percentile spread, 2026-07 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L34 |
| `aug_p90` | 71¢ | 90th-percentile spread, 2026-08 (the widest 1 quote in 10 starts here) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L35 |
| `asia_p90` | 86¢ | 90th-percentile spread, asia session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L49 |
| `london_p90` | 77¢ | 90th-percentile spread, london session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L50 |
| `ny_p90` | $2.10 | 90th-percentile spread, new_york session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L52 |
| `asia_n` | 3.4 million | quotes in the asia session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L49 |
| `asia_med` | 61¢ | median spread, asia session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L49 |
| `london_n` | 2 million | quotes in the london session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L50 |
| `london_med` | 60¢ | median spread, london session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L50 |
| `overlap_n` | 1.8 million | quotes in the london_ny_overlap session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L51 |
| `overlap_med` | 60¢ | median spread, london_ny_overlap session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L51 |
| `ny_n` | 2.1 million | quotes in the new_york session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L52 |
| `ny_med` | 60¢ | median spread, new_york session | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L52 |
