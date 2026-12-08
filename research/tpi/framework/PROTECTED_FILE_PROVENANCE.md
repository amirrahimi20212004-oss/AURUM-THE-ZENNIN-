# Protected 2022–2023 Files: Provenance Report (metadata only; 2026-11-18)

**Scope.** 10 CME mbp-1 files and 8 LSE tick files dated 2022–2023, found in `/home/user/aurum_data`.

**Method.** Only metadata was read:
* file names, sizes and modification times (`stat`);
* the JSON sidecar files written at download time;
* Aurum's own repository manifests, fetch logs, approval records, code and git history.

**Not done.** No protected file was opened, decoded, hashed or loaded, and none is used in the Stage I catalogue.
The catalogue loader refuses all 18 by name (`build_catalogue.guard`, tested).

**Correction to the architecture audit.** The quarantine folder holds **one** file, and it is a 2019 DEV file (the
partial piece from the E1 Stage-1 download incident). It is **not** protected. The audit's phrase "the quarantine
folder holds more" is withdrawn.

## 1. The 10 CME mbp-1 files (`databento/mbp-1/`)

| File | Window (UTC) | Size | File time (UTC) |
|---|---|---|---|
| NQ_mbp-1_1302_20220728T1330 | 2022-07-28 13:30–13:45 | 8.8 MB | 2026-11-08 05:57:43 |
| NQ_mbp-1_1366_20221028T1342 | 2022-10-28 13:42–13:45 | 1.2 MB | 05:57:48 |
| NQ_mbp-1_1419_20230118T1515 | 2023-01-18 15:15–15:45 | 8.8 MB | 05:58:11 |
| NQ_mbp-1_1419_20230118T1554 | 2023-01-18 15:54–16:00 | 1.8 MB | 05:58:59 |
| NQ_mbp-1_1490_20230501T1338 | 2023-05-01 13:38–14:05 | 11.4 MB | 05:59:20 |
| NQ_mbp-1_1490_20230501T1423 | 2023-05-01 14:23–14:25 | 0.6 MB | 05:59:24 |
| NQ_mbp-1_1490_20230501T1432 | 2023-05-01 14:32–14:40 | 3.1 MB | 05:59:30 |
| NQ_mbp-1_1490_20230501T1450 | 2023-05-01 14:50–15:20 | 10.5 MB | 05:59:54 |
| NQ_mbp-1_1490_20230501T1805 | 2023-05-01 18:05–18:35 | 5.0 MB | 06:00:00 |
| NQ_mbp-1_1644_20231212T1430 | 2023-12-12 14:30–14:45 | 6.6 MB | 06:00:07 |

| Question | Finding | Evidence |
|---|---|---|
| Source / vendor | **Databento**, dataset `GLBX.MDP3` (CME Globex), schema `mbp-1`, symbol `NQ.c.0` | `E1_PILOT_REPORT.md` §0; `E1_READINESS_REPORT.md` |
| Acquired | 2026-11-08, 05:57–06:00 UTC, by Aurum's gated fetcher (`research/two_model/e1/fetch.py`) as part of the E1 Stage-0 pilot | `e1/pilot_fetch_log.txt` lines 111–120; file times match |
| Purchased? | **Yes (paid).** Owner approval "Approve pilot (Recommended)", cap $2.70, approved 2026-11-08T05:44:34Z (`e1/APPROVAL_USED_pilot.json`). Official quotes for these 10 windows sum to **$0.507** of the $2.6857 pilot quote (`e1/e1_pilot_exact_quotes.jsonl`) | Approval file, quote file |
| Intended purpose | Pilot group **P-A**: "26 windows in the 12 sessions with held LSE ticks". The aim was to measure the free LSE tick tape against CME's true aggressor side (F0 signing accuracy), check pre-trade BBO semantics and LSE/CME 1m alignment. They were labelled split **VAL** at the time (2022–2023 was then Aurum's validation split; 2024–2026 was the holdout) | `E1_READINESS_REPORT.md` line 34; `e1_pilot_exact_windows.csv` (split = VAL); `pilot_select.py` |
| Previously used? | **Yes**, for microstructure and data-validity measurements, according to the reports: record counts and timestamp integrity (`held_pilot_windows_verified.csv`), and the pilot validity checks (`pilot_checks.py`). The pilot report states "No returns, exits or post-decision data were computed". Whether any reported pilot statistic pooled these VAL windows with DEV was not re-verified here; doing so would require reading derived outputs in detail | `E1_PILOT_REPORT.md`, `pilot_checks.py`, commit `1441667` |
| Git / manifest history | Window spec `e1_pilot_exact_windows.csv` and quotes committed in `67a1c06` (2026-11-08 05:38, *before* the download). Fetch log and verification in `1441667` (06:33). Final gate in `ac71f00` | `git log` |

