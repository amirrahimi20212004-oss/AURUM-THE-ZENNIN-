# SECTION B — FEATURE CATALOGUE

Every attached feature, in the four forms the brief requires: **Raw**,
**Normalised**, **Relative**, **State**. These are transformations of measured
quantities — no indicator is invented.

M87's catalogue defined 19 features across all phases. This section covers only
what is **actually attached to the T1 corpus and computable today**; the rest
remain specified in M87 and blocked on the recorders.

---

## PF-10 · Positioning (COT, gold)

| form | definition | corpus field |
|---|---|---|
| **Raw** | `cot_net_raw = noncomm_long − noncomm_short` | `cot_net_raw` |
| **Normalised** | percentile of `net` within the trailing **156 weekly** observations | `cot_index` |
| **Relative** | `cot_net_raw / open_interest` — crowding scaled by market size | derivable from `cot_open_interest` |
| **State** | see Section D taxonomy | derived |

Also attached: `cot_release_date`, `cot_snapshot_date`, `cot_open_interest`,
`cot_staleness_days`.

**Measured distribution (243,676 states):**
```
min 0.000  p10 0.026  p25 0.147  median 0.365  p75 0.468  p90 0.737  max 0.949
share >= 0.90:  2.89%        share <= 0.10:  19.68%
```

**The occupancy is strongly asymmetric, and this is a finding, not a defect.**
Gold speculative positioning sat in the *lower half* of its 2015–2024 range
throughout 2021–2024 — the corpus never reaches the top decile of its own
history in 97% of states. A symmetric ±10% state definition would therefore
compare 7,043 states against 47,958. Any positioning study must either accept
that imbalance explicitly or define states on the realised distribution.

---

## PF-04 · Tick activity

| form | definition | corpus field |
|---|---|---|
| **Raw** | tick count in the bar (the `volume` column on spot classes) | `tick_volume_raw` |
| **Normalised** | percentile within the trailing **5,760 bars** (20 sessions) | `tick_activity_pct` |
| **Relative** | `raw / trailing median` | derivable |
| **State** | see Section D | derived |

**Measured:** p10 0.093, median 0.495, p90 0.905; 10.53% ≥ 0.90 and 10.79% ≤ 0.10.

**Two standing warnings.** The raw series is non-stationary by **14× across
adjacent quarters**, so the raw form must never be ranked globally. And the
column means different things by asset class — tick count on spot, real traded
size on crypto — while the vendor declares `volume_semantics = 'unknown'`.
Aurum verified tick-count semantics empirically for spot; it is not documented.

---

## PF-20 · Cross-market state

| form | definition | corpus field |
|---|---|---|
| **Raw** | contemporaneous 5m return of each peer | `xm_eurusd_ret`, `xm_nas100_ret` |
| **Normalised** | ATR-normalised peer return (directional ⇒ N-RAW not required) | derivable |
| **Relative** | `z(r_gold − β·r_peer)`, β from a trailing window | derivable |
| **State** | see Section D | derived |

**Coverage 27.98%**, bounded by NAS100's 14:30–21:00 UTC session. Absent rather
than forward-filled when the peer is closed.

---

## Not attached, and why

| feature | blocker |
|---|---|
| PF-01/02/03 spread, expansion, tail frequency | **Disjoint history** — XAU ticks begin 2026-04-27, corpus ends 2024-07-01. Buildable on EUR/USD (T2). |
| PF-05 effective-cost state | Same disjoint. This is M88's deliverable. |
| PF-30/31/32 delta, CVD, absorption | No aggressor side on LSE; needs the Coinbase recorder. |
| PF-33/34 book imbalance, depth collapse | Needs the Coinbase book recorder. |
| PF-40/41/42 GEX, gamma flip, pinning | LSE has no open interest; needs the CBOE recorder. |
| PF-43 vol term structure | LSE options history begins 2026-06-11 (3 months). |
