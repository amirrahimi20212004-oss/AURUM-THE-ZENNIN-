# Aurum Research 04: Is the Market a Scam? We Checked 9.5 Million Prices — script

The hook is the viewer's question; the answers are Aurum's own measurements: M90 (9,554,056 real gold dealer quotes, the spread by month and by session) and P833 (347 real stop exits measured second by second, and the bad print it found). Every figure is read at commit `db00d8cc47cb` of the research branch.

Written for a viewer with no trading background (style bible section 11): the spread is 'the gap between the buy and sell price, their fee'; a stop-loss is a 'safety exit'. The narrator rests at every punctuation mark (episode 02's `ce/voice.py`).

| # | time | scene | caption (spoken) | on screen |
|---|---|---|---|---|
| c01 | 0.33–3.29 | hook | Are the markets a scam, set up by market makers? | Title card: IS THE MARKET / A SCAM? in the two-tone headline; a live-looking price line wobbles behind it. |
| c02 | 3.79–5.23 | hook | Plenty of traders think so. | Three claim cards stamp in: THEY HUNT YOUR STOPS · THEY FAKE CRASHES · THEY CHARGE MORE WHEN THEY CAN. |
| c03 | 5.68–9.90 | hook | So we checked our own data: **9.55 million** real gold prices. | The counter runs to 9,554,056 REAL GOLD QUOTES · MAY–AUG 2026. |
| c04 | 10.61–14.87 | maker | A market maker always shows two prices: one to buy, one to sell. | Two price tags rise: SELL TO THEM and BUY FROM THEM, a ladder of quotes between. |
| c05 | 15.31–18.17 | maker | The gap between them is their fee. It's called the spread. | A bracket opens between the two prices: THE SPREAD = THEIR FEE; typical gap 60¢ an ounce. |
| c06 | 18.87–22.23 | stops | Claim one: they fill your safety exits at a worse price. | Card CLAIM 1 · THEY HUNT YOUR STOPS; a safety-exit line on a price path. |
| c07 | 22.68–26.50 | stops | We checked **347** real exits, second by second. | 347 dots fill a grid, one per measured exit. |
| c08 | 26.95–29.63 | stops | **5 in 8**: you got exactly your price. | Five of every eight dots turn green: EXACTLY AT THE STOP. |
| c09 | 30.08–36.56 | stops | The typical extra cost? Zero. On average: about **$8**, on a **$1,000** trade. | TYPICAL SLIP: ZERO; AVERAGE: $8 PER $1,000 RISKED. |
| c10 | 37.27–41.48 | glitch | We did find a crash: gold falling **6.7%** in one second. | That day's real price band, $4,803 to $4,870; a dot plunges to $4,536: −6.7% IN ONE SECOND. |
| c11 | 41.94–45.10 | glitch | It never happened. It was a bad price in the data feed. | The band holds; NEVER TRADED HERE stamps on the dot: A DATA ERROR, NOT A MARKET. |
| c12 | 45.55–47.80 | glitch | It looked like a crime. It was a glitch. | LOOKED LIKE MANIPULATION ≠ WAS MANIPULATION. |
| c13 | 48.50–50.88 | spread | Claim two: they charge more when they can. | Card CLAIM 2 · THEY CHARGE MORE WHEN THEY CAN. |
| c14 | 51.33–54.97 | spread | Most of the time, the gap on gold was about **60¢** an ounce. | Four months of typical gaps, all near 60¢: a flat line. |
| c15 | 55.41–59.11 | spread | But for one whole month, the costly quotes ran near **$2.87**. | THE WIDEST 1 QUOTE IN 10, by month: May 64¢, June $2.87, July 64¢, August 71¢; June towers. |
| c16 | 59.56–61.83 | spread | And New York hours were the expensive ones. | By session: Asia 86¢, London 77¢, New York $2.10. |
| c17 | 62.53–67.61 | toll | So yes: at times, it costs more. But it's in plain sight, in every quote. | Headline IT COSTS MORE AT TIMES. / IN PLAIN SIGHT. |
| c18 | 68.06–69.67 | toll | That's a toll, not a trap. | A TOLL ≠ A TRAP. |
| c19 | 70.12–75.18 | toll | The real surprise? We'd assumed **25¢**. The real gap was **60¢**. | WE ASSUMED 25¢ bar, then MEASURED 60¢ bar: 2.4× MORE. |
| c20 | 75.88–79.86 | verdict | So, are markets rigged? In our data, we found no sign of it. | RIGGED? NO SIGN. |
| c21 | 80.31–85.08 | verdict | Expensive? Yes. Costs, not cheats, are what beat our strategies. | EXPENSIVE? YES. · rows: STOPS FILLED AT YOUR PRICE 5 IN 8 · THE CRASH A DATA ERROR · THE COST REAL, AND VISIBLE. |
| c22 | 85.78–88.56 | end | Verdict: not rigged. Just expensive. | Aurum end card: green bar grows, AURUM, QUANTITATIVE RESEARCH, source and status lines. |
