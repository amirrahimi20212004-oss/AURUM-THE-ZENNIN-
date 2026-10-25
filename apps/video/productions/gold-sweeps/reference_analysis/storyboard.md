# Reference storyboard

Measured from the reference file: 576×1024, 30 fps, 2,035 frames, 67.87 s, AAC stereo 44.1 kHz.
Caption timings are measured from the burned-in subtitles, frame by frame (`subtitle_segments.csv`); they track the speech envelope (see `audio_timeline.csv`).

The reference is QuantLab's (`QUANT_LAB.DE`, TikTok @thequantbuilder). These notes describe its craft so Aurum's own production can match the visual language; its footage is not reused.

## Removed (promotional)

- 17.20–20.30 s: caption 9 'Comment "GOLD" if you want to learn more about our trading algos.' and its on-screen box
- 61.00–63.80 s: caption 32 'Follow QuantLab for more data-driven trading tests.' and 'FOLLOW FOR MORE' card
- 63.80–67.87 s: TikTok platform end card

## Figures the reference states

| figure | meaning | on screen at (s) | spoken |
|---|---|---|---|
| 92.1% | PDH/PDL sweeps that returned inside the prior-day range | 8.3, 15.5, 33.3, 54.0 | yes |
| 15 minutes | median time to reclaim | 10.33 | no |
| 85% | trading days on which at least one side is swept | 14.0 | yes |
| 1,694 | trading days tested | — | yes |
| 1,351 / 862 / 745 trades | trades per model: reversal / breakout / confirmed reversal | 25.0, 29.0, 30.0 | no |
| 49–51% | directional outcome after the reclaim | 37.0, 56.5 | yes |
| −0.069R / −0.078R / −0.052R | net expectancy after costs: reversal / breakout / confirmed reversal | 40.0, 40.5, 41.0, 56.5 | no |
| XAUUSD M5, 2019–2026 | instrument, timeframe and window | 0.5 | no |
| no significant advantage over a matched control level | result of the control comparison | 51.0 | yes |

Counter values seen mid-animation (32.9%, 69.4%, 85.7%, 89.7%, 91.1%, 25%, 66%, 82%) are not findings.

## S01 — Wide setup  (0.00–4.20 s, frames 0–125)

**Narration**

- C01 0.333–2.433 s (f10–72): “This might be one of the most convincing trading setups”
- C02 2.667–3.867 s (f80–115): “that doesn't actually have an edge.”

| aspect | reading |
|---|---|
| background | near-black radial vignette, #08090e edges to #0f1019 centre; faint concentric rings |
| visible text | QUANT_LAB.DE (top left); XAUUSD · M5 (top right); 'LOOKS CONVINCING.' then 'BUT DOES IT HAVE AN EDGE?'; 'XAUUSD · M5 · 2019 — 2026'; 'PREVIOUS DAY HIGH / PDH'; 'PDL / PREVIOUS DAY LOW' |
| text style | headline Montserrat ExtraBold ~19 px caps white; labels Montserrat SemiBold ~6 px caps, tracking ~2 px, grey or blue |
| text coords | labels y=124 at x=52 and right edge x=524; headline top-left at (52,161), second line +22 px |
| chart | about 60 small candles, white hollow bullish and muted-red bearish; PDH line y~350, PDL line y~535, spanning x=52..524 |
| candles | start lower-left (~x=150,y=480), climb to just above PDH (~x=260), small sweep and chop, then fall to PDL by x~300, bounce |
| chart motion | candles appear left to right, one every ~2 frames, each fading in at full size; the series keeps advancing |
| levels | PDH (blue) drawn left to right from 0.33 s; PDL drawn from 1.33 s |
| annotations | PDH/PDL labels at the right end of each line |
| camera | static, wide |
| zoom | 1.0 |
| entrances | 0.33 labels and headline fade/rise in; 0.33 PDH line wipes in; 1.33 PDL line; 2.67 headline line 2 |
| exits | 3.9-4.3 headline fades; chart pushed out by the reframe |
| direction | left to right |
| speed | about 15 candles/s; lines wipe in ~0.5 s |
| transition out | camera reframe (push-in and pan) into S02 |
| sfx | low pad from 0.0; no hard effects |
| sync | caption 1 at 0.33 with headline; caption 2 'doesn't actually have an edge' with line 2 and the fall to PDL |

