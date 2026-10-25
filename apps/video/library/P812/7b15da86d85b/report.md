# Render report — P812 / 7b15da86d85b

**Result: PASSED QA — placed in the review queue.**

- Experiment: **P812 — Edge Concentration Atlas v1**
- Variant: `short` · duration **38.7 s** · 1160 frames at 30 fps
- Execution kind shown on screen: `simulated_execution` — "BACKTEST · SIMULATED FILLS ON HISTORICAL DATA · NOT LIVE TRADING"
- Narration: `espeak-ng` en-us
- Audio: music and effects synthesised by aurum_video.audio; no third-party audio
- Engine `0.1.0`, template `aurum-dark-v1`
- Raw frame stream SHA-256: `42aeedc09da668ad05804b0d4c8ee3816202b2b8eb0ec6fe6e6d1aa07cafbc8b` (a re-render must reproduce it)

## Files

| file | what it is |
|---|---|
| `video.mp4` | 1080×1920, 30 fps, H.264 yuv420p, AAC 48 kHz |
| `thumbnail.png` | cover image, built from the same claims |
| `subtitles.srt` | subtitles, identical to the burned-in captions |
| `caption.txt` | platform caption |
| `manifest.json` | provenance: every claim, its source file, commit, pointer and hash |
| `storyboard.json` | scene timings and word-level cue timings |
| `contact_sheet.png` | one decoded frame per scene, from the MP4 itself |

## Evidence

Pinned commit `616844d3c6af55da4f2694244aff0c1f3c44b180` on `claude/eager-tesla-90orqs`; branch tip at render time `db00d8cc47cb192cf2f742b93d3718bfaebe4394`. Evidence files changed since the pin: none.

| file | SHA-256 |
|---|---|
| `apps/core/scripts/research/p804/rules.py` | `6ae4fcbc8659c7eb8c2cb04f39208f90cdc379ef43b735b2a4c3436c3e0c7ab5` |
| `docs/evidence/p812/00-atlas.md` | `d4ff10309aa80fc3496ff0152f7d8ab1cfce3efb9e1682bd5aad14803ecfbc6c` |
| `docs/evidence/p812/atlas.json` | `4fb65867157f9e158c00d8259ff777c7c37236a3f166f949ceca0ec376551b12` |

## Storyboard

Hook: `time_exit_engine` · twist: `costs_decide`.

- finding time_exit_engine: surprise 0.9 x weight[descriptive] = 0.90
- finding costs_decide: surprise 0.8 x weight[oos] = 0.80
- finding target_decay: surprise 0.6 x weight[oos] = 0.60
- finding gap_condition: surprise 0.5 x weight[oos] = 0.50
- finding false_discovery: surprise 0.7 x weight[refuted] = 0.00
- hook: time_exit_engine (highest score with a hook scene)
- twist: costs_decide (the finding that decides the verdict outranks a more entertaining one)

| # | role | component | start | dur | narration |
|---|---|---|---|---|---|
| 1 | hook | hook | 0.0 | 5.1 | This strategy aims for 10 times its risk. So what pays for its losses? |
| 2 | results | exit_counter | 5.1 | 7.0 | Only 2.6% ever reached the 10R target. |
| 3 | results | r_contribution | 12.1 | 7.0 | The time exit earns 0.55 R a trade. The target, just 0.26. |
| 4 | twist | cost_impact | 19.1 | 9.4 | Before costs, 0.061 R a trade. At a realistic 3 basis points, −0.143. |
| 5 | conclusion | verdict | 28.5 | 5.6 | Verdict: discovery only. No filter is recommended for deployment. |
| 6 | ending | outro | 34.1 | 4.6 | Got a trading idea? Send it. We'll test it. |

## Every value on screen

