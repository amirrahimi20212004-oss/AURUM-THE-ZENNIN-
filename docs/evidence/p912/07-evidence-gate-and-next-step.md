# P912 Phase 7–8 — Evidence Gate, Funded-Account Implications, Next Step

## Final disposition: INCONCLUSIVE

**P912 cannot promote H1 to a validated edge or authorise a challenge
purchase.**

**Per the disposition table frozen in `01-preregistration.md` (B):**
- The repaired pre-holdout gross mean is > 0 (+0.070 R).
- P911's status rule gives INCONCLUSIVE.
- So H1 **stays INCONCLUSIVE** and the cost experiment (C) proceeds.

**The cost experiment has no observations yet** (`05`: INSUFFICIENT
DATA, awaiting the user).

**On INVALID IMPLEMENTATION.** That label was considered and applies to
**P911's H1 evidence as committed**: forward-filled bars were used as
executable prices (`06`). The defect was repaired inside P912 under a
rule frozen before it ran. The repaired evidence stands, at
INCONCLUSIVE.

**P911's files are left unchanged**, as the brief requires. This
document is the correction record.

## The evidence gate, item by item

| threat | P911 | after P912 | still undermining? |
|---|---|---|---|
| implementation defect (forward-filled fills) | present, undetected | repaired; the 692 affected sessions dropped (they averaged −0.066 R) | no, for the repaired sample |
| 2018 concentration | 80% of the summed R | 55% | **yes** |
| dependence on the top 1% | −0.022 R without it | −0.003 R without it | **yes** |
| multiple-testing correction | fails (0.47 / 0.93) | fails (0.11 / 0.72) | **yes** |
| GER40 transfer | none (t 0.45) | weak (t 1.21) | **yes**: no independent instrument confirms |
| power | MDE ≈ 0.06 R | estimate +0.046 R < MDE | **yes** |
| clock uncertainty | 2019+ inferred | 2015 and 2019+ verified independently; 2016–18 sensitivity −0.002 R | no |
| historical bid/ask unobserved | assumed scenarios | BE = 3.29 bp is known; FTMO cost unknown | **yes, until measured** |
| holdout independence | already read in P911 | re-read for reproduction and repair only | **yes**: no untouched data remain |
| positive controls ≠ causality | — | random-direction p 0.009, timing controls negative | weak support, not proof |

**Conclusion: no independently validated positive expectancy.** The
demo observations, when they arrive, will measure costs only. They must
not be used to change H1's rules or be counted as edge validation.

## Is further paper testing justified?

**As edge validation: not in any useful horizon.** The repaired data
give an SD of about **1.14 R per trading date** (both instruments). The
dates needed for a one-sided 5% test at 80% power are:

| true net effect | dates needed | years |
|---|---|---|
| +0.046 R (repaired estimate, likely inflated by selection) | ≈ 3,800 | ≈ 15 |
| +0.03 R | ≈ 8,900 | ≈ 35 |
| +0.02 R | ≈ 20,000 | ≈ 79 |

A one-year forward test (≈ 250 dates) has SE ≈ 0.072 R. It can detect
only effects of about **0.18 R** or more, roughly four times the
estimate. A fixed number of paper-trading days therefore **cannot**
validate H1, and none is recommended for that purpose.

**What remains justified, at £0:**
1. **The cost measurement** (`04`, frozen). It is cheap and can
   **terminate** H1 outright if FTMO's 09:35 cost exceeds 3.29 bp.
2. **If costs pass**, a separately preregistered forward **monitoring**
   run, not a validation:
   - Frozen rules, the same two instruments, demo only.
   - **Purpose:** detect gross failure early and accumulate genuinely
     untouched data for a pooled analysis much later.
   - **Futility rule** (to freeze in its own preregistration before it
     starts): stop and terminate H1 if, after 250 dates, the cumulative
     net mean is below −0.072 R (−1 SE).
   - **No success can be declared before the power table above is
     met.**
   - It must be stated up front that this run cannot promote H1 on its
     own.

## Funded-account implications (Phase 8)

- **No purchase. The decision remains NO PURCHASE / INSUFFICIENT
  EVIDENCE.**
- No payout probability is computed from an unvalidated edge.
- **Facts any future simulation must use** (from `06`):
  - US500 and US100 together are one risk unit; the worst day is
    −2.18 R.
  - The maximum drawdown is 43 R. The historical path breaches a 10%
    maximum loss at ≥ 0.5% per trade.
  - The edge is gone by about 10 bp of extra stop slippage.
  - BE = 3.29 bp round trip.
  - FTMO 1-Step rules as verified in P910. The payout cycle after the
    first reward is still UNKNOWN.

## Exploratory register (no status; each needs its own preregistration)

- **E1:** H1 at a tighter stop (0.35 × D20 was the only perturbation cell
  with t > 2 after repair). This is a **parameter selected after seeing
  results**, so it is not a candidate without new data.
- **E2:** "extreme 90-minute moves continue" (the mirror of H2), carried
  from P911.
- **E3:** HistData's 2015–2018 feed gaps cluster on violent opens. A
  minute-complete feed (LSE Vault, if a key is provided) would let H1
  be re-measured on 2015–2018 without the 572 dropped US500 sessions.

## Single highest-value next action

**The user runs the frozen FTMO free-trial cost protocol** (`04`):
20 sessions each of US500.cash and US100.cash. Then run
`ledger.py analyse`.

It is the only remaining input that can **decide** something:
- a measured cost above BE terminates H1;
- a cost below 1 bp only permits the monitoring run above.
