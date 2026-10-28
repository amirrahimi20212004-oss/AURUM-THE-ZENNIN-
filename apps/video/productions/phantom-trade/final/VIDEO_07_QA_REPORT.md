# Aurum Research 07: Our Worst Trade Never Happened — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_07_PHANTOM_TRADE.mp4`, 2160x3840, 1915 frames, raw-frame digest `be757bb168c982aa…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 114,031 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.96-1.22/255; above-Nyquist detail 14.1-21.1x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 63.83 s (timeline 63.84 s, 1915 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 1915 vs 1915 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 0.25 s (from 9.50 s); freezedetect, whole-frame: none |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.5 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -16.0 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.39 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 19 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 12 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the joined price line and the drawn layouts are labelled illustrations throughout | PASS |  |
| 12. evidence.json reproduces from P911 and P912 at the pinned commit | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 1.17% of 489,726 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 1 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **One trade, told in full.** The other 545 trades that crossed copied minutes are counted, not each examined; P912 reports their total separately and the video does not use it.
- **The price line joins recorded prices with straight lines.** P912 records the open, the close of the first minute, the close at 09:34, the copied minutes and the 09:41 bar; the path between them is not drawn from data, and the screen says so. The entry marker's minute within the copied stretch is illustrative.
- **The loss in dollars assumes a $1,000 risk per trade** (the series' convention), from the R figure.
- **The dot layout and the long background line in the lesson are illustrations**, labelled on screen.
- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs network access to huggingface.co.
- **Duration is 63.8 s**, inside the series' 60–90 s.
