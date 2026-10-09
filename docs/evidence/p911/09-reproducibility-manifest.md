# P911 — Reproducibility Manifest

## Environment

- Python 3.11.17 for the research scripts: standard library only.
- `apps/core/.venv` (Python 3.12) for pytest, ruff, black and mypy.
- Linux cloud container, 4 CPUs.
- **Unavailable here:**
  - the LSE Vault (no API key);
  - Postgres (DB-dependent tests cannot be collected or run);
  - the FTMO free trial (needs a user sign-up).

## Commits

| step | commit |
|---|---|
| preregistration, code and tests, before any return | `5cbcaffc15e2e6386a0dcb20e69555679a3e7fb2` (2026-10-09T12:33:38Z) |
| discovery + validation results, pre-holdout states | `5448495589685d1f1084cb4844a417329d3f302a` (12:35:59Z) |
| holdout run (once), final states, docs 04–09 | the commit that adds this file |

## Raw data (not committed; pinned by hash)

| source | files | manifest |
|---|---|---|
| HistData M1 ASCII: SPXUSD, NSXUSD, GRXEUR, 2015–2025 yearly and 2026-01…09 monthly | 60 zips | `hd_manifest.json` (sha256 per zip) |
| Dukascopy M1 BID and ASK, partial cache (2015-01…07, 2016-02) | 1,253 .bi5 files | `raw_manifest.json` (sha256 per file) |

The raw files are not redistributed: HistData states no licence, and
Dukascopy permits personal use. To reproduce, re-fetch with `hd_fetch.py`
and `fetch.py`, then compare against the manifests.

## Run order (from `apps/core/scripts/research/p911/`)

```
python3 hd_fetch.py                 # HistData zips -> scratchpad/hd, hd_manifest.json
python3 fetch.py 2015-01-01 2016-02-29   # Dukascopy sample (throttles; resumable)
python3 inventory.py                # 00-inherited-evidence-audit.json
python3 run.py audit                # data_audit.json        (no returns)
python3 run.py clock                # clock_audit.json       (no returns)
python3 clock_signatures.py         # clock_signatures.json  (no returns)
python3 register.py                 # 02-hypothesis-register.json
python3 run.py prehold              # results_prehold.json   (discovery + validation)
python3 decide.py prehold           # evidence_states_prehold.json
python3 run.py holdout              # results_holdout.json; refuses unless the prereg sha matches; logs holdout_lock.json
python3 decide.py final             # evidence_states.json (reruns the leakage tests first)
python3 explore.py                  # exploratory.json (labelled exploratory)
```

## Determinism

- **Re-running `run.py prehold` and `explore.py` reproduced
  `results_prehold.json` and `exploratory.json` byte for byte.**
  `evidence_states.json` was unchanged too; it was not regenerated.
- **The holdout ran exactly once** (`holdout_lock.json`: one entry,
  2026-10-09T12:36:07Z). It was not re-run to test determinism, because
  that would itself be a second look. It uses the same deterministic
  code path as `prehold`.
- `evidence_states*.json` record the git HEAD at decision time, so
  regenerating them after a later commit changes only that field.
- The test `test_committed_results_recompute` recomputes the headline
  means and SEs from the committed per-trade records.

## Output and code hashes (sha256)

