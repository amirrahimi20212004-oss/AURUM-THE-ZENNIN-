# P912 — Reproducibility Manifest

## Commits

| step | commit |
|---|---|
| base: P911 final | `ece21acd8c5680cbcdc517c64885610aadee427d` |
| **P912 preregistration** (01, plus `repair.py`), before the repair ran and before any cost observation | **`b652c0c266776053cca738506ddb3ca4bc027bbc`** (2026-10-09T13:31:46Z) |
| P912 results, documents and tooling | the commit that adds this file |

## Environment

- Python 3.11.17 for the research scripts: standard library only.
- `apps/core/.venv` (Python 3.12) for pytest, ruff, black and mypy.
- **Not available here:**
  - a trading terminal or FTMO account (Phase 3 is blocked);
  - the LSE Vault;
  - Postgres.

## Data

| dataset | identity | use |
|---|---|---|
| HistData M1, SPXUSD / NSXUSD / GRXEUR, 2015 to 2026-09 | 60 zips; sha256 in `docs/evidence/p911/hd_manifest.json`; **all re-verified, 0 mismatches** | all H1 numbers |
| Dukascopy M1 BID, US500, 33 days in 2021 and 2024 (new) | `clock_raw_manifest.json` | clock verification only |
| Dukascopy cache 2015–16 (P911) | `docs/evidence/p911/raw_manifest.json` | the 2015 clock check (P911) |
| FTMO symbol table (P910) | `docs/evidence/p910/raw/ftmo_symbols_20261009T013702Z.json` | US500.cash / US100.cash specs |
| demo execution observations | **none** | — |

## Commands (from the repository root; P911's code is imported unchanged)

```
python3 apps/core/scripts/research/p912/reproduce.py        # reproduction.json (re-reads the holdout; logged)
python3 apps/core/scripts/research/p912/clock_verify.py     # clock_verification.json
python3 apps/core/scripts/research/p912/calendar_audit.py   # calendar_audit.json
python3 apps/core/scripts/research/p912/breakeven.py        # breakeven.json (P911 trades)
python3 apps/core/scripts/research/p912/ffill_audit.py      # ffill_audit.json
python3 apps/core/scripts/research/p912/repair.py           # repair_results.json (01-B, frozen)
python3 apps/core/scripts/research/p912/breakeven.py --repaired   # breakeven_repaired.json -> BE
python3 apps/core/scripts/research/p912/tail.py             # tail_risk.json
python3 apps/core/scripts/research/p912/ledger.py template  # empty ledger
python3 apps/core/scripts/research/p912/ledger.py analyse   # cost_results.json (INSUFFICIENT DATA until rows exist)
```

## Determinism

- `repair.py`, `tail.py`, `ffill_audit.py`, `breakeven.py` (both
  modes), `calendar_audit.py` and `clock_verify.py` were each re-run.
  Their outputs were byte-identical to the first run.
- `reproduction.json` contains its re-read timestamp, so a re-run
  differs only in that field.

## Output and code hashes (sha256)

