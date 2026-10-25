# Video 02 — research evidence map

Every figure the video shows or speaks, where it comes from, and where it appears. Generated from `project/evidence.json`, which `scripts/evidence.py` reads from git blobs at pinned commits (`aurum_video.sources.GitEvidence`: immutable input, no file handle on research, nothing uncommitted). `python scripts/evidence.py --check` re-extracts and requires byte-identical output; QA runs it.

| pin | branch | commit |
|---|---|---|
| eager | `claude/eager-tesla-90orqs` | `db00d8cc47cb192cf2f742b93d3718bfaebe4394` |
| aree | `claude/aurum-research-engine-yn3nnr` | `06ab549899f6432fb4a6a5fa012f9ef6913f9455` |

Fetch them with `git fetch origin claude/eager-tesla-90orqs claude/aurum-research-engine-yn3nnr`.

## Claims

Source URIs are `git+<repo>@<commit>:<path>#<pointer>`: a JSON pointer, `L<n>` (a quoted line, matched by content), or `code:<NAME>` (a literal, parsed without executing research code). A derived claim names its formula and inputs.

| claim | on screen | what it is | source | derivation | used in |
|---|---|---|---|---|---|
| `log_families` | 27 | strategy families in Aurum's research log | `docs/evidence/aree/inventory.json#/rows` | len(rows) | line c01, scenes_a.py |
| `open_lead` | STILL OPEN | the one inventory row marked as the open intraday lead | `docs/evidence/aree/inventory.json#/rows/13/warrants_more` |  | scenes_a.py |
| `open_lead_status` | INCONCLUSIVE | status of OPEN_DRIFT (AUR-S14) | `docs/evidence/aree/inventory.json#/rows/13/status` |  | not shown (support) |
| `rule_window_min` | 5 | signal window, minutes from the open | `apps/core/scripts/research/p911/rules.py#L78` |  | line c05, scenes_a.py |
| `rule_stop_mult` | 0.5 × D20 | stop distance as a multiple of D20 | `apps/core/scripts/research/p911/rules.py#L78` |  | not shown (support) |
| `rule_lookback` | 20 | sessions in D20, the average daily range | `apps/core/scripts/research/p911/rules.py#code:LOOKBACK` |  | scenes_a.py |
| `rule_open` | 09:30 | US session open, ET | `apps/core/scripts/research/p911/rules.py#L9` |  | not shown (support) |
| `rule_entry_time` | 09:35 | entry: market order at the open of bar w | `apps/core/scripts/research/p911/rules.py#L78`<br>`apps/core/scripts/research/p911/rules.py#L9` | 09:30 + w minutes | not shown (support) |
| `rule_exit_time` | 15:55 | time exit: open of bar len-5 | `docs/evidence/p911/03-preregistration.md#L49`<br>`apps/core/scripts/research/p911/rules.py#L74` | 09:30 + 390 min - 5 min | line c09 |
| `rule_exit_12h` | 3:55 | time exit, 12-hour clock | `docs/evidence/p911/03-preregistration.md#L49`<br>`apps/core/scripts/research/p911/rules.py#L74` | rule_exit_time - 12 h | line c09, scenes_a.py |
| `rule_entry_12h` | 9:35 | entry, 12-hour clock | `apps/core/scripts/research/p911/rules.py#L78`<br>`apps/core/scripts/research/p911/rules.py#L9` | rule_entry_time | scenes_a.py |
| `universe` | US500 · US100 | instruments, pooled | `docs/evidence/p911/03-preregistration.md#L38` |  | not shown (support) |
| `p808_sessions` | 4,000 | P808 sessions | `docs/evidence/p808/path-mechanism.json#/persistence/signal_direction_at_close/n` |  | line c11, scenes_a.py |
| `p808_close_bp` | +5.3 | P808 mean drift to the close, opening direction | `docs/evidence/p808/path-mechanism.json#/persistence/signal_direction_at_close/mean` |  | not shown (support) |
| `p808_t` | 2.99 | P808 t at the close | `docs/evidence/p808/path-mechanism.json#/persistence/signal_direction_at_close/t` |  | not shown (support) |
| `p808_years` | 2008–2026 | P808 window | `docs/evidence/p808/path-mechanism.json#/window` |  | compose.py, scenes_a.py |
| `p808_instrument` | QQQ | P808 instrument | `docs/evidence/p911/03-preregistration.md#L22` |  | compose.py, scenes_a.py |
| `p808_horizons` | 17 | P808 horizons | `docs/evidence/p808/path-mechanism.json#/persistence/profile` |  | not shown (support) |
| `p808_ci` | 95% | confidence level of P808's intervals (the field is ci95) | `docs/evidence/p808/path-mechanism.json#/persistence/profile/0/ci95` |  | not shown (support) |
| `p808_survive` | 12 | P808 horizons surviving Bonferroni | `docs/evidence/p808/path-mechanism.json#/persistence/profile` | count(survives) | not shown (support) |
| `cost_opt_rt` | 0.3 | optimistic round trip, bp | `apps/core/scripts/research/p911/sim.py#L47` |  | scenes_a.py |
| `cost_base_rt` | 1.0 | base round trip, bp | `apps/core/scripts/research/p911/sim.py#L48` |  | scenes_a.py |
| `cost_base_stop` | 0.5 | base stop slippage, bp | `apps/core/scripts/research/p911/sim.py#L48` |  | not shown (support) |
| `cost_cons_stop` | 1.0 | conservative stop slippage, bp | `apps/core/scripts/research/p911/sim.py#L51` |  | not shown (support) |
| `cost_cons_us500` | 1.9 | conservative round trip US500, bp | `apps/core/scripts/research/p911/sim.py#code:COST_CONS_BP` |  | scenes_a.py |
| `cost_cons_us100` | 2.6 | conservative round trip US100, bp | `apps/core/scripts/research/p911/sim.py#code:COST_CONS_BP` |  | scenes_a.py |
| `dv_gross` | +0.069R | disc+val 2015-22, gross | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/gross/mean` |  | not shown (support) |
| `dv_opt` | +0.064R | disc+val, optimistic costs | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/optimistic/mean` |  | not shown (support) |
| `dv_base` | +0.046R | disc+val, base costs | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/base/mean` |  | scenes_b.py |
| `dv_cons` | +0.021R | disc+val, conservative costs | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/conservative/mean` |  | not shown (support) |
| `dv_gross_t` | 2.68 | disc+val gross t (date-clustered) | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/gross/t` |  | not shown (support) |
| `dv_base_t` | 1.78 | disc+val base t (date-clustered) | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/base/t` |  | not shown (support) |
| `dv_cons_t` | 0.82 | disc+val conservative t | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/conservative/t` |  | not shown (support) |
| `dv_n` | 2,973 | disc+val trades | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/base/n` |  | scenes_a.py, scenes_b.py |
| `disc_base` | +0.063R | discovery 2015-19, base | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/discovery/base/mean` |  | not shown (support) |
| `val_base` | +0.027R | validation 2020-22, base | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/validation/base/mean` |  | not shown (support) |
| `ho_base` | +0.060R | holdout 2023-26, base | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/holdout/base/mean` |  | not shown (support) |
| `ho_gross` | +0.082R | holdout, gross | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/holdout/gross/mean` |  | not shown (support) |
| `ho_base_t` | 1.71 | holdout base t | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/holdout/base/t` |  | not shown (support) |
| `ho_n` | 1,554 | holdout trades | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/holdout/base/n` |  | not shown (support) |
| `n_trades` | 4,527 | repaired trades, all periods | — | dv_n + ho_n | scenes_b.py |
| `holm_disc` | 0.11 | Holm-adjusted p, discovery | `docs/evidence/p912/repair_results.json#/holm/discovery/H1_OPEN_DRIFT` |  | scenes_b.py |
| `holm_val` | 0.72 | Holm-adjusted p, validation | `docs/evidence/p912/repair_results.json#/holm/validation/H1_OPEN_DRIFT` |  | scenes_b.py |
| `alpha` | 0.05 | preregistered alpha (one-sided) | `docs/evidence/p911/03-preregistration.md#L140` |  | scenes_b.py |
| `rand_draws` | 1,000 | random-direction draws | `apps/core/scripts/research/p911/run.py#code:RAND_DRAWS` |  | line c20, scenes_b.py |
| `rand_p` | 0.009 | random-direction p | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/p` |  | not shown (support) |
| `rand_ge` | 8 | random draws at least as good as the real directions | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/p`<br>`apps/core/scripts/research/p911/run.py#code:RAND_DRAWS` | p = (ge + 1) / (draws + 1) | line c21, scenes_b.py |
| `rand_obs` | +0.046R | random-direction obs | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/obs` |  | not shown (support) |
| `rand_null_mean` | −0.004R | random-direction null_mean | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/null_mean` |  | not shown (support) |
| `rand_null_p95` | +0.028R | random-direction null_p95 | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/random_direction/null_p95` |  | not shown (support) |
| `ex_top1` | −0.0025R | disc+val mean without the top 1% of trades *-0.0025 at four places; P912 06 rounds it to -0.003* | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/describe_base/mean_ex_top1pct` |  | scenes_b.py |
| `top1_n` | 29 | trades in the top 1% | — | n // 100 (stats.describe) | line c23, scenes_b.py |
| `top1_pct` | 1% | top share removed | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/disc_val/describe_base/mean_ex_top1pct` |  | line c23, scenes_b.py |
| `share_2018` | 55% | 2018's share of the disc+val summed R | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/by_year_base` | mean_2018 * n_2018 / sum(mean_y * n_y), 2015-2022 | not shown (support) |
| `breakeven_bp` | 3.29 | break-even round trip (stop slippage = half), bp | `docs/evidence/p912/breakeven_repaired.json#/disc_val/breakeven_rt_bp_with_half_stop_slip` |  | scenes_a.py |
| `breakeven_bp1` | 3.3 | break-even, one decimal | `docs/evidence/p912/breakeven_repaired.json#/disc_val/breakeven_rt_bp_with_half_stop_slip` | round(breakeven_bp, 1) | not shown (support) |
| `ftmo_sessions` | 0 | FTMO opening-cost sessions recorded | `docs/evidence/p912/cost_results.json#/recorded` |  | not shown (support) |
| `ftmo_decision` | INSUFFICIENT DATA | cost experiment decision | `docs/evidence/p912/cost_results.json#/decision` |  | not shown (support) |
| `max_dd` | 43.4R | max drawdown, disc+val daily path | `docs/evidence/p912/tail_risk.json#/repaired_disc_val/max_drawdown_R_daily_path` |  | not shown (support) |
| `stop_share` | 38% | stop exits, disc+val | `docs/evidence/p912/tail_risk.json#/repaired_disc_val/stop_exit_share` |  | not shown (support) |
| `years_needed` | 15 | years of data for 80% power at the repaired estimate *P912: the repaired estimate is 'likely inflated by selection'* | `docs/evidence/p912/07-evidence-gate-and-next-step.md#L52` |  | line c26, scenes_b.py |
| `dates_needed` | 3,800 | trading dates for 80% power | `docs/evidence/p912/07-evidence-gate-and-next-step.md#L52` |  | scenes_b.py |
| `defect_r` | −3.49R | P911's worst trade, base R | `docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0` |  | not shown (support) |
| `defect_minutes` | 6 | forward-filled minutes in that session's path | `docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0` |  | not shown (support) |
| `defect_date` | 2015-08-24 | date | `docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0` |  | not shown (support) |
| `defect_inst` | US500 | instrument | `docs/evidence/p912/ffill_audit.json#/disc_val/worst_10/0` |  | not shown (support) |
| `defect_risk` | 10.03 | stop distance that day, points | `docs/evidence/p912/06-tail-risk-investigation.md#L14` |  | not shown (support) |
| `disc_years` | 2015–2019 | disc period | `docs/evidence/p911/03-preregistration.md#L56` |  | scenes_b.py |
| `val_years` | 2020–2022 | val period | `docs/evidence/p911/03-preregistration.md#L57` |  | scenes_b.py |
| `ho_years` | 2023–2026 | ho period | `docs/evidence/p911/03-preregistration.md#L58` |  | scenes_b.py |
| `dv_dates` | 1,922 | trading dates, 2015-2022 (repaired) | `docs/evidence/p912/tail_risk.json#/repaired_disc_val/n_dates` |  | scenes_b.py |
| `all_dates` | 2,727 | trading dates, all periods (repaired) | `docs/evidence/p912/tail_risk.json#/repaired_all/n_dates` |  | not shown (support) |
| `first_year` | 2015 | first year traded | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_dv` |  | scenes_a.py, scenes_b.py |
| `dv_last_year` | 2022 | last pre-holdout year | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_dv` |  | scenes_a.py, scenes_b.py |
| `ho_first_year` | 2023 | first holdout year | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_holdout` |  | scenes_b.py |
| `ho_last_year` | 2026 | last holdout year | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_holdout` |  | scenes_b.py |
| `stake_usd` | $1,000 | illustrative risk per trade: 1R, the loss at the stop, as $1,000 *a presentation unit chosen for the video, not a recommendation; results scale with it* | `apps/core/scripts/research/p911/sim.py#L19` |  | line c08, scenes_a.py, scenes_b.py |
| `usd_gross` | $69 | disc+val 2015-22, gross, per trade risking $1,000 | — | dv_gross × stake_usd | line c13, scenes_a.py |
| `usd_opt` | $64 | disc+val, optimistic costs, per trade risking $1,000 | — | dv_opt × stake_usd | not shown (support) |
| `usd_base` | $46 | disc+val, base costs, per trade risking $1,000 | — | dv_base × stake_usd | line c14, scenes_b.py |
| `usd_cons` | $21 | disc+val, conservative costs, per trade risking $1,000 | — | dv_cons × stake_usd | not shown (support) |
| `usd_disc` | $63 | discovery 2015-19, base, per trade risking $1,000 | — | disc_base × stake_usd | not shown (support) |
| `usd_val` | $27 | validation 2020-22, base, per trade risking $1,000 | — | val_base × stake_usd | not shown (support) |
| `usd_ho` | $60 | holdout 2023-26, base, per trade risking $1,000 | — | ho_base × stake_usd | line c17, scenes_b.py |
| `usd_ex_top1` | −$2.50 | disc+val mean without the top 1% of trades, per trade risking $1,000 | — | ex_top1 × stake_usd | scenes_b.py |
| `usd_100` | $100 | the $100 that cents are quoted against | — | unit: a basis point is 1/100 of a percent, so 1 bp of $100 is 1 cent | scenes_a.py |
| `drift_cents` | 5¢ | P808 mean move by the close, in cents per $100 | — | p808_close_bp, since 1 bp of $100 is 1 cent; rounded to a cent | line c12, scenes_a.py |
| `be_cents` | 3.3¢ | break-even round-trip cost, in cents per $100 traded | — | breakeven_bp, since 1 bp of $100 is 1 cent | line c15, scenes_a.py |
| `rule_open_12h` | 9:30 | opening time, 12-hour clock | — | rule_open without the leading zero | line c04, scenes_a.py |

