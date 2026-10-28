# Aurum Research 07 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `defect_r` | −3.49R | P911's worst trade, base R | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0 |
| `defect_minutes` | 6 | forward-filled minutes in that session's path | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0 |
| `defect_date` | 2015-08-24 | date | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0 |
| `defect_inst` | US500 | instrument | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0 |
| `defect_risk` | 10.03 | stop distance that day, points | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/06-tail-risk-investigation.md#L14 |
| `date_text` | AUG 24, 2015 | the date, written out | derived: defect_date, formatted |
| `filled_px` | 1,836.25 | the copied (forward-filled) price, 09:35-09:40 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/06-tail-risk-investigation.md#L25 |
| `next_open` | 1,871.00 | the first real price after the hole, 09:41 open | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/06-tail-risk-investigation.md#L26 |
| `open_px` | 1,857.50 | the 09:30 open | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/06-tail-risk-investigation.md#L23 |
| `gap_pts` | 34.75 | jump from the copied price to the first real price, points | derived: next_open - filled_px |
| `gap_round` | 35 | the same, rounded | derived: round(gap_pts) |
| `loss_usd` | −$3,492 | the loss on a trade risking $1,000 | derived: defect_r × 1000 |
| `stake_usd` | $1,000 | illustrative risk per trade: 1R, the loss at the stop, as $1,000 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/sim.py#L19 |
| `path_trades` | 545 | other trades held across forward-filled minutes (2015-2022) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/06-tail-risk-investigation.md#L65 |
