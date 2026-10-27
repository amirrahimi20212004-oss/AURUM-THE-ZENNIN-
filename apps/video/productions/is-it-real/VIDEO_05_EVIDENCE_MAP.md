# Aurum Research 05 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `e2_log_families` | 27 | strategy families in Aurum's research log | 06ab549899f6432fb4a6a5fa012f9ef6913f9455:docs/evidence/aree/inventory.json#/rows |
| `e2_rand_draws` | 1,000 | random-direction draws | db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/run.py#code:RAND_DRAWS |
| `e2_rand_ge` | 8 | random draws at least as good as the real directions | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/p<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/run.py#code:RAND_DRAWS |
| `e2_top1_pct` | 1% | top share removed | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/describe_base/mean_ex_top1pct |
| `e2_top1_n` | 29 | trades in the top 1% | derived: n // 100 (stats.describe) |
| `e2_usd_base` | $46 | disc+val, base costs, per trade risking $1,000 | derived: dv_base × stake_usd |
| `e2_usd_ex_top1` | −$2.50 | disc+val mean without the top 1% of trades, per trade risking $1,000 | derived: ex_top1 × stake_usd |
| `e2_usd_ho` | $60 | holdout 2023-26, base, per trade risking $1,000 | derived: ho_base × stake_usd |
| `e2_years_needed` | 15 | years of data for 80% power at the repaired estimate | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/07-evidence-gate-and-next-step.md#L52 |
| `e2_stake_usd` | $1,000 | illustrative risk per trade: 1R, the loss at the stop, as $1,000 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/sim.py#L19 |
| `e2_rule_open_12h` | 9:30 | opening time, 12-hour clock | derived: rule_open without the leading zero |
| `e3_c_null_hi` | 0.57 | crypto Sharpe, random-walk (null), at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L22 |
| `e3_c_mom_hi` | 0.57 | crypto Sharpe, ts-momentum, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L24 |
| `e3_c_bh_hi` | 0.75 | crypto Sharpe, buy & hold, at 20 bp | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L25 |
| `e3_w1_s_none` | 0.53 | Sharpe without volatility targeting, 2019–2022 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56 |
| `e3_w1_s_vt` | 0.57 | Sharpe with volatility targeting (EWMA), 2019–2022 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56 |
| `e3_w2_s_none` | 0.49 | Sharpe without volatility targeting, 2022–2026 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57 |
| `e3_w2_s_vt` | 0.36 | Sharpe with volatility targeting (EWMA), 2022–2026 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57 |
| `e3_w1_years` | 2019–2022 | window 1 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L56<br>e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L51 |
| `e3_w2_years` | 2022–2026 | window 2 | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L57<br>e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L51 |
| `e4_assumed` | 25¢ | the spread Aurum's cost model had assumed | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/README.md#L29 |
| `e4_med` | 60¢ | median spread, whole sample | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/m90/section-b-spread-distributions.md#L11 |
| `e4_ratio` | 2.4× | measured median over the assumed spread | derived: med / assumed |
| `e2_rand_beat` | 992 | random-direction versions the real directions beat | derived: rand_draws - rand_ge |
| `bugs` | 8 | bugs in BARAR-ZENIN's table of bugs found by real data | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L97-L106 |
| `bug_pct` | +245% | the return a margin-equity bug produced on a drift-free synthetic series | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L103 |
| `bugs_silent` | NO ERROR MESSAGES | none of the bugs raised an error | e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b:research-notes/findings.md#L108 |
