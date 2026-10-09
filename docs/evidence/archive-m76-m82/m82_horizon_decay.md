# M82 PHASE 2 — HORIZON DECAY

Criteria fixed in `m82_prereg.md` before computation:
- **MICROSTRUCTURE** if ratio < 1.0 by h=6
- **STRUCTURAL** if ratio > 1.0 through h=24 and decay is monotone
- **AMBIGUOUS** otherwise


| feature | h=1 | h=3 | h=6 | h=12 | h=24 | h=72 | verdict |
|---|---|---|---|---|---|---|---|
| `distance_from_prev_low` | -0.0084<br>(1.43x) | -0.0136<br>(2.32x) | -0.0121<br>(2.08x) | -0.0112<br>(1.92x) | -0.0124<br>(2.12x) | -0.0080<br>(1.37x) | **AMBIGUOUS** |
| `distance_from_prev_high` | -0.0093<br>(1.59x) | -0.0145<br>(2.49x) | -0.0115<br>(1.97x) | -0.0091<br>(1.56x) | -0.0071<br>(1.22x) | +0.0001<br>(0.01x) | **AMBIGUOUS** |
| `candle_return` | -0.0071<br>(1.21x) | -0.0122<br>(2.08x) | -0.0094<br>(1.61x) | -0.0078<br>(1.33x) | -0.0075<br>(1.28x) | -0.0017<br>(0.29x) | **AMBIGUOUS** |

Ratios use the size-matched ceiling 2.888/sqrt(n), n=243,676.