## S02 — Sweep close-up and reclaim  (4.20–11.30 s, frames 126–338)

**Narration**

- C03 4.533–6.667 s (f136–199): “Because when Gold sweeps yesterday's high or low,”
- C04 7.067–8.8 s (f212–263): “92.1 percent of those sweeps”
- C05 9.133–10.8 s (f274–323): “eventually return back inside the range.”

| aspect | reading |
|---|---|
| background | as S01 |
| visible text | 'PREVIOUS DAY HIGH'; 'PDL'; 'SWEEP'; hero counter to '92.1%'; 'RETURNED INSIDE THE RANGE'; 'RECLAIM'; 'MEDIAN RECLAIM' / '15 MINUTES'; 'BACK INSIDE YESTERDAY'S RANGE' |
| text style | hero stat Montserrat ExtraBold ~56 px white; secondary stat '15 MINUTES' ExtraBold ~16 px; labels SemiBold ~6 px tracked caps |
| text coords | hero stat top-left (52,150) cap height ~46 px; '15 MINUTES' right-aligned x=524,y=170; 'MEDIAN RECLAIM' above it |
| chart | about 40 larger candles in a steady staircase from bottom-left to PDH at y~372, overshoot to y~322 (sweep), then about 15 red candles falling to y~540 |
| candles | staircase up with small pullbacks; one long-wick sweep candle above PDH; reclaim candle closes back below PDH; a run of mostly red candles down and to the right |
| chart motion | candles build left to right while the camera holds; after the reclaim the chart continues down |
| levels | PDH (blue) at y~372 across the panel; PDL briefly visible at the bottom at the start |
| annotations | white ring above the sweep wick; 'SWEEP' label above the ring; thin blue diagonal from the sweep to the reclaim point; 'RECLAIM' label on PDH right side |
| camera | after the reframe, static mid-shot |
| zoom | about 2x relative to S01 (candles roughly twice as wide) |
| entrances | 5.67 ring; 6.00 'SWEEP'; 7.00-8.33 counter 0->92.1% (ease-out; samples 32.9, 69.4, 85.7, 91.1, 92.1); 8.67 sublabel; 9.33 reclaim line and label; 10.33 '15 MINUTES' block; ~10.4 bottom-right label |
| exits | 11.0-11.4 dissolve |
| direction | left to right, then down |
| speed | counter 1.3 s; labels fade 0.3 s |
| transition out | dissolve through dark into S03 |
| sfx | soft tick texture under the counter; low pad |
| sync | caption 3 'sweeps yesterday's high or low' while price reaches PDH; ring at 'sweeps'; counter starts with caption 4 '92.1 percent'; reclaim with caption 5 'return back inside the range' |

## S03 — Yearly grid  (11.30–20.40 s, frames 339–611)

**Narration**

- C06 11.433–12.867 s (f343–385): “And at least one side gets swept”
- C07 13.267–14.5 s (f398–434): “on 85 percent of trading days.”
- C08 15.1–16.867 s (f453–505): “That sounds like an incredible trading edge.”
- C09 17.5–19.9 s (f525–596): “Comment “GOLD” if you want to learn more about our trading algos.” — **promotional, removed**

