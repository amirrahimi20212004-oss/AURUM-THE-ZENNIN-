# Aurum Research 03: The Seatbelt — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_03_SEATBELT.mp4`, 2160x3840, 2682 frames, raw-frame digest `0ca875fdf618ce38…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 9,220 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.65-1.03/255; above-Nyquist detail 16.0-22.3x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 89.40 s (timeline 89.42 s, 2682 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2682 vs 2682 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 2.00 s (from 6.50 s); freezedetect, whole-frame: [('41.2333', '2.9'), ('45.6667', '3.26667')]; end-card hold ('85.7', '2.76667') |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -3.0 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.37 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 27 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 18 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the seatbelt's market line is labelled an illustration throughout | PASS |  |
| 12. evidence.json reproduces from BARAR-ZENIN at the pinned commit (findings table, milestone 001 cross-check) | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 0.40% of 573,894 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 2 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (10 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **The figures are a findings table, not raw results.** BARAR-ZENIN commits its scoreboard as markdown; no per-day equity curves are committed, so the worst-fall bars are drawn from the table's percentages and no real price path is shown. The seatbelt's market line is an illustration and says so on screen.
- **The coins in the crypto universe are not named** in the findings, so the video says 'crypto prices'.
- **The worst-fall result is for the random-guess portfolio with the seatbelt added** (the findings' setup), not for buy-and-hold with a seatbelt. The video says 'same portfolio'.
- **The score is the Sharpe ratio**, explained as 'what you earn for the bumps you sit through'; the statistics behind 'no edge' (Gate 2, edge versus null) stay in the evidence map.
- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs network access to huggingface.co.
- **Duration is 89.4 s**, inside the series' 60–90 s.
