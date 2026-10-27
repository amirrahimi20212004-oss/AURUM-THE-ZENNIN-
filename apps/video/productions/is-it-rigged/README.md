# Aurum Research 04: Is the Market a Scam? We Checked 9.5 Million Prices

The hook is the question many traders ask: are markets a scam set up by
market makers? The answers are Aurum's own measurements:

- **"They hunt your stops."** P833 measured 347 real stop exits second by
  second: five in eight filled exactly at the stop; the typical extra cost
  was zero, the average about $8 on a trade risking $1,000.
- **"They fake crashes."** P833 found gold "falling 6.7% in one second". It
  never traded there: a bad price in the data feed, outside that day's range.
- **"They charge more when they can."** Partly true. M90's 9,554,056 gold
  quotes: the gap is usually about 60¢ an ounce, but for one month the
  costliest tenth of quotes ran near $2.87, and New York hours were the
  expensive ones. A toll in plain sight, not a trap; and 2.4× what Aurum's
  own cost model had assumed.

Verdict: not rigged, in our data. Just expensive.

Built on the series design system (episode 01's engine, episode 02's clock and
punctuation-paced narrator, the style bible's plain-language rules).

| file | what |
|---|---|
| `final/AURUM_RESEARCH_04_IS_THE_MARKET_A_SCAM.mp4` | the final, native 4K (not in git; rebuilt by `scripts/render.py`; digest in its `render.json`) |
| `preview/` | a 1080p preview |
| `VIDEO_04_SCRIPT.md` | every line, its time and what is on screen |
| `VIDEO_04_EVIDENCE_MAP.md` | every figure and where it comes from |
| `final/VIDEO_04_QA_REPORT.md` | QA results and remaining limitations |

## Build

    python scripts/evidence.py
    python scripts/render.py                   # native 4K final -> renders/
    python scripts/render.py --res 1080        # preview
    python scripts/qa.py final/AURUM_RESEARCH_04_IS_THE_MARKET_A_SCAM.mp4
    python scripts/write_docs.py