| aspect | reading |
|---|---|
| background | as S01 |
| visible text | counter to '85%'; 'OF DAYS SWEPT AT LEAST ONE SIDE'; '92.1%' 'RETURNED TO THE RANGE'; per panel 'PDH SWEPT' or 'PDL SWEPT' and a year (2019, 2020, 2021, 2023, 2024, 2025); 'SOUNDS LIKE AN EDGE...'; promotional box 'COMMENT "GOLD"' (17.3-20.3) |
| text style | hero stat ExtraBold ~56 px; second stat ExtraBold ~32 px right of a thin divider; headline ExtraBold ~24 px |
| text coords | 85% at (52,150); divider x~240; 92.1% at (270,150); grid rows y~300-380 and y~430-510; headline at (52,545) |
| chart | 2x3 grid of mini day-charts with range lines top and bottom, tiny dense candles, a ring where one side is swept |
| candles | each mini chart is a full day of tiny candles inside the prior-day range with one excursion through PDH or PDL |
| chart motion | panels appear one at a time, each drawing its candles left to right |
| levels | two horizontal lines per panel |
| annotations | ring at the excursion; label under each panel |
| camera | static |
| zoom | 1.0 |
| entrances | 11.67, 12.00, 12.40, 13.00, 13.40, 14.00 panels; 13.0-14.0 counter 0->85%; 14.3 sublabel; 15.0 'SOUNDS LIKE AN EDGE...'; 15.5 divider and '92.1%' |
| exits | promotional box 17.3-20.3 (removed in the reconstruction); 20.3-20.6 dissolve |
| direction | left to right, row by row |
| speed | one panel per ~0.4 s |
| transition out | dissolve into S04 |
| sfx | low pad; light accent on the headline |
| sync | first panel with caption 6 'at least one side gets swept'; counter with caption 7 '85 percent'; headline with caption 8 'sounds like an incredible trading edge' |

## S04 — Trade it: three models  (20.40–33.00 s, frames 612–989)

**Narration**

- C10 20.6–21.933 s (f618–657): “So we tested it”
- C11 22.3–24.2 s (f669–725): “across 1,694 trading days on Gold.”
- C12 24.9–26.133 s (f747–783): “First, we tested the reversal”
- C13 26.367–28.133 s (f791–843): “after price reclaimed yesterday's range.”
- C14 28.867–29.533 s (f866–885): “Then the breakout.”
- C15 29.967–32.167 s (f899–964): “And finally, the reversal with additional confirmation.”
- C16 32.8–33.067 s (f984–991): “The result?”

| aspect | reading |
|---|---|
| background | as S01 |
| visible text | 'BUT WHAT HAPPENS' / 'WHEN YOU ACTUALLY TRADE IT?'; 'ONE SWEEP'; 'A REVERSAL 1,351 TRADES'; 'B BREAKOUT 862 TRADES'; 'C CONFIRMED REVERSAL 745 TRADES' |
| text style | headline ExtraBold ~19 px two lines; model labels SemiBold ~6 px tracked caps with a blue letter A/B/C; trade counts ~5 px grey right-aligned |
| text coords | headline (52,161); 'ONE SWEEP' (52,232); thumbnail chart y 245-300; strip y 330-350; bars at y 400, 447, 494 spanning x 52..370 |
| chart | a large one-sweep chart (up, sweep, down) that shrinks into a thumbnail at top-left; then a long strip of thin blue bars across the full width (one per day) |
| candles | the S02-style rise and fall, about 50 candles |
| chart motion | 20.4-21.0 the big chart scales down and moves to the top-left; 22.0-23.5 strip draws left to right |
| levels | none |
| annotations | letter keys A/B/C in blue |
| camera | pull-out (the chart shrinks), then static |
| zoom | from ~2.5x to 1x on the chart |
| entrances | 20.5 headline line 1, 21.0 line 2; 22.0 strip; 25.0 bar A grows; 29.0 bar B; 30.0 bar C |
| exits | 32.7-33.3 whole layout dims and dissolves |
| direction | bars grow left to right |
| speed | bars grow over ~0.5 s with ease-out |
| transition out | dissolve into S05 |
| sfx | low pad |
| sync | strip with caption 11 '1,694 trading days'; bar A with caption 12 'reversal'; bar B with caption 14 'breakout'; bar C with caption 15 'confirmation' |

## S05 — Coin flip  (33.00–38.60 s, frames 990–1157)

**Narration**

- C17 33.667–34.333 s (f1010–1029): “After the reclaim,”
- C18 34.6–36.233 s (f1038–1086): “the next move was basically a coin flip.”
- C19 36.833–38.2 s (f1105–1145): “49 to 51 percent.”