## Datasets drawn as charts

| dataset | rows | source | chart |
|---|---|---|---|
| `inventory_rows` | 27 | `inventory.json /rows` | scene 1: the 27 tiles and their recorded statuses |
| `p808_profile` | 17 | `docs/evidence/p808/path-mechanism.json#/persistence/profile` | scene 3: the drift line, its 95% band, green nodes where Bonferroni passes |
| `by_year_base` | 12 | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/by_year_base` | support: 2018's share |
| `stop_slip_sensitivity` | 6 | `docs/evidence/p912/tail_risk.json#/extra_stop_slippage_sensitivity` | support (not shown) |
| `defect_bars` | 4 | `docs/evidence/aree/inventory.json#/rows` | support: the 2015-08-24 forward-fill trace (cut from the script for time; see below) |
| `trades_dv` | 2973 | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_dv` | scene 5 (curve, 2015–2022), scene 6 (sorted trades, top 1%) |
| `trades_holdout` | 1554 | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_holdout` | scene 5 (curve, held-out years) |
| `random_null` | 1000 | `docs/evidence/p912/repair_results.json#/hypotheses/H1_OPEN_DRIFT/trades_dv` | scene 6: the 1,000-draw histogram; recomputed with P911's own seed and order, reproduces p exactly |

## What is illustrative, what is genuine

