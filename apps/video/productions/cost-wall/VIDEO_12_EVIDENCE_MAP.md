# Aurum Research 12 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `years` | 19 | years of QQQ data in the stability test | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p810/00-durability.md#L8<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p810/durability.json#/time_stability/gross/annual |
| `year_span` | 2008–2026 | the years | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p810/durability.json#/time_stability/gross/annual |
| `mkts_pos` | 14 | markets where the rule's average trade is positive (gross) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p810/durability.json#/instruments/positive |
| `mkts` | 15 | markets tested | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p810/durability.json#/instruments/count |
| `tol_all_bp` | 0.89 bps | friction the rule survives, all trades (break-even round trip, bp) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L550 |
| `tol_all_c` | 0.9¢ | the same, in cents per $100 (1 bp of $100 is 1 cent) | derived: tol_all_bp, as cents per $100 |
| `tol_gap_bp` | 1.87 bps | friction it survives on mornings after a large overnight gap (bp) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L551 |
| `tol_gap_c` | 1.9¢ | the same, in cents per $100 (1 bp of $100 is 1 cent) | derived: tol_gap_bp, as cents per $100 |
| `cost_bp` | 3 bps | a realistic retail round trip (bp), as measured by P810 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L60 |
| `cost_c` | 3¢ | the same, in cents per $100 (1 bp of $100 is 1 cent) | derived: cost_bp, as cents per $100 |
| `missing_c` | 1.1¢ | the gap between what it survives (gap mornings) and what trading costs, cents per $100 | derived: cost_bp - tol_gap_bp |
| `usd_100` | $100 | the $100 that cents are quoted against | derived: unit: 1 bp of $100 is 1 cent |
| `gap_years` | 16 of 18 | years the gap condition is positive | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L404 |
| `wf_years` | 13 of 14 | walk-forward years positive (re-derived each year from the past) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L404 |
| `wf_n` | 14 | walk-forward years | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L404 |
| `features` | 80 | features tested in P812 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L47 |
| `trades` | 58,459 | trades in P812 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p812/00-atlas.md#L15 |
