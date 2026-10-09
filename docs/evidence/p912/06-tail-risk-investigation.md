# P912 Phase 5 — Tail-Risk Investigation

**Scripts:**
- `p912/ffill_audit.py` writes `ffill_audit.json`;
- `p912/repair.py` writes `repair_results.json`;
- `p912/tail.py` writes `tail_risk.json`.

## 1. The −3.49 R trade, traced

**The trade.** US500, 2015-08-24, the opening of the August 2015 flash
crash. P911's H1 trade record:
- direction short (the 09:30–09:35 move was down);
- entry at bar 5;
- stop distance 0.5 × D20 = 10.03 points;
- exit by "stop" after 7 bars;
- R = −3.464 gross, −3.492 base.

**The bars in P911's session.** HistData SPXUSD, measured clock, bar 0 =
09:30 ET:

| bar (ET) | open | high | low | close | in the raw file? |
|---|---|---|---|---|---|
| 0 (09:30) | 1857.50 | 1857.75 | 1850.00 | 1850.00 | yes |
| 1–4 (09:31–09:34) | … 1832.00 | … | … 1830.50 | 1836.25 | yes |
| **5–10 (09:35–09:40)** | **1836.25** | **1836.25** | **1836.25** | **1836.25** | **no: forward-filled by `tape.hd_sessions`** |
| 11 (09:41) | **1871.00** | 1878.25 | 1870.00 | 1877.75 | yes |

**What happened in the simulation:**
1. **Signal (bars 0–4):** real bars, computed correctly with no
   look-ahead.
2. **Entry (bar 5):** filled at **1836.25**, a price that **does not
   exist in the data**. It is the 09:34 close copied forward.
3. **Holding (bars 5–10):** fabricated flat bars, so no stop check could
   trigger on real prices.
4. **Exit (bar 11):** the first real bar opens 34.75 points above the
   fabricated entry. `sim.resolve` treats that as a gap-through stop and
   fills at the open.

**Classification:**

| candidate cause | verdict |
|---|---|
| genuine market gap or stop deterioration | **No.** The market traded continuously; six minutes are missing from the file |
| backtest fill assumption | **Yes.** Fills and stop checks on forward-filled bars |
| data defect | **Yes.** A vendor gap during the most violent open of the decade |
| event ordering | no; correct |
| risk sizing | no; R = stop_dist exactly |
| session or clock | no; the clock is verified for 2015 (`00`) |
| currency | n/a |

**Combined verdict: an implementation defect (forward-filled bars used
as executable prices) triggered by a data defect.** The trade is not
deleted or winsorised. It is reported here, and it is excluded only by
the outcome-independent session repair (01-B), along with every other
session that had a filled minute.

## 2. Scope of the defect in P911's H1 evidence

Each committed H1 trade was classified by where filled minutes fall
(`ffill_audit.json`):

| class | disc + val trades (sum of R) | holdout trades (sum of R) |
|---|---|---|
| clean: no filled minute while open | 3,110 (−3.1 R) | 1,573 (+73.7 R) |
| path: filled minutes while open | 545 (**+99.9 R**) | 58 (+11.9 R) |
| exit: filled exit bar | 9 (−1.1 R) | 1 (−1.4 R) |
| entry: filled entry bar | 1 (−3.5 R) | 0 |
| signal: filled signal bar | 0 | 1 (+1.2 R) |

**The trade-level split is outcome-dependent and therefore biased.**
- Winners are held to 15:55 and cross more gaps; stopped losers leave
  early.
- So "clean only" (−0.001 R before the holdout) **understates** H1 and
  is not used for decisions.
- The **session-level repair** (01-B, frozen before it ran) drops whole
  sessions that have any filled minute, whatever the trade did.

**Repaired H1** (`repair_results.json`; P911 rules, costs and status
rule unchanged):

| | P911 as committed | repaired |
|---|---|---|
| sessions US500 / US100, disc + val | 1,748 / 1,982 | **1,076 / 1,943** (US500 2015–18 loses most) |
| disc + val base R (t) | +0.025 (1.09) | **+0.046 (1.78)** |
| gross / conservative R | +0.050 / −0.000 | +0.070 / **+0.021** |
| holdout base R (t) | +0.052 (1.52) | +0.060 (1.71) |
| Holm p (discovery / validation) | 0.47 / 0.93 | 0.11 / 0.72 |
| mean excluding top 1% | −0.022 | **−0.003** |
| 2018 share of the summed R | 80% | **55%** |
| random direction p / day shift / midday | 0.011 / −0.032 / −0.014 | 0.009 / −0.024 / −0.008 |
| perturbation cells positive | 9 / 9 | 9 / 9 (1 cell t > 2) |
| GER40 transfer | +0.012 (t 0.45) | +0.036 (t 1.21) |
| status under P911's rule | INCONCLUSIVE | **INCONCLUSIVE** |

The 692 sessions dropped by the repair averaged **−0.066 R**. The
forward-fill defect was, on net, **hurting** H1, not flattering it. The
repair does **not** validate anything: the data were already seen, H1
still fails Holm, it still depends on its tail, and 2018 still carries
half of it.

## 3. Tail risk on the repaired trades (`tail_risk.json`, base costs, all periods)

**Per trade:**
- worst **−1.15 R**; none below −1.2 R;
- expected shortfall: −1.03 R at 5%, −1.04 R at 1%.

The stop does **not** guarantee −1 R. Gap-through fills reach −1.15 R in
this sample, and a live market can gap further than a minute bar shows.

**Per day.** US500 and US100 on the same day are one bet.
- worst day −2.18 R;
- 5% expected shortfall −2.05 R. Two simultaneous stop-outs are the
  common bad day.

**Streaks and drawdown:**
- longest losing streak: 12 trades / 10 days;
- maximum drawdown along the daily path: **43.4 R**, before the holdout.

**FTMO-style breaches on the realised path** (daily loss 3% of initial;
maximum loss 10%; risk r per trade on both instruments):

| r per trade | worst day | 3% daily breaches | 10% max-loss breaches (2015–2026) |
|---|---|---|---|
| 0.25% | −0.55% | 0 | 1 |
| 0.50% | −1.09% | 0 | **10** |
| 1.00% | −2.18% | 0 | **40** |

For comparison, the unrepaired P911 trades give one 3% daily breach at
1%: the artefact day, 2015-08-24, at −3.49%.

**Stop-slippage sensitivity.** Extra slippage on stop exits only:

| extra slippage | 0 bp | 2 bp | 5 bp | 10 bp | 20 bp |
|---|---|---|---|---|---|
| repaired mean R, all periods | +0.051 | +0.038 | +0.019 | **−0.013** | −0.078 |

## 4. Consequences

1. **The −3.49 R "tail" was not a market tail.** Repaired, H1's loss
   distribution is tight: about −1.0 to −1.15 R per trade.
2. **The binding risk is drawdown, not a single loss.** At 0.5–1% risk
   per trade on both indices, the historical path breaches a 10% maximum
   loss 10–40 times in 11.75 years. Only about 0.25% per trade, roughly
   0.5% per day, survives the path.
3. **Any future account simulation** must:
   - treat US500 and US100 as one risk unit;
   - use the strategy's own clustered losses;
   - assume stop slippage is unknown beyond what is measured. The edge
     is gone by about 10 bp of extra stop slippage.