| file | sha256 |
|---|---|
| `docs/evidence/p912/breakeven.json` | `346e0880e25e0a8063e5a38dfc54e7abaa8ca78d8676dcff069af00d054ff000` |
| `docs/evidence/p912/breakeven_repaired.json` | `4c48068df82570a3760cb8bbb206dd3b8dde584928ef87d2277fa1d970f687ee` |
| `docs/evidence/p912/calendar_audit.json` | `84d1d7b53cff57a53033bfe1b6a0ad382f0e3d266af4d816b9cc1aa8bfa0ec81` |
| `docs/evidence/p912/clock_verification.json` | `67946b2cf7ac2a5d036ba44596ff8c952cf27b0ff03aa2216ef1b6eda152fbf8` |
| `docs/evidence/p912/cost_results.json` | `6b8abf81679114788bc86dae69533a190d70fc3e91e8424ff6383d3fee1d04dc` |
| `docs/evidence/p912/ffill_audit.json` | `05a7ac294f9ae81c6d6e82f99bddba69cfffe7bb60078d29d0211f5c0cd4b042` |
| `docs/evidence/p912/repair_results.json` | `4fb6a797cb291ea97d882a742e440f506c61f9e63f2e5145ffa818c80bfd9d82` |
| `docs/evidence/p912/reproduction.json` | `6d1f7ebd7c2a57077103bda978b1d25306cf368d07fe88c3837c8ff93ef4248e` |
| `docs/evidence/p912/tail_risk.json` | `4fdfed46377cbb8115f2d79dd3a18f28b0c52e5fd4d3d9fa61ae74424a32a50a` |
| `docs/evidence/p912/00-p911-reproduction-and-clock-audit.md` | `ff9af9f58cb9c15519cb1e7ad7d6b97f1193f6ab7e2b14e51d96810b6e4c9ffe` |
| `docs/evidence/p912/01-preregistration.md` | `211a85a5f0eb8e01939766abdf7576e06a1a6ef8a8473060206ff433e0d5f877` |
| `docs/evidence/p912/02-cost-metric-audit.md` | `f41803dce422a9f239a66bdd27c922401f38c7744eaee44d2140cc9199d43cab` |
| `docs/evidence/p912/04-data-provenance-and-measurement.md` | `47f9746d8f3cf9ed79c8c5e299caf480e7c953680d43b72c5cea51043cbfa7c4` |
| `docs/evidence/p912/05-cost-feasibility-results.md` | `cc4e10c5ffbaca30c89038a1fb0cf583be822603accad73e707d1aa4d75973d8` |
| `docs/evidence/p912/06-tail-risk-investigation.md` | `04d98bbc7078bdb83823bfdb507f7e78efa02382b2770db87cd0a99ce53008ed` |
| `docs/evidence/p912/07-evidence-gate-and-next-step.md` | `41df2b5748554a9e3cb52d5fd2c940ca5708b46ed77283ae534093974f244a09` |
| `docs/evidence/p912/03-demo-execution-ledger.csv` | `bbc453af27212e358c11e7f8df97b596e32824adf58701f0c67ba8e21b191661` |
| `apps/core/scripts/research/p912/breakeven.py` | `ec835d585b91d8b982f958de1c221cb29cb75036daf9a5966b285e8531b2e253` |
| `apps/core/scripts/research/p912/calendar_audit.py` | `39a311cf1c815db4fc3630e7c0df6e42eb25ed739ce284cacfe57f9d99ce0749` |
| `apps/core/scripts/research/p912/clock_verify.py` | `546667c91854dd5f9918189f9528b956bc0b44bc69588f17b33d0e2dcbd543c8` |
| `apps/core/scripts/research/p912/costs.py` | `84cd7edee88ec2079ac1595b1f623f6e1ec00886e0bc23d922066a04a870c7d7` |
| `apps/core/scripts/research/p912/ffill_audit.py` | `758cfb0b61ef0fcb12bd11f97592ec81723bd1b4c08bb9258ddcd931a40d7394` |
| `apps/core/scripts/research/p912/ledger.py` | `5c34bd8cb50cf16140d250b393b62294411323605b840fedaed0440aa22faab4` |
| `apps/core/scripts/research/p912/repair.py` | `6b1f794c4d2bb37378f03223b5366d5b82cd3a083c9e410dab15a343958582bd` |
| `apps/core/scripts/research/p912/reproduce.py` | `cb9baf1b4b3883c60592c872cf7c694f062ec99ebc56d6c2487a39d2e2cd7021` |
| `apps/core/scripts/research/p912/tail.py` | `cf1c806e4223fc1a490e0f339afbb536763a2fe33bcb0838fa64561216a8b707` |
| `apps/core/tests/test_p912_opening_drift.py` | `535133c772b093dc2573cfe77c72d67f85cc27886405d5c628dc77d151f439d5` |
| `docs/evidence/p912/clock_raw_manifest.json` | `489b81cf008e6016e957b6f1e95fc36bc59289df9b4dadf76d46729d59005526` |

## Tests

**`apps/core/tests/test_p912_opening_drift.py`: 13 tests.**
- **Units:** bp, points and R conversions; one spread per round trip;
  commission once; slippage excluding the spread, with stop slippage
  separate.
- **Missing data:** UNKNOWN never becomes zero; MISSED and UNKNOWN rows
  are not counted as costs.
- **Thresholds:** pass, terminate, inconclusive and insufficient.
- **No promotion:** no decision label validates the edge or authorises a
  purchase.
- **No fabricated rows:** the committed ledger has no rows.
- **Time zones:** the signal helper maps 09:30 ET correctly in the
  US–EU DST gap week (MT5 server time Europe/Athens).
- **Tail preservation:** extreme losses survive the summary.
- **Evidence:** reproduction exact; repaired results recompute; the
  artefact trade is absent; break-even definitions hold.

**Results:** see below.

## Test results (2026-10-09, this environment)

| scope | result |
|---|---|
| `tests/test_p912_opening_drift.py` | **13 passed** |
| full `apps/core` suite (`pytest -q --continue-on-collection-errors -rN`) | **13,826 passed, 3,324 skipped, 0 failed**; 18 collection errors |
| `ruff`, `black`, `mypy` on the new test file and `scripts/research/p912` | clean |

**The 18 collection errors are an environment limit, not test
failures:** those modules connect to Postgres at import time, and there
is no database here. As recorded in P911: with Postgres down, JUnit or
`-ra` reporting makes pytest abort, so `-rN` without JUnit is used.