| aspect | reading |
|---|---|
| background | as S01 |
| visible text | 'RECLAIM RATE' '92.1%'; 'AFTER THE RECLAIM'; axis '0%' '50%' '100%'; 'BASICALLY A COIN FLIP'; '49–51%'; 'DIRECTIONAL OUTCOME' |
| text style | small stat ExtraBold ~16 px; big '49–51%' ExtraBold ~56 px; 'BASICALLY A COIN FLIP' SemiBold ~10 px tracked caps |
| text coords | 92.1% (52,175); thumbnail chart y 215-250; '49–51%' (52,300); axis y 392 from x=52 to 456; coin-flip label (52,444) |
| chart | thumbnail of the one-sweep chart; a horizontal 0-100% axis with a single tick marker |
| candles | thumbnail only |
| chart motion | marker slides along the axis and settles at 50% |
| levels | axis line |
| annotations | tick marker; percent labels |
| camera | static |
| zoom | 1.0 |
| entrances | 33.3 '92.1%' and thumbnail; 33.6 axis; 34.0-35.0 marker slides to 50%; 35.5 'BASICALLY A COIN FLIP'; 36.6-37.0 '49–51%' fades up; 37.4 'DIRECTIONAL OUTCOME' |
| exits | 38.4-38.9 dissolve back to the S04 layout |
| direction | marker left to right |
| speed | marker ~1 s ease-in-out |
| transition out | dissolve into S06 |
| sfx | low pad |
| sync | marker with caption 18 'coin flip'; '49–51%' with caption 19 |

## S06 — Net expectancy  (38.60–42.60 s, frames 1158–1277)

**Narration**

- C20 38.933–39.533 s (f1168–1185): “And after costs,”
- C21 40.1–41.867 s (f1203–1255): “all three strategies had negative expectancy.”

| aspect | reading |
|---|---|
| background | as S01 |
| visible text | S04 layout plus 'NET EXPECTANCY' / 'AFTER COSTS'; '−0.069R', '−0.078R', '−0.052R'; 'BAR LENGTH = NUMBER OF TRADES PER MODEL' |
| text style | values ExtraBold ~16 px white; header SemiBold ~5 px tracked caps right-aligned |
| text coords | values right of bars at x~345 on the bar rows; header at (524,325) right-aligned |
| chart | as S04 |
| candles | thumbnail |
| chart motion | none |
| levels | none |
| annotations | values per model |
| camera | static |
| zoom | 1.0 |
| entrances | 39.5 header; 40.0, 40.5, 41.0 values; 41.5 footnote |
| exits | 42.4-43.5 thumbnail chart scales up and fills the frame as everything else fades |
| direction | top to bottom |
| speed | 0.5 s stagger |
| transition out | chart push-in into S07 |
| sfx | low pad |
| sync | values with caption 21 'negative expectancy' |

## S07 — Are PDH and PDL special?  (42.60–53.40 s, frames 1278–1601)

**Narration**

- C22 42.5–43.7 s (f1275–1310): “But we wanted to know something else.”
- C23 44.4–46.3 s (f1332–1388): “Are yesterday's highs and lows actually special?”
- C24 47.033–48.967 s (f1411–1468): “So we compared them against similar levels on Gold.”
- C25 49.533–50.9 s (f1486–1526): “And none of the strategies showed”
- C26 51.167–52.8 s (f1535–1583): “a significant advantage over the control group.”

| aspect | reading |
|---|---|
| background | as S01, with a large faint multi-day chart behind |
| visible text | 'ARE PDH & PDL' / 'ACTUALLY SPECIAL?'; 'PDH / PDL SWEEP'; 'PDH'; 'MATCHED CONTROL LEVEL'; 'CONTROL'; 'ARTIFICIAL LEVEL · ILLUSTRATIVE'; 'MATCHED FOR DISTANCE / VOLATILITY'; 'NO SIGNIFICANT' / 'ADVANTAGE'; 'NONE OF THE MODELS BEAT THE CONTROL GROUP' |
| text style | headline ExtraBold ~19 px; result ExtraBold ~27 px two lines; labels SemiBold ~6 px |
| text coords | headline (52,161); panels left x 52-260 and right x 280-480 at y 240-360; result (52,465) |
| chart | two side-by-side panels, each a rise to a level, a sweep ring, then a fall; a faint large chart behind |
| candles | about 30 per panel |
| chart motion | background chart drifts slowly; panels build left to right |
| levels | PDH line (blue, left); control line (white, right) |
| annotations | rings at both sweeps |
| camera | slow drift on the background chart (46-50 s) |
| zoom | 1.0 |
| entrances | 44.5 headline line 1, 45.0 line 2; 47.0 left panel; 48.0 right panel; 49.5 footnotes; 51.0 'NO SIGNIFICANT', 51.5 'ADVANTAGE'; 52.0 small line |
| exits | 53.0-53.5 dissolve |
| direction | left to right |
| speed | panels build over ~1 s |
| transition out | dissolve into S08 |
| sfx | low pad; accent on the result |
| sync | headline with caption 23; panels with caption 24 'compared them against similar levels'; result with caption 26 'significant advantage' |

