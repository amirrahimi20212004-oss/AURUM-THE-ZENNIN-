# E1 Final Cost and Validity Gate (2026-11-08)

**No billable data was requested in this step.** Free `metadata.get_cost` / `get_billable_size` calls and local audits
only. Preregistration, the original failed results and the holdout are untouched. Evidence: `final_gate.py`,
`final_gate.json`, `held_pilot_windows_verified.csv`, `final_missing_pieces.csv`, `final_missing_quotes.jsonl`.

## 1. Pilot order-book windows already held and verified

119 `mbp-1` files (109 DEV, 10 VAL; 1,650 minutes; 13,624,218 records), listed with exact UTC intervals in
`held_pilot_windows_verified.csv`. Databento slices requests on **`ts_recv`**: 119/119 files have every `ts_recv`
inside the requested [start, end) and are sorted by `ts_recv`. 919 records have `ts_event` slightly before the start
(received after it), and none after the end.

## 2. Subtraction (no gaps)

| Item | Value |
|---|---|
| CME DEV exact windows (3,414 signals, 603 sessions) | 2,617 windows, 35,853 min |
| Held pilot minutes overlapping them | 1,392 min |
| **Missing pieces to request** | **2,521 pieces, 34,461 min** (none shorter than 1 min) |
| Windows with any gap after stitching held + missing | **0** (checked interval by interval on the `ts_recv` clock) |

## 3. Official quote — missing pieces only (no estimated discount)

| | Value |
|---|---|
| `get_cost`, `GLBX.MDP3` `mbp-1` `NQ.c.0`, sum over the 2,521 exact pieces | **$51.719** |
| `get_billable_size` | **30.85 GB** (uncompressed DBN; ≈ 5–6 GB compressed on disk at the pilot's ratio; ~30 GB free) |
| Largest single piece | $0.187 |
| Caveat (Databento docs) | Quotes for windows not aligned to 10-minute boundaries "may be overstated"; billing is on bytes actually sent. The official figure above is an upper bound and is used for the cap. No discount is applied |

## 4. Entitlement, credits, monthly limit

* **Entitlement:** usage-based historical `GLBX.MDP3` needs no subscription (docs); authenticated metadata calls and
  the two prior downloads succeeded. Databento's guide shows no venue licence fee for data older than 24 h.
* **Credit balance: not accessible via the API.** The docs place it only on the portal Billing page. Quoted usage so
  far: pilot ≤ $2.69 + DEV bars $5.99 = ≤ $8.68. If the account started at $125, about $116.32 remains (quoted basis).
* **Monthly limit:** the limit you set (e.g. ~$9) would block this request. Raise it for the month to at least
  usage-to-date + cap (≈ $8.68 + $52.00 ≈ **$61**). With remaining credit ≥ $52, credits cover the request before any
  card charge.

## 5. Validity audit

| Risk | Finding | Action |
|---|---|---|
| Look-ahead: signals | 5m bar q = minutes [5q, 5q+5); decision at its close; entry at minute 5(q+1); prior-day VA from the prior session only; 20-session range median lagged; roll/degraded exclusions use calendar and vendor metadata, not prices | none needed |
| Look-ahead: order-flow clock | Frozen features cut on `ts_event` < decision. With ts_recv − ts_event up to ~1 s (99.9th pct), an event before the decision could be received after it | **Corrected (v1.3.1, pre-outcome):** cut on `ts_recv`; regression test added (7/7 pass) |
| Trade/quote ordering | The pre-trade BBO on every trade record equals the state of the immediately preceding book record in **100%** of 1,133,824 trades. A book record precedes the first trade inside the same event in 0.023% of events | Ordering correct for episode accounting |
| Duplicate signals | 0 duplicate (session, bar) | — |
| Two-sided bars | 8 bars qualify long and short; the base code silently keeps the short | **Excluded in E1 (v1.3.1)** |
| Overlapping windows | 32% of signals overlap another signal's window; 948 consecutive same-direction bar signals; 2,617 excursion clusters (1.30 signals each, max 6); 5.7 signals per session (90th pct 12, max 18) | Power recomputed on actual clusters (§6) |

## 6. Minimum detectable effect on the actual cluster structure

80% power; one-sided α 0.025 (A1) / 0.05 (A2); σ_R ≈ 1.59 from the published V2 base interval (no E1 outcome used).

| Condition | Unit | Units | Absorbed units | MDE |
|---|---|---|---|---|
| A1 (6.9%) | signal, independent | 3,414 | 236 | 0.30 R |
| A1 | excursion cluster | 2,617 | 181 | **0.34 R** |
| A1 | session, fully correlated | 603 | 42 | **0.71 R** |
| A1 at 3.9% | excursion / session | — | 102 / 24 | 0.45 / 0.94 R |
| A2 (12.6%) | excursion / session | — | 330 / 76 | 0.23 / 0.48 R |

**Correction:** the earlier "0.31–0.37 R" assumed an intra-session correlation of 0.1; it was **not** computed from the
actual event structure. With actual clusters, the A1 MDE is **0.34 R** (excursions independent) to **0.71 R** (sessions
fully correlated). The planned day-block bootstrap will measure the real dependence. The truth lies between, and is
unknowable without outcomes.

## 7. Recommendation and proposed cap

The experiment remains valid and causal after the corrections above. It is, however, **only decisive for large
effects**: A1 can detect roughly +0.35 to +0.7 R per signal, A2 +0.23 to +0.48 R. A null result would rule out large
mechanical absorption effects in 2017–2021 NQ, but not small ones or the trader's discretionary read.

**Proposed hard cap: $52.00** (official quote $51.719). `fetch.py` re-quotes the exact 2,521 pieces
(`final_missing_pieces.csv`, SHA-256 `49bb1b53…d8b50077f`) before downloading and refuses above the cap.
Preconditions: portal credit ≥ $52 unexpired; monthly limit raised to ≥ ~$61; DEV only.
