# Aurum Research 04: Is the Market a Scam? — QA report

**ALL PASS.** Final: `final/AURUM_RESEARCH_04_IS_THE_MARKET_A_SCAM.mp4`, 2160x3840, 2687 frames, raw-frame digest `34c478f83f968058…`, series master profile (H.264 High 5.1, CRF 6, veryslow, BT.709).

| check | result | detail |
|---|---|---|
| 1. native Ultra HD 4K: 2160x3840, 9:16 | PASS | 2160x3840, H.264 level 51, 9,851 kb/s |
| 1b. drawn at 4K, not upscaled: matches the 1080 drawing when reduced, with detail an upscale cannot have | PASS | reduced-to-1080 mean abs diff 0.63-0.92/255; above-Nyquist detail 15.9-22.7x a Lanczos upscale (8 frames) |
| 2. frame rate 30 fps | PASS | 30/1 |
| 3. duration matches the narration timeline, within 60-90 s | PASS | 89.57 s (timeline 89.56 s, 2687 frames) |
|    H.264 High yuv420p, AAC 48 kHz stereo | PASS | h264 High yuv420p; aac 48000 Hz 2 ch |
|    frame count | PASS | 2687 vs 2687 |
| 4. no black frames | PASS | [] |
| 5. no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | longest stretch with no visible change 1.75 s (from 53.25 s); freezedetect, whole-frame: [('38.4333', '3.13333'), ('51.4', '3.63333'), ('65.1667', '2.5')] |
| 6. no clipping: true peak at most -1.0 dBTP | PASS | -1.9 dBTP |
| 16. integrated loudness -16 LUFS (±1), episode 01's target | PASS | -15.9 LUFS |
| 9. narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.31 |
| 10a. captions and narration contain no typed figures (every figure is a template) | PASS |  |
| 10b. each caption speaks the same figures it shows | PASS | 31 lines |
| 10c. each caption is on screen, word for word, while its line is spoken | PASS | 22 lines |
| 10d. captions never exceed two lines | PASS |  |
| 7. all text inside the platform-safe area | PASS |  |
| 8. every number held on screen is an evidence claim (or an axis label) | PASS | 21 distinct figures checked |
| 13. no unsupported profitability claim on screen or in narration (negated only) | PASS |  |
| 14. Aurum branding: header on every frame, Aurum end card | PASS | header and end card present |
| 17-18. no creator watermark, handle, platform or promotion | PASS |  |
| 11. the quote ladder is labelled an illustration throughout | PASS |  |
| 12. evidence.json reproduces from M90 and P833 at the pinned commit | PASS |  |
| 15a. same header geometry as episode 01 (AURUM at the identical position and size) | PASS | ep01 (52.0, 118.67, 95.6, 124.0) / ep02 (52.0, 118.67, 95.6, 124.0) |
| 15b. colours on screen are the series palette (no more off-palette pixels than episode 01) | PASS | 2.45% of 279,368 saturated pixels off the palette's blend lines; episode 01 4.05% |
| 15c. scenes are built from episode 01's modules (fonts, captions, chart, compositor, sound) | PASS |  |
| 15d. colours display as designed on a BT.709 player (solid palette pixels) | PASS | #46E65B median off by 2 (40 solid samples); #E45858 median off by 2 (40 solid samples); #F5F7F8 median off by 2 (40 solid samples) |
|    every scene animates | PASS |  |
|    no blank scenes | PASS |  |

## Remaining limitations

- **One market, one window.** The spread figures are gold (XAU/USD) dealer quotes from one data source over 2.6 months (May–August 2026). Other markets, brokers and years were not measured here; the June wide-spread episode is a fact about that month, and its cause is not established.
- **One strategy's exits.** The 347 stop exits are the afternoon exits of one strategy (P831–P834's opening-range panel) across several instruments. 'Five in eight filled exactly at the stop' is their measured share; it is not a claim about every broker or every stop.
- **'No sign of rigging' is the absence of evidence in these measurements**, not proof that no market maker ever behaves badly. The video says 'in our data'. No firm is named.
- **The dot grid shows the measured share, not the exits in time order**, and the quote ladder is an illustration; both say so on screen.
- **The voice is synthetic** (festival HTS) with punctuation-paced rests; a natural neural voice needs network access to huggingface.co.
- **Duration is 89.6 s**, inside the series' 60–90 s.