## S08 — Verdict stack  (53.40–61.00 s, frames 1602–1829)

**Narration**

- C27 53.367–53.7 s (f1601–1610): “So yes —”
- C28 54.233–56.067 s (f1627–1681): “Gold returns back inside yesterday's range”
- C29 56.333–57.067 s (f1690–1711): “surprisingly often.”
- C30 57.7–58.533 s (f1731–1755): “But a high reclaim rate”
- C31 58.767–60.733 s (f1763–1821): “doesn't automatically mean a profitable strategy.”

| aspect | reading |
|---|---|
| background | as S01 with a faint large chart behind |
| visible text | 'PDH / PDL SWEEPS'; '92.1%' 'RECLAIMED'; 'RECLAIM?' 'YES.'; 'EDGE?' 'NO.'; '49–51%' 'AFTER THE RECLAIM'; 'A −0.069R' 'B −0.078R' 'C −0.052R' 'ALL VALUES NET AFTER COSTS'; 'HIGH RECLAIM RATE' '≠' 'PROFITABLE STRATEGY' |
| text style | hero ExtraBold ~40 px; questions ExtraBold ~22 px grey; YES green, NO red; values ExtraBold ~11 px |
| text coords | 92.1% (52,175); RECLAIM? (52,258), YES at x=245; EDGE? (52,292), NO at x=245; row at y 350; HIGH RECLAIM RATE (52,450); ≠ (52,485); PROFITABLE STRATEGY (52,510) |
| chart | faint background chart only |
| candles | background only |
| chart motion | slow drift |
| levels | thin dividers |
| annotations | none |
| camera | static |
| zoom | 1.0 |
| entrances | 54.0 92.1%; 55.5 RECLAIM?; 56.0 YES.; 56.5 stats row; 57.5 EDGE?; 58.0 NO.; 59.0 HIGH RECLAIM RATE; 59.5 ≠; 60.0 PROFITABLE STRATEGY |
| exits | 61.0 fade to the promotional end card |
| direction | top to bottom |
| speed | 0.3-0.5 s fades |
| transition out | fade |
| sfx | accent on YES/NO |
| sync | 92.1% with caption 28; YES with caption 29; EDGE? with caption 30; ≠ with caption 31 |

## S09 — Promotional outro (removed)  (61.00–63.80 s, frames 1830–1913)

**Narration**

- C32 61.433–63.667 s (f1843–1909): “Follow QuantLab for more data-driven trading tests.” — **promotional, removed**

| aspect | reading |
|---|---|
| background | faint chart |
| visible text | 'QUANT_LAB.DE' 'FOLLOW FOR MORE' 'DATA-DRIVEN TRADING TESTS' |
| text style | tracked caps |
| text coords | centre-left y~360 |
| chart | faint |
| candles | - |
| chart motion | - |
| levels | - |
| annotations | cursor bar |
| camera | static |
| zoom | 1.0 |
| entrances | 61.4 typing reveal |
| exits | 63.8 cut to platform card |
| direction | - |
| speed | - |
| transition out | cut |
| sfx | - |
| sync | caption 32 (promotion): REMOVED, replaced by an Aurum end card |

## S10 — Platform end card (removed)  (63.80–67.87 s, frames 1914–2035)

**Narration**


| aspect | reading |
|---|---|
| background | flat dark |
| visible text | TikTok logo and creator handle |
| text style | - |
| text coords | - |
| chart | - |
| candles | - |
| chart motion | - |
| levels | - |
| annotations | - |
| camera | - |
| zoom | - |
| entrances | 63.8 |
| exits | end |
| direction | - |
| speed | - |
| transition out | - |
| sfx | platform sting at -4.9 dBFS |
| sync | REMOVED |