| on screen | kind | why |
|---|---|---|
| scene 2, the 1-minute session | **illustrative**, labelled on screen throughout | no price bars of any committed trade exist in the repository (P911's HistData tapes are not committed). The session is built to obey the frozen rule exactly; QA 11a checks signal, entry bar, stop distance and exit bar |
| scene 3, the drift line | genuine | P808 `persistence/profile`, 17 horizons with 95% intervals |
| scenes 3–4, bars | genuine | P912 repaired means under P911's cost scenarios |
| scene 4, the cost axis | genuine scenarios (**assumed costs**) | P911 `sim.py`; break-even from P912; the broker's cost is unmeasured and shown as a marker that never settles |
| scene 5, the curve | genuine **backtest** | every repaired trade, summed by date, base costs |
| scene 6, histogram and sorted trades | genuine | the random-direction null recomputed exactly; the 2,973 pre-holdout trades |
| scene 7, p bars and data bars | genuine | Holm-adjusted p from P912; dates from P912 tail_risk and the power table |
| background chart behind the verdict | decorative, episode 01's | motion design, not data (as in episode 01) |

## Discrepancies found while mapping, recorded rather than reconciled

1. **−0.0025R vs −0.003.** P912 `06` writes the repaired mean without the top 1% as −0.003; the JSON value is −0.002499. The video shows −0.0025R (four places), which is exact.
2. **P907's look-ahead anchor.** P907 summarises P833 as "+0.009 R t 1.31 before P834's +0.027–0.034 R look-ahead". Those are P834's 1- and 5-minute figures; P833's panel is the 30-minute rule, for which P834 measured −0.0021R. See `VIDEO_02_STRATEGY_SELECTION.md` §5.
3. **'Independent feed'.** P911 calls HistData independent; P912 found it moves 1.000-correlated with Dukascopy from 2019. Independent of P808's LSE feed, not of Dukascopy. The video says 'an earlier study', not 'an independent replication'.
4. **The holdout is not untouched.** P911 read it once; P912 re-read it to repair it; P808 studied the same calendar on QQQ. The video calls it 'the held-out years' (never used to set the rule), and the verdict lists new, untouched data as NOT YET.

## Considered and cut

- **The forward-fill defect** (P912 `06`): P911's worst trade, −3.49R on 2015-08-24 (US500), was 6 forward-filled minutes, not the market. A strong lesson about data quality; its two lines took the episode to 80 s, so it was cut. Its claims and the genuine bar trace stay in `evidence.json` for a later episode.
- **P833's +0.00946R** (the brief's starting candidate): verified, superseded by P834; it is the reason for the selection report, not a figure in the video.
