# P912 Phase 4 — Cost Feasibility Results

## Decision under rule 01-C: INSUFFICIENT DATA

**Status: blocked, awaiting user observations.**
- `ledger.py analyse` (output `cost_results.json`) found 0 recorded
  sessions, 0 measured round trips and 100% of cost fields missing.
- The frozen rule therefore returns **INSUFFICIENT DATA**.

| item | value |
|---|---|
| eligible sessions logged | 0 |
| successful entry/exit pairs | 0 |
| missing or excluded | none recorded; the collection has not started |
| mean or median round-trip cost | **NOT MEASURED** |
| US500 vs US100 | **NOT MEASURED** |
| uncertainty | **NOT MEASURED** |
| frozen break-even BE | **3.29 bp** (repaired pre-holdout; stop slippage = ½ round trip) |
| pass threshold | upper 90% bound of mean cost < 1.0 bp, and both medians < 1.65 bp |
| terminate threshold | lower 90% bound > 3.29 bp |

**Nothing replaces the missing observations.**
- The Dukascopy 2015–16 medians (1.9 bp US500, 2.6 bp US100) and P904's
  LSE close-window CFD cost (0.26 bp) are **other feeds and other
  eras**.
- They bracket the threshold, which is why the measurement matters, but
  they are not FTMO costs.

**What remains to collect:** 20 recorded sessions each of US500.cash and
US100.cash under the protocol in `04`. Then run:

```
python3 apps/core/scripts/research/p912/ledger.py analyse
```

The decision is mechanical (tested). The rule allows one pre-declared
extension to 40 sessions per instrument if the result is INCONCLUSIVE.
