# Aurum Research 06: Beat the Prop Firms With Maths? — script

Aurum P910's simulation of a published $100,000 one-step prop-firm challenge (5,000 traders per setting, four risk levels, zero skill shown), and P909's industry figures (FPFX 2024: 14% pass, 7% paid). Every figure is read at commit `db00d8cc47cb` of the research branch. The firm is named in the evidence, not on screen.
Written for a viewer with no trading background (style bible section 11). The narrator rests at every punctuation mark (episode 02's `ce/voice.py`).

| # | time | scene | caption (spoken) | on screen |
|---|---|---|---|---|
| c01 | 0.33–2.32 | hook | Can you beat the prop firms with maths? | Title: BEAT THE PROP FIRMS / WITH MATHS? |
| c02 | 2.82–6.92 | hook | We simulated **5,000** traders taking a **$100,000** challenge. | 5,000 SIMULATED TRADERS · PER SETTING · A $100,000 CHALLENGE. |
| c03 | 7.62–11.86 | deal | Here's the deal. You pay a fee: **$579**. | A ticket: FEE $579. |
| c04 | 12.30–15.59 | deal | Reach the target before you hit the loss limit, and they pay you a share. | Rules: TARGET +10% · MAX LOSS 10% · DAILY LOSS 3%. |
| c05 | 16.04–19.68 | deal | The trick: your loss is capped at the fee. Your payouts aren't. | The shape of the deal: flat at −$579 on the left, rising without limit on the right (illustration). |
| c06 | 20.39–22.77 | risk | So, how much should you risk on each trade? | Four risk levels: 0.25%, 0.5%, 1%, 1.4%. |
| c07 | 23.27–29.25 | risk | Play it safe, at **0.25%**, and **97%** are still short of the target a year later. | 0.25% column: 97% STILL SHORT AFTER A YEAR. |
| c08 | 29.70–30.73 | risk | You just lose the fee. | Its bar: −$574 average. |
| c09 | 31.18–36.48 | risk | Risk **1.4%** a trade, the most the rules allow, and on paper, you come out ahead. | Bars at zero skill: −$574, −$85, +$1,861, +$1,981. |
| c10 | 36.93–42.15 | risk | Even with zero skill: **+$1,981** a ticket, on average. | +$1,981 · ZERO SKILL · ON PAPER. |
| c11 | 42.84–46.65 | lottery | But that average hides something: **74%** still lose their fee. | 100 traders as dots: 74 turn red, LOST THE FEE. |
| c12 | 47.10–52.55 | lottery | A few big payouts carry everyone else. It's a lottery ticket, with good odds, on paper. | THE LUCKIEST TENTH: +$9,501 OR MORE. |
| c13 | 53.26–54.59 | real | And the paper is too kind. | Headline: ON PAPER. / IN REALITY? |
| c14 | 55.04–56.95 | real | It assumes every trade is independent. | ASSUMED: EVERY TRADE INDEPENDENT · REAL: STREAKS AND GAPS. |
| c14b | 57.40–59.85 | real | Real markets have losing streaks, and gaps. | REAL MARKETS: LOSING STREAKS, GAPS. |
| c15 | 60.30–63.80 | real | And firms can refuse a payout. Nobody measures how often. | PAYOUTS REFUSED: NOT MEASURED. |
| c16 | 64.25–69.92 | real | Real industry data: only **14%** of traders pass, and just **7%** ever get paid. | SIMULATED vs REAL: pass 34% vs 14%; paid 26% vs 7%. |
| c17 | 70.62–75.19 | verdict | So, can maths beat them? It can tilt the odds, a little, on paper. | BEAT THEM WITH MATHS? ON PAPER. |
| c18 | 75.64–77.50 | verdict | Maths is no substitute for an edge. | SKILL MEASURED ABOVE ZERO: NONE YET. |
| c18b | 77.94–80.05 | verdict | And our research hasn't measured one above zero. | SKILL MEASURED ABOVE ZERO IN OUR RESEARCH: NONE YET. |
| c19 | 80.75–85.15 | end | Verdict: a lottery ticket, priced well. Still a lottery ticket. | Aurum end card. |
