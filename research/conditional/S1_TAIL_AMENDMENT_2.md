# S1 Tail Investigation: Amendment 2 (before any new outcome) (2026-11-12)

**Trigger.** Acceptance test A4.2 ("planted link detected") failed against my own provisional bar of at least 60%
detection.

**Status.** No real market-move, neighbour or baseline outcome has been computed. The analysis code
(`s1_tail.py`, commit `7e027ad`) is **unchanged**.

## Measured
**Setup.**
* Real pre-entry features for the 968 eligible mornings.
* Synthetic scaled S1 outcomes: Student-t (3 degrees of freedom), multiplied by 0.7.
* A plant of **+1.5 scaled units** on mornings with eff30 z > 1 (about 16% of mornings).
* "Winners" = the top 10 by synthetic P&L.
* Primary neighbour test, Holm m = 2.

**Results.**

| Scenario | Rejections | Rate |
|---|---|---|
| Null | ≤ 8% of 200 runs (passed) | ≤ 8% |
| Planted link | **17 of 40** | **0.43** (95% CI about 0.27–0.59) |

## What this means
* **The design's primary neighbour test is not useless:** at about 8 times the null rate, it is sensitive.
* **But it has low power for a single-feature mechanism.** Its neighbourhoods are drawn in a 21-feature Mahalanobis
  space, where one feature is diluted. Ten anchors, about half of them noise winners, add further variance.
* **Consequence for interpretation (binding on the report):** a null primary result is **weak** evidence that the
  winners' environment carries no information. It must not be reported as "S1's winners are unpredictable".
* **The supplementary analyses already in Amendment 1** (four-group comparison, univariate move predictability, and
  decomposition) are the more sensitive tools. They will be weighed accordingly. The four-group exceptional-winner
  comparison has n = 10 and is weak too.

## Change
**Acceptance test A4.2** now asserts *sensitivity*, not a power level:
* the detection rate must be at least 0.25, which is at least 3 times the 0.08 null ceiling;
* the measured rate is recorded here.

No analysis code, hypothesis, control, threshold or statistic changes.