| file | sha256 |
|---|---|
| `docs/evidence/p911/00-inherited-evidence-audit.json` | `9c3b25ec8cb371e2ae800283cebada6f93c580249ffa5dd64ddf3932638eff60` |
| `docs/evidence/p911/01-data-capability-audit.json` | `070aa637383cf5ad8baf736346d5505d5e1a7679eb3e2e7fd09d63f9fb6db935` |
| `docs/evidence/p911/02-hypothesis-register.json` | `d5ad37e55bb06a75e111b5029b3f6efc02cffed86aed664a169025be7f682c6b` |
| `docs/evidence/p911/clock_audit.json` | `1d2d6f48af164cb1f99aeb2082f351c92ad55d66f4afbff14e52c4a8ce7bda0f` |
| `docs/evidence/p911/clock_signatures.json` | `9fbd3337aa6a2cd6cbd4382806e4f4692123a3d9ad082b4ba072dc703933fb96` |
| `docs/evidence/p911/data_audit.json` | `1d480ddb6089e598656b6c27aa5a6aa977ad9199572c05b1605fc7ecf7afd038` |
| `docs/evidence/p911/evidence_states.json` | `94511fecf285ecaa9d3c263d96261eced967a7ce591cd708f861ed8d6fecae97` |
| `docs/evidence/p911/evidence_states_prehold.json` | `aedb145b947426c9f1b76f7035586d7c4bb54456ba0d46085119044545abb901` |
| `docs/evidence/p911/exploratory.json` | `41f0c19f60a4ea63bf64347bef3c0e89119803bf2e469ab08f9b53d71d92fdfd` |
| `docs/evidence/p911/hd_manifest.json` | `2426b60d98922147edf90efd956b97df08caaa874d6e2479ea4b521c154315ab` |
| `docs/evidence/p911/holdout_lock.json` | `9fe95c945fde9949d062963387cf9f96e90b0d11d99756a8ecb9fe4fbcb556f3` |
| `docs/evidence/p911/raw_manifest.json` | `ddfc267c4739f4998f9eb543e1eea7b491eb0627bf0f64dff2da2b36acbed2d2` |
| `docs/evidence/p911/results_holdout.json` | `39dec90044b7672878a6077167ac7ec964eaa334f8159fbb43925362b64245ba` |
| `docs/evidence/p911/results_prehold.json` | `60d1075c176bc7b5fbed880214359d531d77ba98168814fdca6f08a1774d86ee` |
| `docs/evidence/p911/00-inherited-evidence-audit.md` | `3c353b5a6bc24e5ee1ed64672b52cf229b64b52cabdce526f3559ed25f6165ab` |
| `docs/evidence/p911/01-data-capability-audit.md` | `0c3be2f7e7dc67c298fd53a4a8ba18887ca38099562bae10cf82bd1a761788da` |
| `docs/evidence/p911/02-hypothesis-register.md` | `3970dddc2b74c74f6bfc2b8fd2aa15fc74be2cf9e2876a0365541a1d4ed6b24c` |
| `docs/evidence/p911/03-preregistration.md` | `1823f7ce79055fff50996d6ace6d82b4f007210683ad8c5c7c7fbd1ffd54d430` |
| `docs/evidence/p911/04-experiment-results.md` | `0247d8639a6480be03c5d775d687105160875e4ddba1a961ecbed62c9283baf1` |
| `docs/evidence/p911/05-statistical-validation.md` | `f3a40e7ed4f744784dab00954d7070b72f08ca73b10ba3703bc6b108190056ef` |
| `docs/evidence/p911/06-cost-and-execution-audit.md` | `fd925b6ecff531d2f7ab8660eb38b14a5920761e8304c13edd4af19bf4060b08` |
| `docs/evidence/p911/07-funded-account-compatibility.md` | `63994a5dca0b387502f97947e8203d1279f1f2e3ac8a53b0ae2cfed7b6a4d68e` |
| `docs/evidence/p911/08-decision-and-next-milestone.md` | `a7af4f9049ac886a4f91dabb45172394654eaf363f7d2d8d525ee535943ba8b9` |
| `apps/core/scripts/research/p911/clock_signatures.py` | `0fe24d51bd3fda0c9403421132ab398d965d5cb2b92007fbf8c6ab7e5b915219` |
| `apps/core/scripts/research/p911/decide.py` | `f1dacc7440b51c9e906b563f052bcbabb1f40e861c36c4fdcce5d4de4da7bef9` |
| `apps/core/scripts/research/p911/explore.py` | `1da04cff5111993a4a33f298261dbdea1fb5de084e2d2a176eae15bba5994439` |
| `apps/core/scripts/research/p911/fetch.py` | `b2407159ba7fe5fdd66e70e2eff32f8d6a8cabff0b663c197b79a7d9f4e14a9e` |
| `apps/core/scripts/research/p911/hd_fetch.py` | `0d8035d03cbc01009b3dc4a7de365345b09f9251c9ba15de1c8d2a60ca23be64` |
| `apps/core/scripts/research/p911/inventory.py` | `8c15432cffe6422ea8b6a87fcd5ccff13dfda705e76c1dff57a4057d4427d193` |
| `apps/core/scripts/research/p911/register.py` | `6b77675548d078d2e326233fffbda0997afcf2f327a79ab3a2e1ea19805c2210` |
| `apps/core/scripts/research/p911/rules.py` | `5912309e4567d3f035690a2b67fb5d0517377715c40d88276acf3d2e519682b0` |
| `apps/core/scripts/research/p911/run.py` | `120a100f0af671183cf9f76ed3758843d4aecaf2d17c67a5e53a6ff91bd4bce4` |
| `apps/core/scripts/research/p911/sim.py` | `05474e043753a4547ad8b50dba5d85401a098b3ba740dbd122c3cc63e40f6d81` |
| `apps/core/scripts/research/p911/stats.py` | `eaddc6e6e5a68abd4220de6477915dece91e2d8ca91d860f8dc6efb0c7e37abe` |
| `apps/core/scripts/research/p911/tape.py` | `d52a8b626c3147f334735ddcec3de72710a2e76601278a654f19238fd2550547` |
| `apps/core/tests/test_p911_intraday.py` | `18cf0b05a93306967511bfa324574638976e4f5489f6e5b08a1e61359bbf5318` |

