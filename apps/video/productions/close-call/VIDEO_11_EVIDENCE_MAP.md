# Aurum Research 11 — evidence map

Every figure the episode shows or speaks, with its source at `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. `scripts/evidence.py --check` re-reads them all (QA check 12). Tables are matched by row content, JSON by pointer.

| claim | shown | what | source / derivation |
|---|---|---|---|
| `log_families` | 27 | strategy families in Aurum's research log | 06ab549899f6432fb4a6a5fa012f9ef6913f9455:docs/evidence/aree/inventory.json#/rows |
| `open_lead` | STILL OPEN | the one inventory row marked as the open intraday lead | 06ab549899f6432fb4a6a5fa012f9ef6913f9455:docs/evidence/aree/inventory.json#/rows/13/warrants_more |
| `open_lead_status` | INCONCLUSIVE | status of OPEN_DRIFT (AUR-S14) | 06ab549899f6432fb4a6a5fa012f9ef6913f9455:docs/evidence/aree/inventory.json#/rows/13/status |
| `rule_window_min` | 5 | signal window, minutes from the open | db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/rules.py#L78 |
| `rule_open_12h` | 9:30 | opening time, 12-hour clock | derived: rule_open without the leading zero |
| `rule_exit_12h` | 3:55 | time exit, 12-hour clock | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p911/03-preregistration.md#L49<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/rules.py#L74 |
| `p808_sessions` | 4,000 | P808 sessions | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p808/path-mechanism.json#/persistence/signal_direction_at_close/n |
| `p808_close_bp` | +5.3 | P808 mean drift to the close, opening direction | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p808/path-mechanism.json#/persistence/signal_direction_at_close/mean |
| `drift_cents` | 5¢ | P808 mean move by the close, in cents per $100 | derived: p808_close_bp, since 1 bp of $100 is 1 cent; rounded to a cent |
| `usd_100` | $100 | the $100 that cents are quoted against | derived: unit: a basis point is 1/100 of a percent, so 1 bp of $100 is 1 cent |
| `stake_usd` | $1,000 | illustrative risk per trade: 1R, the loss at the stop, as $1,000 | db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/sim.py#L19 |
| `usd_gross` | $69 | disc+val 2015-22, gross, per trade risking $1,000 | derived: dv_gross × stake_usd |
| `usd_base` | $46 | disc+val, base costs, per trade risking $1,000 | derived: dv_base × stake_usd |
| `usd_cons` | $21 | disc+val, conservative costs, per trade risking $1,000 | derived: dv_cons × stake_usd |
| `rand_draws` | 1,000 | random-direction draws | db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/run.py#code:RAND_DRAWS |
| `rand_ge` | 8 | random draws at least as good as the real directions | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/p<br>db00d8cc47cb192cf2f742b93d3718bfaebe4394:apps/core/scripts/research/p911/run.py#code:RAND_DRAWS |
| `rand_obs` | +0.046R | random-direction obs | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/obs |
| `rand_p` | 0.009 | random-direction p | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/p |
| `top1_n` | 29 | trades in the top 1% | derived: n // 100 (stats.describe) |
| `top1_pct` | 1% | top share removed | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/describe_base/mean_ex_top1pct |
| `usd_ex_top1` | −$2.50 | disc+val mean without the top 1% of trades, per trade risking $1,000 | derived: ex_top1 × stake_usd |
| `ex_top1` | −0.0025R | disc+val mean without the top 1% of trades | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/describe_base/mean_ex_top1pct |
| `dv_n` | 2,973 | disc+val trades | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/base/n |
| `holm_disc` | 0.11 | Holm-adjusted p, discovery | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/holm/discovery/H1_OPEN_DRIFT |
| `holm_val` | 0.72 | Holm-adjusted p, validation | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/holm/validation/H1_OPEN_DRIFT |
| `alpha` | 0.05 | preregistered alpha (one-sided) | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p911/03-preregistration.md#L140 |
| `years_needed` | 15 | years of data for 80% power at the repaired estimate | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/07-evidence-gate-and-next-step.md#L52 |
| `first_year` | 2015 | first year traded | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_dv |
| `ho_last_year` | 2026 | last holdout year | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_holdout |
| `ftmo_sessions` | 0 | FTMO opening-cost sessions recorded | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/cost_results.json#/recorded |
| `ftmo_decision` | INSUFFICIENT DATA | cost experiment decision | db00d8cc47cb192cf2f742b93d3718bfaebe4394:docs/evidence/p912/cost_results.json#/decision |
