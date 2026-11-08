# Final Research Verdict — Two-Model NQ Reconstruction

Date 2026-11-08. Data: LSE Data 3.0 `futures/NASDAQ100` 1m, 2017-04 → 2026-11 (authenticated free plan, proxy-injected
key). Preregistration: commits `2066bcc` (FA/FB) and the N1 registry commit. No live trading, no purchases.

## Verdict

**Neither model, as reconstructed from the brief, shows credible evidence of an edge.** All 18 preregistered
hypotheses (A1–A4, B-A/B/Bt/E/F, and their N1 trader-era-scaled versions) fail the first gate: none has positive mean
net R in development data, and none beats matched random-entry controls. The untouched 2024–2026 holdout was
therefore **not opened**, and remains available for a future confirmatory test.

| Question | Answer | Strength of evidence |
|---|---|---|
| Model A: P(+1R before −1R) | 0.46–0.51 across variants (DEV), vs ≈0.49 for random entries under the same bracket | Measured, n = 344–1,126 per variant; the "edge" assumption of >50% is not supported |
| Model A: expectancy | −0.10R to −0.003R per trade (DEV, base costs); −0.09 to −0.01R (VAL) | No variant beats C-rand/C-time (Holm p = 1.0) |
| Model A: does the swing bias help? | No. A1 (with bias) −0.060R vs A4 (no bias) −0.011R | Point estimates go the wrong way |
| Model B: base price-structure signal | −0.13R (DEV), significantly **worse** than random (−0.06R); fading 60-minute extremes lost money in 2017–2021 | Strong (CI −0.17 to −0.09) |
| Model B: profile / TPO / failed-auction filters | No filter adds significant value over its own base signal; B-F (combined) is significantly harmful in DEV | Moderate |
| Model B: options, absorption, imbalance, replenishment | **BLOCKED**: no historical OI; no L3/trade-side data on the free plan | — |
| Execution realism | Results hold under zero, base and stressed costs, latency, ordering bounds and neighbouring parameters | PROVISIONAL (no bid/ask history) |
| Prop-firm lifecycle EV | Expected cash per attempt is below the zero-edge random baseline at every sizing; no account recommended | Rules UNVERIFIED (firm sites blocked) |

## What this does and does not show

* It shows that the **mechanically specified** versions of these models have no edge on 2017–2023 NQ data, with sample
  sizes that could have detected ≈0.1–0.15R per trade.
* It does **not** test the trader's discretion. The interview transcript was not available; "directional swing
  range", "sweepable level" and "discretionary runner" were replaced by explicit rules. A discretionary edge, if any,
  lies in judgement these rules do not encode.
* It does not test the components most often credited in such accounts — **options positioning and order-flow
  absorption**. Those are BLOCKED by data, not refuted.
* The 2024–2026 regime (closest to the trader's price level) is untested on purpose. Opening the holdout to look
  would destroy the only clean out-of-sample period.

## Highest-value next steps (ranked by information per cost)

1. **Get the interview transcript** and re-derive rules that may differ from this reconstruction (cost: none). Any new
   rule set must be preregistered and run on DEV/VAL first.
2. **Absorption/order-flow test (B-D)** needs **CME Group Lite** (paid — your decision). Caveat: L3 history starts
   2026-02 (~190 sessions), so it can only support an exploratory result, not a validated one.
3. **Options positioning (A5/B-C)** needs point-in-time open-interest history, which no LSE tier offers. A
   volume-at-strike proxy is possible from 2025-10 on the free plan but would be PROVISIONAL and short.
4. **Prop rule verification:** allow the chosen firms' official domains in the environment's network settings, then
   rerun `src/prop.py` with verified rules and fees. This only matters if a strategy first shows an edge.
5. **Holdout policy decision (owner):** keep it locked until a hypothesis passes G1–G3. Alternatively, consciously
   spend it on one pre-committed test of A1 and B-F in the trader's regime, accepting that it can never be reused.

## Reproduce

```
python3 research/two_model/src/lse3_fetch.py futures NASDAQ100 1m 2017-04-02 2021-12-31 <out>   # and 2022-01-01..2026-11-07
cd research/two_model/src && python3 -c "import pickle,numpy as np; from engine import Market; m=Market(); np.save('/home/user/aurum_data/bias.npy', m.bias_grid()); m.d=None; pickle.dump(m, open('/home/user/aurum_data/market.pkl','wb'))"
python3 run.py && python3 regime.py && python3 execution.py && python3 n1.py && python3 profile_check.py && python3 prop.py && python3 holdout.py && python3 report.py && python3 render_docs.py
python3 -m pytest -q ../tests
```

## Addendum 2026-11-08 — original interview supplied

The owner later supplied the interview (see ORIGINAL_INTERVIEW_RECONSTRUCTION_AUDIT.md). The results above are
**unchanged and remain valid for the hypotheses they tested**, but the audit shows those hypotheses were
**simplified substitutes**: both models lacked the trader's central component (QQQ options level; order-flow
absorption), Model A traded an undescribed long side, and Model B used an invented trigger and 50%-at-1R exits instead
of 80% at 4R. New preregistered interview-conforming skeletons (V2: short-only range-contained sweeps; failed
auctions with 80%-at-4R/VWAP exits) also fail G1. A zero-edge coin flip with the trader's Model A bracket and sizing
passes 12–30% of generic evaluations, so his reported ~4/10 is not distinguishable from no edge. The central
mechanisms remain **BLOCKED, not refuted**. All the data that could test them start inside the unopened holdout.
