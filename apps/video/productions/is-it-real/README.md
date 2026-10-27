# Aurum Research 05: Found an Edge? How to Know if It's Real

A method in seven checks, each one a lesson Aurum paid for, shown with its own result:

1. Write the rules down before you test (P911's rule was frozen first).
2. Beat a coin flip, and beat buy-and-hold (BARAR-ZENIN: holding scored 0.75, every idea about 0.57).
3. Measure costs; don't guess them (M90: we guessed 25¢ an ounce, the real gap was 60¢).
4. Test on data the idea has never seen (BARAR-ZENIN: a fix that helped in one period hurt in the next).
5. Check it isn't luck (P912: our best idea beat 992 of 1,000 coin-flip copies).
6. Take away your best few trades (P912: without its best 1%, it lost money).
7. If it looks amazing, look for the bug (BARAR-ZENIN: +245% on prices with no trend; eight bugs, no error messages).

The verdict scores Aurum's closest idea against the checks: it passed some and failed others.

| file | what |
|---|---|
| `final/AURUM_RESEARCH_05_IS_IT_REAL.mp4` | the final, native 4K (not in git; rebuilt by `scripts/render.py`) |
| `preview/` | a 1080p preview |
| `VIDEO_05_SCRIPT.md`, `VIDEO_05_EVIDENCE_MAP.md`, `final/VIDEO_05_QA_REPORT.md` | script, sources, QA |

## Build

    python scripts/evidence.py
    python scripts/render.py && python scripts/render.py --res 1080
    python scripts/qa.py final/AURUM_RESEARCH_05_IS_IT_REAL.mp4
    python scripts/write_docs.py
