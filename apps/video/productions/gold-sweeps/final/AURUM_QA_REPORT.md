# AURUM gold sweeps: QA report

**Result: all checks passed.**

## What this is

An Aurum production that rebuilds the visual language, pacing and narrative structure of QuantLab's gold PDH/PDL sweep video from scratch. Every graphic was drawn programmatically; no reference footage, audio or watermark is used in the final video. The research and its figures are QuantLab's and are credited as such and marked as not independently verified by Aurum.

**Format:** the final is native Ultra HD 4K, 2160x3840, drawn at 4K (never upscaled), encoded with the series master profile: H.264 High CRF 6, veryslow, aq-mode 3, BT.709 matrix and tags, AAC 320 kb/s. It was re-rendered from the same frames as the first 1080p delivery; that delivery's RGB-to-YUV conversion used BT.601 under a BT.709 tag, which dulled Aurum green on BT.709 players. Fixed in the series encoder (see ../AURUM_VIDEO_STYLE_BIBLE.md, section 9).

## Checks (measured on the decoded final file)

| check | result | detail |
|---|---|---|
| native Ultra HD 4K: 2160x3840 (9:16) | PASS | 2160x3840, 10,171 kb/s |
| 30 fps, matching the reference | PASS | 30/1 |
| H.264 High, yuv420p | PASS | h264 High yuv420p |
| AAC 48 kHz stereo | PASS | aac 48000 Hz 2 ch |
| duration matches the timeline | PASS | 66.60 s vs 66.61 s |
| frame count | PASS | 1998 frames |
| no black frames | PASS | [] |
| no frozen stretch longer than 2.5 s (the end card's designed hold excepted) | PASS | []; end-card hold ('62.4333', '3.13333') |
| integrated loudness -16 LUFS (±1) | PASS | -16.0 LUFS |
| true peak at most -1.0 dBTP (no clipping) | PASS | -2.9 dBTP |
| narration aligned with captions (cross-correlation) | PASS | lag +0.00 s, r=0.41 |
| every held on-screen number is a reference figure | PASS | 26 distinct figures checked |
| all text inside the platform-safe area | PASS |  |
| no creator name, handle, platform or promotion in the picture | PASS |  |
| promotional narration removed (reference captions 9 and 32) | PASS |  |
| research credited to QuantLab and marked unverified | PASS |  |
| every scene animates | PASS |  |
| no blank scenes | PASS |  |

Loudness -16.0 LUFS integrated, true peak -2.9 dBTP. Narration/caption alignment: best lag +0.00 s, r = 0.41.

Figures held on screen (each matched against the reference's figures): `0%`, `01`, `02`, `03`, `04`, `05`, `06`, `1,351`, `1,694`, `100%`, `15`, `2019`, `2026`, `49`, `49–51%`, `50%`, `51`, `745`, `85`, `85%`, `862`, `92.1`, `92.1%`, `−0.052R`, `−0.069R`, `−0.078R`.

## Timeline: reference to final

Removed reference spans (promotion and platform card): 17.20–20.30 s; 61.00–67.87 s.

| cue | reference caption | ref start (s) | final start (s) | offset (s) | final frames | caption |
|---|---|---|---|---|---|---|
| c01 | 1 | 0.333 | 0.333 | +0.00 | 10–94 | It might be the most convincing setup in gold trading, |
| c02 | 2 | 2.667 | 3.269 | +0.60 | 98–140 | and it may not have an edge at all. |
| c03 | 3 | 4.533 | 5.135 | +0.60 | 154–220 | When gold sweeps yesterday's high or low, |
| c04 | 4 | 7.067 | 7.669 | +0.60 | 230–297 | 92.1 percent of those sweeps |
| c05 | 5 | 9.133 | 10.023 | +0.89 | 301–346 | end up back inside the range. |
| c06 | 6 | 11.433 | 12.323 | +0.89 | 370–412 | And at least one side is swept |
| c07 | 7 | 13.267 | 14.157 | +0.89 | 425–486 | on 85 percent of trading days. |
| c08 | 8 | 15.1 | 16.314 | +1.21 | 489–530 | That looks like a serious edge. |
| c10 | 10 | 20.6 | 18.714 | -1.89 | 561–602 | QuantLab put it to the test |
| c11 | 11 | 22.3 | 20.414 | -1.89 | 612–703 | across 1,694 trading days of gold. |
| c12 | 12 | 24.9 | 23.566 | -1.33 | 707–738 | First, the reversal |
| c13 | 13 | 26.367 | 25.033 | -1.33 | 751–816 | once price reclaimed yesterday's range. |
| c14 | 14 | 28.867 | 27.533 | -1.33 | 826–849 | Then, the breakout. |
| c15 | 15 | 29.967 | 28.633 | -1.33 | 859–943 | And finally, the reversal with extra confirmation. |
| c16 | 16 | 32.8 | 31.564 | -1.24 | 947–963 | The result? |
| c17 | 17 | 33.667 | 32.431 | -1.24 | 973–1002 | After the reclaim, |
| c18 | 18 | 34.6 | 33.532 | -1.07 | 1006–1053 | the next move was a coin flip. |
| c19 | 19 | 36.833 | 35.765 | -1.07 | 1073–1127 | 49 to 51 percent. |
| c20 | 20 | 38.933 | 37.865 | -1.07 | 1136–1163 | And after costs, |
| c21 | 21 | 40.1 | 39.032 | -1.07 | 1171–1247 | all three strategies had negative expectancy. |
| c22 | 22 | 42.5 | 41.697 | -0.80 | 1251–1300 | Then they asked a sharper question. |
| c23 | 23 | 44.4 | 43.597 | -0.80 | 1308–1386 | Are yesterday's highs and lows actually special? |
| c24 | 24 | 47.033 | 46.306 | -0.73 | 1389–1461 | They compared them with similar levels on gold, |
| c25 | 25 | 49.533 | 48.821 | -0.71 | 1465–1508 | and none of the strategies showed |
| c26 | 26 | 51.167 | 50.455 | -0.71 | 1514–1590 | a significant advantage over the control group. |
| c27 | 27 | 53.367 | 53.13 | -0.24 | 1594–1612 | So yes, |
| c28 | 28 | 54.233 | 53.996 | -0.24 | 1620–1688 | gold does return inside yesterday's range |
| c29 | 29 | 56.333 | 56.4 | +0.07 | 1692–1730 | surprisingly often. |
| c30 | 30 | 57.7 | 57.798 | +0.10 | 1734–1768 | But a high reclaim rate |
| c31 | 31 | 58.767 | 59.037 | +0.27 | 1771–1852 | doesn't automatically mean a profitable strategy. |
| c33 | new | 61.0 | 62.246 |  | 1867–1965 | Research by QuantLab. Not independently verified by Aurum. |

## Differences from the reference that remain, and why

- **By design: not a 1:1 copy.** The reference is QuantLab's original work. Layout, pacing, motion and typography are matched; the wording of the hook and the headlines is Aurum's own, and every first-person line ('we tested', 'we compared') is reattributed to QuantLab so Aurum never claims the test. QuantLab is credited by name on screen and in the narration, and the figures are marked 'not independently verified by Aurum'.
- **Charts are illustrative.** The reference's underlying gold prices could not be recovered. Every chart is a seeded illustrative path driven through waypoints read off the reference frames, matched for candle spacing, body width, level positions and camera framing at measured key frames (0.8, 1.6, 2.4, 3.9, 4.4, 4.8, 5.6, 6.6, 8.0, 9.7, 10.9 s). Individual candles differ. A line on screen says the paths are illustrative.
- **Grid labels.** The reference labels its six example days with years (2019-2025). Because Aurum's paths are illustrative, they are labelled 'EX. 01-06' rather than implying real days. The thin vertical tick from each sweep ring is not reproduced.
- **Verdict wording.** 'EDGE? NO.' became 'EDGE? NOT FOUND.': the study found no significant advantage over a control, which is an absence of evidence rather than proof of none.
- **Narration.** New narration, clearly identified: festival with the CMU ARCTIC 'slt' HTS voice (EST/BSD licence, any purpose), at one uniform rate. It is intelligible but plainly synthetic and less natural than the reference's narrator. A human voice-over can be dropped into assets/audio/narration/human/<cue>.wav and the timeline re-times to it automatically. macOS 'say' was not used: Apple licenses its system voices for personal, non-commercial use.
- **Timing.** Each line starts at the reference's spacing unless the previous line is still being spoken. Offsets from the reference range from about -1.9 s (after the promotional cut) to +1.25 s (end card). The educational part runs about 61.3 s against 61.0 s in the reference; with the Aurum end card the video is about 66.6 s.
- **Sound.** Music and effects are original and synthesised to the measured profile (a low pad 12-18 dB under the voice, sparse whooshes on dissolves, three soft low impacts on key reveals). They are not the reference's audio.
- **Developing candles.** New candles grow from open to close over about 0.1 s. That is a design choice that suits illustrative data; the reference's candles appear almost whole.
- **Additions not in the reference.** An Aurum header in place of the creator's; a small attribution line near the bottom of the frame; an Aurum end card in place of the removed promotion and platform card.

## Visual inspection

Reference and reconstruction were compared side by side at corresponding timestamps through the timing map (`quality_control/AURUM_REFERENCE_COMPARISON.mp4`, `quality_control/AURUM_COMPARISON_CONTACT_SHEET.png`; both contain reference footage and are kept off the repository). The opening was iterated three times against measured frames before the remaining scenes were built.

Not claimed: a perfect 1:1 reconstruction. The comparison shows matching composition, hierarchy, timing and motion grammar, with the differences listed above.