| claim | label | value | kind | source or derivation |
|---|---|---|---|---|
| `breakeven_all` | Break-even round trip, all trades | `0.8944819489286763` bps | simulated_execution | `e0 / (e0 - e1)  where e0=exp_all_0bps, e1=exp_all_1bps` |
| `breakeven_gap` | Break-even round trip, wide-gap half | `1.8702774991641593` bps | simulated_execution | `e0 / (e0 - e1)  where e0=exp_gap_0bps, e1=exp_gap_1bps` |
| `breakeven_holdout` | Break-even round trip, holdout | `0.5052537845057881` bps | simulated_execution | `e0 / (e0 - e1)  where e0=holdout_exp_0bps, e1=holdout_exp_1bps` |
| `close_n_all` | close exits, all | `13331`  | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/close/n` |
| `close_rpt_all` | close R per trade taken, all | `0.55028` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/close/r_per_trade_taken` |
| `close_share_all` | close share of trades, all | `0.228`  | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/close/share_of_trades` |
| `close_vs_target_ratio` | Time-exit R per trade over 10R-target R per trade | `2.141750671389094`  | simulated_execution | `c / t  where c=close_rpt_all, t=target_rpt_all` |
| `discovery_only` | Status | `Discovery only. No rule modification was made, no parameter was tuned,`  | methodology | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/00-atlas.md#L63` |
| `exp_all_0bps` | Expectancy, all trades, 0bps round trip | `0.06095` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/0bps/all/expectancy` |
| `exp_all_1bps` | Expectancy, all trades, 1bps round trip | `-0.00719` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/1bps/all/expectancy` |
| `exp_all_3bps` | Expectancy, all trades, 3bps round trip | `-0.14346` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/3bps/all/expectancy` |
| `exp_all_5bps` | Expectancy, all trades, 5bps round trip | `-0.27973` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/5bps/all/expectancy` |
| `exp_gap_0bps` | Expectancy, wide-gap half, 0bps | `0.11188` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/0bps/selected/expectancy` |
| `exp_gap_1bps` | Expectancy, wide-gap half, 1bps | `0.05206` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/1bps/selected/expectancy` |
| `exp_gap_3bps` | Expectancy, wide-gap half, 3bps | `-0.06759` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/3bps/selected/expectancy` |
| `exp_gap_5bps` | Expectancy, wide-gap half, 5bps | `-0.18723` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/phase7_9_gauntlet/gap_abs_pct_high_half/ladder/5bps/selected/expectancy` |
| `expectancy_gross_all` | Gross expectancy per trade, all trades | `0.06094869908824988` R | simulated_execution | `r / n  where r=total_r_all, n=n_trades` |
| `experiment_id` | Experiment | `P812`  | methodology | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/00-atlas.md#L1` |
| `holdout_exp_0bps` | Holdout expectancy, gross | `0.02837` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/quality_score/evaluation/holdout/baseline/0bps/expectancy` |
| `holdout_exp_1bps` | Holdout expectancy, 1 bp | `-0.02778` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/quality_score/evaluation/holdout/baseline/1bps/expectancy` |
| `n_trades` | Trades scored | `58459`  | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/population/trades` |
| `realistic_cost` | Realistic retail round trip (P810, cited by P812) | `3` bps | methodology | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/00-atlas.md#L60` |
| `rule_target_multiple` | Target as a multiple of risk | `10.0`  | methodology | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:apps/core/scripts/research/p804/rules.py#code:TARGET_MULTIPLE` |
| `stop_n_all` | stop exits, all | `43626`  | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/stop/n` |
| `stop_rpt_all` | stop R per trade taken, all | `-0.74627` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/stop/r_per_trade_taken` |
| `stop_share_all` | stop share of trades, all | `0.7463`  | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/stop/share_of_trades` |
| `target_n_all` | target exits, all | `1502`  | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/target/n` |
| `target_rpt_all` | target R per trade taken, all | `0.25693` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/target/r_per_trade_taken` |
| `target_share_all` | target share of trades, all | `0.0257`  | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/channels/target/share_of_trades` |
| `total_r_all` | Total gross R, all | `3563.0` R | simulated_execution | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/atlas.json#/payout_channels/all/total_r` |
| `verdict` | Verdict, quoted | `no filter is recommended for deployment`  | methodology | `git+amirrahimi20212004-oss/AURUM-THE-ZENNIN-@616844d3c6af55da4f2694244aff0c1f3c44b180:docs/evidence/p812/00-atlas.md#L64` |

## Quality assurance

