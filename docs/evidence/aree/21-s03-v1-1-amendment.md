# AREE S03 — Amendment v1 → v1.1 (input dependency only)

**Authority:** owner Decision A (2026-10-23) approved remedy R1 from `19`.
No guard exception was granted.

**Scope:** the daily inputs are reduced to the two series S03 reads.
**No scientific rule changes:**
- the hypotheses, thresholds and statistical methods are unchanged;
- so are the windows, partitions, falsifiers, costs and decision mapping.

**S03 v1 is preserved byte-identical and is never run.**

## 1. Pinned identities

| item | sha256 |
|---|---|
| v1 preregistration `14-s03-preregistration.md` (unchanged) | `95484c136cd3b97cba361fb49b27d8057799d128ddbeb238ff62c474aeec6a9e` |
| v1 runner `s03_month_end.py` (unchanged since freeze `1ca890d`) | `08a75554f576f97d1ad8e37e07f564b466e28f978c8862922134fff6e7f911d4` |
| **v1.1 runner** `s03_month_end_v1_1.py` | `a9cefec6348c0399e2fcaa9ca0345c6a16c482c8cd321af4aaffeb5ecd5b78ed` |
| **v1.1 input manifest** `s03_v1_1_input_manifest.json` (48 files) | `8f19e56fd8a0400551b3c0fcec38c9cbe1430959d54d6acdbc99f4ce4750a71c` |

**The v1.1 run refuses unless all of these hold:**
- `AREE_S03_V11_APPROVED` equals this amendment's sha256;
- this amendment contains the runner's own sha256, the manifest sha256
  and the v1 preregistration sha256;
- the v1 preregistration hash is unchanged;
- every input file matches the manifest, and none is missing (so no
  fetch can occur);
- guard2 allows every read.

## 2. What changed

| category | v1 | v1.1 |
|---|---|---|
| Daily signal inputs | `s02_month_end.load()`: SPY, TLT, QQQ, GLD total-return indices | **SPY, TLT only.** Per-series code identical to `s02_month_end.load()` |
| Futures and ETF intraday outcome data | ES.F and NQ.F 1m 2016–2022 (`aree_data.fetch`, family floor 2016); SPY and QQQ 1m 2008–2022 (`lse.load`) | **identical** (same calls, same ranges) |
| Statistics (`audit`, `analyse`, `status`, windows, HAC lag, α, costs, Holm, falsifiers, variants) | defined in v1 | **v1's own objects, imported.** None copied or redefined (test-enforced) |
| Results | `s03_results.json` | `s03_v1_1_results.json` (keys identical to v1's) |
| Integrity additions (no statistic affected) | — | guard2 on every read; manifest verification; amendment-hash approval |

## 3. Pre-run evidence (no outcome read)

1. **Only the intended dependency changed.** `test_aree_s03_v1_1.py`
   (6 tests) checks:
   - v1 is byte-identical to its freeze;
   - v1.1 defines none of the statistical functions or constants and
     calls v1's;
   - the inputs exclude GLD and QQQ daily (48 files);
   - the run refuses before loading anything without approval.
2. **Input equivalence:**
   - **(a)** On synthetic vendor rows, `load_daily()` reproduces
     `s02_month_end.load()`'s calendar and SPY/TLT series exactly, and
     reads only SPY and TLT.
   - **(b)** All 48 manifest hashes equal the manifest recorded before
     any v1.1 work (`s03_input_manifest.json`).
   - **(c)** The **v1.1 causality audit reproduces the frozen v1 audit
     exactly**: 3,577 days checked, 0 violations, 179 month-end days,
     2,324 control days.
3. **Guard and causality tests:** S03, S03 v1.1, guard2 and pilot
   suites, **71/71 pass**. Lint and typecheck are clean.
4. **guard2 on every v1.1 read:** all allowed, EXPLORATORY:

   | series | cells |
   |---|---|
   | ES.F, NQ.F intraday 2016–2022 | C04 |
   | SPY, QQQ intraday 2008–2022 | C04 |
   | SPY daily | C04, C09 |
   | TLT daily | C07, C09 |

   No RESERVED, CONSUMED, FORWARD or PROTECTED cell is touched.
5. **No reserve accessed.** Every year read is 2008–2022, inside
   `lse.guard`'s allowed range. No gold series is read.

## 4. Reporting declared before the run (not a rule change)

From `18` §7, restated here before any outcome exists. The frozen status
mapping (`v1.status`) is unchanged and decides the claims.

- **Large-effect screen.** For A1 on ES, report the one-sided 95% bound
  on the reversal magnitude:
  - in slope units, −β̂ + 1.645·SE;
  - converted to correlation units by the run's own ratio ρ̂/β̂.
  - Read it as "|ρ| ≥ 0.30 excluded" or "not excluded".
  - A NOT SUPPORTED A1 is **never** reported as "no effect".
- **Supporting views are not decisive:** NQ, SPY 2008–2022 and SPY
  2008–2015. SPY 2008–2015 is a sub-period of SPY 2008–2022, not
  independent of it.
- **Evidence ceiling: EXPLORATORY.** Every 2008–2022 US-index intraday
  window is SEEN (guard2 C04). Independent confirmation is forward-only.

## 5. Command (one execution, authorised by Decision A once §1–§3 hold)

```
cd apps/core/scripts/research/aree
AREE_S03_V11_APPROVED=<sha256 of this file> ../../../.venv/bin/python s03_month_end_v1_1.py run
```
