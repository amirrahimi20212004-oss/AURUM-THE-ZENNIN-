# E1 specification v1.1 — window clarification (pre-data, 2026-11-08)

Frozen before any Databento market data was requested. It clarifies, and does not change, F1 in
OPTIONS_ORDERFLOW_MECHANISM_RESEARCH.md §5. v1.0 said "first trade ≤ VAL − 1 tick → signal decision" without saying
*which* first trade, and without bounding the window.

* **Base signals:** all BV2-VA candidates (MODEL_B_SPECIFICATION_v2.md) in DEV and VAL, before sequencing.
* **Anchor:** the last 1-minute RTH bar inside the signal's 5-minute bar whose low ≤ prior VAL − 0.25 (long) or
  whose high ≥ prior VAH + 0.25 (short).
* **Touch window:** extend backwards from the anchor while each 1m bar's low ≤ VAL (long) / high ≥ VAH (short),
  capped at 30 minutes before the decision. The window runs from that start to the decision time (the 5m close).
  It therefore contains the excursion beyond value **and** the reclaim up to the decision. No data after the decision
  is ever used.
* **Features (long; short mirrored):** `AR` = sell-aggressor volume executed at prices ≤ VAL ÷ median `bid_sz_00`
  (displayed size **before** each of those trades); `PEN` = VAL − min trade price; `LASTMIN` = buy-aggressor volume
  − sell-aggressor volume over the final 60 s before the decision. **Absorption** = AR ≥ 5 and PEN ≤ 2.00 and
  LASTMIN ≥ 0. Trades with side N are excluded and their share is reported.
* **Instrument:** GLBX.MDP3 `NQ.c.0` (calendar front month). It rolls at expiry, which falls inside Aurum's
  roll-exclusion window (roll − 1 … roll + 8), so traded sessions use the front contract. Alignment with the LSE
  series is verified in the pilot.
* **Schema:** `mbp-1` (TBBO is derived exactly by keeping action = T; the cost is about equal per the official quote).
  The `bid_sz_00` used is the book state carried on the trade record, i.e. the BBO before the trade's effect
  (to be verified in the pilot against the TBBO definition).
* **Prevalence rule:** thresholds are frozen. If fewer than 5% or more than 95% of base signals meet the absorption
  condition in DEV, the test is reported as **underpowered / uninformative**, not retuned.
* **Pilot rule:** the pilot computes features and data-validity statistics only. No exit, return or outcome is
  computed or joined.

## v1.2 addendum — credit-minimising staged design (pre-data, 2026-11-08)

Adopted at the owner's request to minimise credit use. No data has been seen, and the gates are unchanged.

* **Requests use exact signal windows** (union per session of [touch-window start, decision)), not 10-minute-aligned
  blocks. Features are computed only inside each signal's own window, as in v1.1.
* **Stage 0 — pilot** (outcome-blind; 66 pilot request windows → their exact signal windows). Stop the whole
  experiment if any of: side-N share > 20% of trades; LSE/Databento 1m close disagreement > 1 tick on > 5% of pilot
  minutes; absorption prevalence < 5% or > 95% of pilot signals (frozen thresholds; reported as uninformative).
* **Stage 1 — DEV only.** Run G1 and G2 exactly as preregistered. **If G1 fails, stop: VAL is not purchased**, because
  G3 cannot rescue a hypothesis that failed G1 (sequential gates).
* **Stage 2 — VAL**, only if Stage 1 passes G1. G3 is evaluated on VAL as preregistered.
* Each stage needs its own owner approval of a fresh free quote, with a hard cap.
