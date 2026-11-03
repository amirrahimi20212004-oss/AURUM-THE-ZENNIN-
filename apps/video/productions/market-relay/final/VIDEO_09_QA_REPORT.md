# Aurum Research 09: How Does the Market Actually Work? — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_09_HOW_MARKETS_WORK.mp4`, 2160x3840, 2140 frames, raw-frame digest `8e56fa4900f2cd94…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 113,865 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 1.05-1.35/255; above-Nyquist detail 16.6-20.9x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 71.33 s (timeline 71.32 s, 2140 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2140 vs 2140 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 0.25 s (from 39.50 s); freezedetect, whole-frame: none |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.9 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag -0.15 s, r=0.38 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 21 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 15 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the drawings of ideas are labelled illustrations throughout | PASS |  |
| 12. evidence.json reproduces from M90 at the pinned commit | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 2.02% of 785,341 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 2 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **One instrument, four months.** Gold quotes from one data source, May-August 2026. Other markets and years may behave differently; M90 itself notes it has no year-over-year view for gold.
- **The 'BOTH' stage is M90's London/New York overlap label.** 219,583 quotes outside all sessions are not shown.
- **'Can jump to $2.75' is the 95th percentile**; the stressed regime sat near $2.70-$3.00. 'New York had the most nervous moments' is read from the session 90th percentiles ($2.10 vs London 77¢).
- **Dealer quotes, not fills.** The spread is what was quoted; what a trader actually pays can differ.
- **The price tags, relay track and tag field are drawings**, labelled on screen.
- **The voice is synthetic** (Kokoro-82M, voice bm_daniel, Apache-2.0, run locally; each line spoken on its own, punctuation-paced rests between lines). Caption words light by letter count, not measured word times. 
- **Duration is 71.3 s**, inside the series' 60–90 s.
