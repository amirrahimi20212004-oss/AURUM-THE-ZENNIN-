# SUI-2 Data Requirements (DESIGN ONLY; nothing downloaded or purchased)

## 1. Stages and data

| Stage | Data | Held? | Cost | Label |
|---|---|---|---|---|
| Synthetic gates | Generator (no market data) | n/a | £0 | — |
| Exploratory run (optional) | CME NQ 1m: `NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst` (`1aa81ebb…`), `NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst` (`ee2435ea…`) | Yes | £0 | **EXPLORATORY.** Used by SUI-1 D2 and inspected by GMI-1.5. SUI-2 was designed with that knowledge |
| Confirmatory | Data never used in SUI-1 / SUI-2 design (§3) | **No** | See §3 | CONFIRMATORY only if never inspected before the frozen run |
| Protected | CME / LSE 2022+ (VAL, holdout); the 18 contaminated files; LSE 2024–26 (PREVIOUSLY ACCESSED) | — | — | **Never used** |

## 2. Evidence sufficiency planning

**Basis.** D2 rates (OBSERVED-EXPLORED). Used **only for sample-size planning**, never for thresholds.

* Sufficiency rule: ≥ 100 CONFIRMED (resolvable) per type per segment.
* D2 confirmed rates per 100 evaluation sessions:

| Type | A | B | Sessions needed for 100 confirmed |
|---|---|---|---|
| C→E | 4.5 | 5.7 | ≈ 1,750–2,200 per segment |
| B→D | 10.8 | 10.4 | ≈ 930–960 per segment |
| N→E, E→N, D→B | **Unknown** | **Unknown** | No D2 rates. The trigger volume suggests N→E and E→N will be frequent: ≈ 1,000+ neutral-state triggers per segment in D2 |

* **Implication.** Even exploratory C→E characterisation may remain INSUFFICIENT_EVIDENCE within single held segments
  (1,571 / 1,143 sessions). Pooling segments must be pre-declared, never decided after seeing counts.

## 3. Confirmatory data options (owner decisions; none authorised)

| Option | What | Independence | Sufficiency | Cost / status |
|---|---|---|---|---|
| C-1 | Another CME equity-index future, 1-min, 2010–2021 (ES, RTY or YM; GLBX.MDP3 `ohlcv-1m`) | Different instrument; same era (correlated with NQ, never inspected by SUI) | ≈ 3,000 sessions | **Purchase; quote required.** Rough guide only: earlier NQ quotes were $9.05 (2010–16 all contracts) and $5.99 (2017–21 front). Not a quote |
| C-2 | Forward observation (new sessions after the freeze) | Fully independent | ~250 sessions per year. Slow (C→E would need years) | Needs a live feed (not set up; cost unknown) |
| C-3 | CME NQ 2022–2023 (VAL) | Protected; one-time confirmation budget | ~500 sessions | Not held; would consume the protected VAL; owner decision |
| C-4 | No confirmatory stage | — | — | SUI-2 stays EXPLORATORY |

**Recommendation.** C-1 is the smallest-cost route to independent evidence. It still needs a quote and approval.

## 4. Data handling requirements (unchanged)

* Frozen loader and guard only.
* Hashes verified before load.
* Isolation hook limited to pinned files.
* Large outputs outside git.
* No 2022+ data and no LSE data.