## Tests

**`apps/core/tests/test_p911_intraday.py`: 19 tests.**
- **Leakage:** future poisoning for every rule and perturbation; the
  truncated view; prior-only scales; the pre-holdout loader rejecting
  holdout dates.
- **Execution:** one spread per round trip; stop-first on ambiguous
  bars; gap-through fills; equivalence with `p818/engine.resolve`;
  cost-scenario ordering.
- **Statistics:** Holm; date clustering; the evidence-state rule.
- **Configuration:** prereg sha256 equals `run.PREREG_SHA`; frozen
  periods and grids.
- **Evidence chain:** inventory paths exist; three distinct mechanisms;
  committed results recompute.

**Results:** see the final section, written after the full suite ran.

## Test results (2026-10-09, this environment)

| scope | command | result |
|---|---|---|
| P911 + P910 tests | `pytest tests/test_p911_intraday.py tests/test_p910_capital_gate.py` | **38 passed** |
| leakage subset (rerun by `decide.py`) | `-k "view_refuses or ignore_the_future or scales_use_only or loader_rejects"` | **6 passed** |
| full `apps/core` suite | `pytest -q --continue-on-collection-errors -rN` | **13,813 passed, 3,324 skipped, 0 failed**; 18 collection errors |
| lint and types (new files) | `black --check`, `ruff check`, `mypy` on the P910/P911 tests and `scripts/research/p911` | clean |

**Environmental blockers, not test failures.**
- **18 modules connect to Postgres at import time** (e.g.
  `test_portfolio_*`, `test_research_validation_science_*`). They cannot
  be collected without a database, and the conftest allowlist does not
  cover them.
- **The conftest's skip "safety net" crashes pytest's JUnit writer and
  its `-ra` skip summary** (`assert isinstance(report.longrepr, tuple)`)
  whenever Postgres is down.
  - A run with `--junitxml` therefore **aborts at about 25%**, after
    4,418 tests.
  - The run above avoids both, so every collected test executes.
  - **Correction:** P910's session summary reported "4,418 tests,
    0 failures" for the full suite. That number came from such an
    aborted JUnit run. The complete count is the one above.