| check | result | detail |
|---|---|---|
| every displayed claim re-read from git at the pinned commit | PASS | 31 claims |
| every scene's claims are in the manifest | PASS |  |
| cross-check: exit counts sum to trades (all) | PASS | 58459 vs 58459 |
| cross-check: channel R sums to total R (all) | PASS | 3562.8 vs 3563.0 |
| cross-check: exit counts sum to trades (discovery) | PASS | 23690 vs 23690 |
| cross-check: channel R sums to total R (discovery) | PASS | 2174.8 vs 2174.8 |
| cross-check: exit counts sum to trades (validation) | PASS | 17540 vs 17540 |
| cross-check: channel R sums to total R (validation) | PASS | 899.6 vs 899.5 |
| cross-check: exit counts sum to trades (holdout) | PASS | 17229 vs 17229 |
| cross-check: channel R sums to total R (holdout) | PASS | 488.7 vs 488.7 |
| cross-check: splits sum to the sample | PASS | 58459 vs 58459 |
| cross-check: holdout mean agrees across two atlas sections | PASS | 0.02836 vs 0.02837 |
| cross-check: gross expectancy agrees with the cost ladder | PASS | 0.06095 vs 0.06095 |
| cross-check: breakeven_gap matches the document | PASS | 1.8703 vs 1.87 |
| evidence unchanged since the pin | PASS | 616844d3c6af55da4f2694244aff0c1f3c44b180 |
| pinned commit is on a remote branch | PASS | remotes/origin/claude/eager-tesla-90orqs |
| guardrails: no hype, no live-trading language, no unsupported profit claim | PASS |  |
| narration matches a fresh build from evidence | PASS |  |
| verdict quoted, not paraphrased | PASS |  |
| no profitability claim without passed gates | PASS |  |
| no replay without timestamped candles and trades | PASS | P812 never committed per-trade rows. panel.py pickled them to a session scratchpad (p812-panel.pickle) from LSE bars cached alongside it; ne |
| no equity curve without a trade ledger | PASS |  |
| trade markers agree with candles | PASS | not applicable: no candle or trade data in this experiment |
| video is 1080x1920 | PASS | 1080x1920 |
| video is 30 fps | PASS | 30/1 |
| video is H.264 yuv420p | PASS | h264 yuv420p |
| audio is AAC 48 kHz | PASS |  |
| duration matches the storyboard | PASS | 38.67s vs 38.66s |
| audio runs the length of the video | PASS | audio 38.66s |
| no text outside the safe area on any frame | PASS | 0 frames |
| subtitles end before the video does | PASS |  |
| subtitle cues do not overlap | PASS | [] |
| each scene's subtitles stay inside that scene | PASS |  |
| narration lines up with its subtitles (audio cross-correlation) | PASS | best lag -0.10 s, correlation 0.46 |
| SRT has one block per cue | PASS | 16 blocks |
| no blank scenes in the decoded video | PASS |  |
| every scene animates | PASS |  |

## What this video cannot show, and why

- **trades**: P812 never committed per-trade rows. panel.py pickled them to a session scratchpad (p812-panel.pickle) from LSE bars cached alongside it; neither file is in the repository, and the LSE /vault endpoint that served the bars now returns HTTP 410 (checked 2026-10-25).
- **candles**: P812 never committed per-trade rows. panel.py pickled them to a session scratchpad (p812-panel.pickle) from LSE bars cached alongside it; neither file is in the repository, and the LSE /vault endpoint that served the bars now returns HTTP 410 (checked 2026-10-25).
- **equity_curve**: No per-trade sequence was committed, so no equity path can be drawn. An aggregate is not a curve and none is synthesised.
- **trade_timestamps**: P812 never committed per-trade rows. panel.py pickled them to a session scratchpad (p812-panel.pickle) from LSE bars cached alongside it; neither file is in the repository, and the LSE /vault endpoint that served the bars now returns HTTP 410 (checked 2026-10-25).
- **entry_exit_prices**: P812 never committed per-trade rows. panel.py pickled them to a session scratchpad (p812-panel.pickle) from LSE bars cached alongside it; neither file is in the repository, and the LSE /vault endpoint that served the bars now returns HTTP 410 (checked 2026-10-25).
- **stop_and_target_levels**: P812 never committed per-trade rows. panel.py pickled them to a session scratchpad (p812-panel.pickle) from LSE bars cached alongside it; neither file is in the repository, and the LSE /vault endpoint that served the bars now returns HTTP 410 (checked 2026-10-25).
- **win_rate**: P812 records exits by channel, not the sign of each time exit across the full sample; a win rate would have to be estimated, so it is not shown.
- **profit_factor**: Requires gross winning and gross losing R separately; P812 records time exits only as a net sum.
- **max_drawdown**: P812 reports drawdown only for quality-score slices, not for the unfiltered rule.

## Notes

- Reference figures supplied with the brief (76.3% stop, 20.5% time, 3.2% target) are P812's discovery split (2008-2016, 23,690 trades), not the 58,459-trade sample they were paired with. This video uses the full sample throughout and states the denominator on screen.

## Render settings

Supersample ×2, 3 worker processes. Timings (s): evidence 0.92, story_and_narration 0.53, audio 1.33, render 55.79

```
ffmpeg -y -hide_banner -loglevel error -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i <package>/.work/mix.wav -c:v libx264 -preset medium -crf 18 -profile:v high -pix_fmt yuv420p -r 30 -threads 2 -movflags +faststart -c:a aac -b:a 192k -ar 48000 -shortest <package>/video.mp4
```

## Remaining limitations

- Narration, when present, is a local text-to-speech voice. It reads the same resolved text as the subtitles; it is not a human performance.
- Scene selection weights (`STRENGTH_WEIGHT`) and finding `surprise` scores are design choices, UNVALIDATED, recorded in the manifest so a reviewer can disagree with them.
- Axis tick labels and structural labels are drawn by components and are scales, not claims; every measured value on screen is a claim.
- The review queue is the only route out. Nothing in this engine publishes.