## 2. The 8 LSE tick files (`tick/`)

| File | Session (UTC) | Size | Retrieved (sidecar) |
|---|---|---|---|
| NQ_tick_2022-01-06 | 14:30–21:00 | 2.5 MB | 2026-11-08 04:38:39Z |
| NQ_tick_2022-02-11 | 14:30–21:00 | 2.8 MB | 04:38:39Z |
| NQ_tick_2022-07-28 | 13:30–20:00 | 1.8 MB | 04:38:40Z |
| NQ_tick_2022-10-28 | 13:30–20:00 | 2.0 MB | 04:38:40Z |
| NQ_tick_2022-12-01 | 14:30–21:00 | 1.8 MB | 04:38:40Z |
| NQ_tick_2023-01-18 | 14:30–21:00 | 1.8 MB | 04:38:41Z |
| NQ_tick_2023-05-01 | 13:30–20:00 | 1.6 MB | 04:38:41Z |
| NQ_tick_2023-12-12 | 14:30–21:00 | 0.4 MB | 04:38:41Z |

| Question | Finding | Evidence |
|---|---|---|
| Source / vendor | **London Strategic Edge (LSE) Data API**, market `futures`, symbol `NASDAQ100`, timeframe `tick`. Each sidecar holds a SHA-256 equal to the vendor checksum | Sidecar `.json` files |
| Acquired | 2026-11-08 04:38:39–41Z by `research/two_model/src/profile_check.py` (it calls `lse3_fetch.export` and writes to `/home/user/aurum_data/tick`) | Script; sidecar times; commit `d3bdc39` (04:43) |
| Purchased? | **Free download** (LSE free plan), per Aurum's E1 documents, which describe the LSE tick tape as free (`E1_ZERO_COST_DIAGNOSTIC.md`). No purchase record exists. The plan tier at download time cannot be re-verified from metadata | Repo documents; no approval or spend file |
| Intended purpose | "Phase 8 follow-up F1": test how accurately the 1m uniform-in-range volume profile reproduces exact tick-built POC/VAH/VAL. The sample was 20 sessions drawn with seed 2026 from the **DEV+VAL** tradeable sessions, which is why 8 fall in 2022–2023 | `profile_check.py` docstring |
| Previously used? | **Yes**, for measurement and feasibility work, not outcome tests: `profile_check.py` (VA accuracy), `mechanism/tick_feasibility.py` (it globs all 20 tick days), `e1/pilot_select.py`, `pilot_checks.py`, `zero_cost_diag.py`, `zero_cost_diag2.py` | Code (grep), `OPTIONS_ORDERFLOW_MECHANISM_RESEARCH.md` §3.1 ("20 already-downloaded DEV/VAL sessions") |

## 3. Implications and uncertainty

1. **These are not unexplained files.** All 18 were acquired by Aurum on 2026-11-08 for documented measurement
   purposes. At that time 2022–2023 was a validation split, not the holdout.
2. **Exposure.** Under today's rule (2022+ protected), these sessions have **already been touched** for
   microstructure measurements:
   * the VA approximation check;
   * tick signing feasibility;
   * LSE/CME alignment.

   According to the reports, no return or trading outcome was computed on them. Those 5 sessions (2022-07-28,
   2022-10-28, 2023-01-18, 2023-05-01, 2023-12-12), plus the other 3 tick-only days, should be recorded as
   **microstructure-exposed** within the protected period. Any future use of 2022–2023 for validation should take this
   into account.
3. **Remaining uncertainty.**
   * Whether any published pilot or diagnostic statistic pooled these VAL windows with DEV ones.
   * The exact LSE plan tier at download.

   Neither can be settled without reading derived outputs or vendor account records, which this metadata-only audit
   did not do.
4. **Recommendation (owner decision).** Leave the files where they are; Stage I's loader refuses them. Optionally,
   move them to a clearly named `protected_2022plus/` folder so that no glob such as `tick_feasibility.py`'s
   `NQ_tick_*.parquet` picks them up again. **Not done here**, because moving files was not authorised.
