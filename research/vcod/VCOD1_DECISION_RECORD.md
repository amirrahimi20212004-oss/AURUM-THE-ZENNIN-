# VCOD-1: Owner Research Decision and Closure Record

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "VCOD-1 — Research Decision and Closure Instructions" |
| Decision basis | `VCOD1_STAGE0_2_DESIGN_REPORT.md` (commit `77e9ce1`) |
| Spend | £0 |
| Actions in this record | This file only, plus an in-place update of the `VCOD-1` row in `research/two_model/EXPERIMENT_REGISTRY.csv` (the ONZ closure precedent, commit `983dc78`) |
| Not done | No backtest, data download, protected-data access, model development, parameter optimisation, trading implementation, broker connectivity or paid service |

## 1. Decisions

| # | Item | Decision | Reason (owner) |
|---|---|---|---|
| D1 | **MMF-conditioned sizing** (H2/H3 as specified) | **NO-GO** | Validated MMF forecasts (T2/T3) are unavailable at the 16:00 entry. The available T1 forecast (close-to-close) does not match the overnight horizon. The MMF feature model underperformed its simpler benchmark (T1 −22.5% vs M3). No validated overnight downside-risk forecast exists |
| D1a | Replacement forecaster or alternative sizing scheme under VCOD-1 | **Not to be developed** | Owner instruction |
| D2 | **Plain overnight drift** (H1) | **HOLD** | Kept as a **hypothesis**, not an established tradable edge |
| D2a | Status of the 2017–2021 overnight results (AP-H15a `trades_long_night`) | **EXPLORATORY and PREVIOUSLY ACCESSED** | They must never be represented as independent confirmation |
| D2b | Further backtests or optimisation | **None** | Owner instruction |
| D3 | **Holdout classification: LSE 2024–2026** (`aurum_data/raw/NQ_1m_2022_2026.parquet`, 2024-01-01 → 2026-11-07 portion, and the derived `market.pkl` / `bias.npy`) | **PREVIOUSLY ACCESSED; outcome-analysis status UNVERIFIED** | Downloaded 2026-11-08; loaded by at least four scripts; structural statistics viewed; no access logs (design report §3) |
| D3a | Description | Must **not** be described as untouched or clean | — |
| D3b | Use | **Not** to be used for confirmatory testing | — |
| D3c | Replacement data / CME 2024–2026 download | **Not** without separate authorisation | — |
| D4 | **Economic feasibility (Stage 0)** | **UNRESOLVED** | Verified prop-firm fee, payout and holding-rule inputs are missing. No values are to be invented |
| D4a | MNQ survivability | **Not established** | A historical maximum drawdown below a nominal account loss limit does not show that MNQ is survivable |
| D5 | **Execution authorisation** | **NONE** | — |

## 2. Correction to the preserved design report

The design report is preserved byte-identical (hash below). One statement in it is **superseded** by D4a:

* §5.5 says "n_fixed = 1 MNQ every eligible night, the only size that §1.4 shows is survivable under a $2,000-type
  limit".
* §1.4 showed only that sizes **above** one MNQ would have exceeded such a limit on DEV-EXPLORED data. **It did not
  show that one MNQ is survivable.** The DEV path came within $130 of a $2,000 limit, and the DEV sample says nothing
  about future gaps.
* Under D4a, no contract size is established as survivable.

The report's other statements stand as audit findings.

## 3. Registry update

**Previous `VCOD-1` row, verbatim** (status and verdict fields; the other fields are unchanged):
* `status`: `DESIGN (Stage 0-2 audit; not implemented)`
* `verdict`: `HOLD (H1-only redesign pending owner inputs U-1..U-10); NO-GO for H2/H3 with MMF`
* `result_summary` (kept, with an appended note): "Stage 0 cannot be determined (no fee/payout/overnight-holding
  rules; DEV-explored worst night -348.7 pts, maxDD -934.8 pts per NQ -> <=1 MNQ under $2k max loss); Stage 1 MMF NOT
  SUITABLE (T2/T3 forecast 10:00-16:00 at 10:00, after a 09:30 exit; T1 close-to-close feature models failed -22.5%;
  no overnight forecaster validated); Stage 2 CME 2024-2026 NOT HELD, period UNCERTAIN (LSE copy on disk, structural
  stats viewed, no access logs, public trend knowledge)"

**New values:**

| Field | Value |
|---|---|
| `status` | `CLOSED-HOLD (owner decision 2026-11-19; no execution authorised)` |
| `verdict` | `MMF sizing: NO-GO; plain overnight drift: HOLD (hypothesis only; 2017-2021 results exploratory and previously accessed); holdout integrity: UNCERTAIN / PREVIOUSLY ACCESSED (LSE 2024-2026; outcome-analysis status unverified; not for confirmatory use); economic feasibility: UNRESOLVED (verified fee/payout/holding inputs missing; MNQ survivability not established); execution authorisation: NONE` |
| `result_summary` | Previous text + " [Owner decision 2026-11-19: see research/vcod/VCOD1_DECISION_RECORD.md; '<=1 MNQ' is an upper bound, not survivability]" |

## 4. Preserved artefacts (audit trail)

| File | SHA-256 | Status |
|---|---|---|
| `research/vcod/VCOD1_STAGE0_2_DESIGN_REPORT.md` | `ec9e6b9833acce58e8d6a554671bd4b9fdddb3897857521d1e7ca9445bb2345f` | Unchanged |
| `research/vcod/VCOD1_DEPENDENCIES.json` | `6d6e28a2d3bf0ef3bc40652a0c62b7827ff0974ce89278fc32614bc922bc105e` | Unchanged |
| `research/two_model/EXPERIMENT_REGISTRY.csv`, before this update | `933141eff95d59dfb012126fefd9a181a06073555236b6a895627bb2a69900c3` | Superseded by this commit; prior version in git at `77e9ce1` |

## 5. Standing restrictions for VCOD-1

No:
* backtests;
* new data downloads;
* protected-data access;
* new model development;
* parameter optimisation;
* trading implementation;
* broker connectivity;
* paid services.

Any further step needs separate, explicit authorisation.
