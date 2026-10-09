# P911 — Cost and Execution Audit

## 1. What is measured and what is assumed

| item | status | value / source |
|---|---|---|
| commission, index CFDs | **published (FTMO)** | 0 (P910 symbol table) |
| financing | **not applicable** | flat before the close; no overnight position |
| spread at FTMO | **UNOBSERVED** | P910 could not access the free trial; still unobserved |
| spread, Dukascopy quoted (2015–16) | **measured on another dealer's feed** | median at the open + 5 / open + 90 / open + 150 / close − 5 minutes: US500 1.86 / 1.85 / 1.97 / 1.84 bp; US100 2.64 / 2.61 / 2.59 / 2.56 bp; GER40 0.92 / 0.92 / 0.92 / 0.93 bp. Feeds the conservative scenario |
| spread, LSE US500 CFD close window | **inherited measurement** (P904) | 0.262 bp round trip (NAS100 0.129). Feeds the optimistic scenario |
| slippage beyond the spread | **ASSUMED** | 0 / 0.5 / 1.0 bp on stop fills |
| HistData price series | bid only | used as the mid; costs are added as scenarios |

**No cost is labelled measured unless it was.** In particular, the
"base" scenario (1.0 bp round trip plus 0.5 bp of stop slippage) is an
**assumption** lying between two measurements on two different feeds.

## 2. Execution model checks (`sim.py`, tested)

- **One spread per round trip:** half on entry, half on exit. This is
  never double counted, unlike the P831 defect that P832 corrected.
- **Stops:**
  - triggered on the bar's low (long) or high (short);
  - filled at the stop or at a worse bar open (gap-through);
  - then pay half a spread plus stop slippage.
- **A bar that touches both stop and target resolves to the stop.**
- **Entries happen only at the open of the bar after the signal.** No
  fill can occur at a price that was not available after the signal.
- **R** is the executable entry minus the stop: the trade's initial
  monetary risk, including half a spread.
- **What minute bars can't show:** the intrabar path within a minute is
  unknown. The stop-first and gap-through conventions are the
  conservative resolution of that, and no ambiguous bar is excluded.

## 3. Cost sensitivity of the one positive candidate (H1)

| scenario | disc + val | holdout | all periods (exploratory) |
|---|---|---|---|
| gross | +0.050 R | +0.076 R | +0.058 R |
| optimistic (0.3 bp) | +0.044 | +0.070 | — |
| **base (1.0 bp + 0.5 bp on stops)** | **+0.025** | **+0.052** | **+0.034** |
| conservative (1.9 / 2.6 bp + 1.0 bp on stops) | **−0.000** | +0.023 | +0.007 |

**Cost as a share of the gross effect:**
- base: 50% before the holdout, 31% in the holdout;
- conservative: about 100% before the holdout.

**Break-even** (exploratory, all periods): about 2.4 × the base costs,
i.e. roughly 2.4 bp round trip plus 1.2 bp of stop slippage.

**The decisive unknown is FTMO's actual US500 and US100 spread at 09:35
ET.** That is the same unknown P910 could not close. It now has a
concrete use: a measured spread under about 1 bp keeps H1's point
estimate positive, while one near 2–2.5 bp erases it.

## 4. Tail and gap behaviour (H1)

- **Worst trade: −3.49 R.** That is a gap-through a 0.5 × D20 stop on a
  single minute bar.
- **1st percentile: −1.04 R.**
- **Implication for daily loss limits:** an intraday "1 R" stop is not
  a hard cap. A funded account must size for gap-through losses of
  several R.
- **Drawdown:** a maximum of 53.5 R (cumulative, both instruments)
  across a 736-date drawdown before the holdout.
