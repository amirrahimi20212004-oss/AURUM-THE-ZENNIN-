# Aurum Research 07: Our Worst Trade Never Happened — script

Aurum P911's worst backtest trade (US500, 2015-08-24) and Aurum P912's investigation of it: six minutes were missing from the data file, the loader copied the last price into them, and the simulated sell filled at that copied price. Every figure is read at commit `db00d8cc47cb` of the research branch.
Written for a viewer with no trading background (style bible section 11). The narrator rests at every punctuation mark (episode 02's `ce/voice.py`).

| # | time | scene | caption (spoken) | on screen |
|---|---|---|---|---|
| c01 | 0.33–2.01 | hook | Our worst trade ever never happened. | Title: OUR WORST TRADE / NEVER HAPPENED. |
| c02 | 2.46–3.67 | hook | Here's how we found out. | The title holds; a red flash on WORST. |
| c03 | 4.38–8.23 | crash | **AUG 24, 2015**: a crash at the New York open. | Date chip; US500; the price line falls from the open. |
| c03b | 8.69–11.85 | crash | Prices fell fast, and our system bet they would keep falling. | The line keeps falling; a SELL marker appears. |
| c04 | 12.30–17.25 | crash | Our test trade lost **−$3,492** on a **$1,000** risk. | A red counter runs to −$3,492; −3.49R underneath. |
| c05 | 17.70–20.59 | crash | Our worst result, ever. But look closer. | WORST TRADE chip; the camera pushes toward the chart. |
| c06 | 21.29–23.91 | hole | **6** minutes of prices were missing from the data. | A gap opens in the minute bars: six empty slots. |
| c07 | 24.36–27.18 | hole | The software filled the hole by copying the last price. | The last real price is stamped into each empty slot: COPIED. |
| c07b | 27.62–30.72 | hole | Over and over, the same price. A flat line. | The copied segment draws flat and dashed. |
| c08 | 31.17–33.85 | hole | So our trade sold at a price that never existed. | The entry marker lands on the flat copied line at 1,836.25: NEVER TRADED. |
| c08b | 34.30–36.80 | hole | In the real market, nobody could have sold there. | NO REAL TRADE AT THIS PRICE. |
| c09 | 37.24–40.63 | hole | When real prices came back, they were **35** points higher. | The line jumps to 1,871.00; spark on the jump; +34.75 POINTS. |
| c10 | 41.33–43.03 | lesson | A fake price made a fake loss. | FAKE PRICE = FAKE LOSS. |
| c11 | 43.48–47.83 | lesson | And it wasn't alone: **545** trades crossed copied minutes. | A counter runs to 545; a field of small dots. |
| c11b | 48.27–51.35 | lesson | Copied prices look calm, so they hide in plain sight. | Flat segments glint along a long price line. |
| c12 | 52.05–55.12 | verdict | The lesson for any quant: before you trust a backtest, | BEFORE YOU TRUST A BACKTEST, |
| c13 | 55.34–57.10 | verdict | find the prices that never happened. | FIND THE PRICES THAT NEVER HAPPENED. |
| c13b | 57.55–60.09 | verdict | Count the copied minutes, then test without them. | COUNT · TEST WITHOUT. |
| c14 | 60.79–62.84 | end | Aurum research. Check your gaps. | End card. |
