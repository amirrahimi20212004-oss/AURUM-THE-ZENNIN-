# M80 PHASE 6 — TRUST SCOREBOARD

Scores are 0-5. **Evidence** = statistical strength as measured.
**Integrity** = whether the measurement means what it claims, after M80.
**Replication** = independent out-of-sample confirmation.
**Trust** = min(Evidence, Integrity, Replication) -- a chain is its weakest link,
and an average would let strong statistics disguise a broken measurement.

| # | finding | source | Ev | Int | Rep | **Trust** |
|---|---|---|---|---|---|---|
| 1 | Stops overshoot -1R (~46% by >=0.15R) | M77 | 5 | **5** | **5** | **5** |
| 2 | Realised payoff 1.75:1.19, not 2:1 | M77 | 5 | **5** | **5** | **5** |
| 3 | Break-even win rate 40.5%, observed 29.2% | M76/77 | 5 | 4 | 4 | **4** |
| 4 | Trend Pullback expectancy negative (-0.335R) | M76 | 4 | 4 | 4 | **4** |
| 5 | Conditioning does not strengthen structure (0/1020 cells) | EDC-02 | 4 | **5** | 3 | **3** |
| 6 | Unconditional drift positive (+0.033 ATR @ h=12) | EDC-01 | 5 | 4 | 3 | **3** |
| 7 | Regime reconstruction 97.1%, 0 definite conflicts | M79/EDC-02 | 5 | 5 | 3 | **3** |
| 8 | Year-sign-consistency is uninformative | EDC-01 ctrl C/D | 4 | 5 | 3 | **3** |
| 9 | Only negative regimes clear correction (`uncertain`, `balanced_range`) | EDC-02 | 3 | 3 | 1 | **1** |
| 10 | Short-horizon mean reversion, IC -0.032 | EDC-01 | 5 | **0** | 1 | **0** |
| 11 | "Session effects > feature effects" | EDC-01 | 3 | **0** | 0 | **0** |
| 12 | `regime=uncertain x close_price` IC -0.096 | EDC-02 | 4 | **0** | 0 | **0** |
| 13 | `close_price` predictive within years | EDC-01 | 3 | **0** | 0 | **0** |
| 14 | Impulse exhaustion (H-M76-1) | M76 | 1 | 2 | **0** | **0** |
| 15 | Regime age / short asymmetry / vol direction (H-M76-2/4/5) | M76 | 2 | 2 | **0** | **0** |

## The pattern

Every finding scoring 4-5 is about **Aurum's own execution model**. Every finding
scoring 0 is about **the market**. The platform measures itself reliably and the
market unreliably -- which is precisely what a shared-price artifact in the
feature/label construction would produce, and precisely what M80 confirmed.
