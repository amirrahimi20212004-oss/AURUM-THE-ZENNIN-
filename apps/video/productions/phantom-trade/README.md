# Aurum Research 07: Our Worst Trade Never Happened

A 64-second fact from the research. Aurum P911's worst backtest trade
(US500, Aug 24, 2015, the flash-crash open) lost −3.49R. Aurum P912 found out why:

- **Six minutes of prices were missing** from the data file.
- **The loader copied the last price** (1,836.25) into every missing minute: a flat line.
- **The simulated sell filled at that copied price**, one nobody could have traded at.
- **The first real price** after the hole was 1,871.00: 34.75 points higher. A fake price made a fake loss.
- **545 trades** in the test were held across copied minutes.

Lesson for quants: before you trust a backtest, find the prices that never happened.

| file | what |
|---|---|
| `final/AURUM_RESEARCH_07_PHANTOM_TRADE.mp4` | the final, native 4K (not in git; rebuilt by `scripts/render.py`) |
| `preview/` | a 1080p preview |
| `VIDEO_07_SCRIPT.md`, `VIDEO_07_EVIDENCE_MAP.md`, `final/VIDEO_07_QA_REPORT.md` | script, sources, QA |
