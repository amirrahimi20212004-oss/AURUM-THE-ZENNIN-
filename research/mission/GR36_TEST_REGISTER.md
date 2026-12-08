# GR-36 Test Register (authoritative)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner Phase 8 direction A4 ("Maintain one authoritative GR-36 test register"); GR-36.c and S-2 in `GMI_GOVERNANCE_ADDENDUM_v2.md` |
| Version | 1 |
| Pinned at | Commit `5d8d021` contents (the ACI test files are unchanged since `688933a`) |
| Rule | This is the only list of the suites named by GR-36 and S-2. A change to a listed file, or to the list, is a governed change: a new register version with its own hashes, and the earlier version kept |

## Suites

| Suite | File | sha256 |
|---|---|---|
| INV-1 determinism | `research/aci/tests/test_inv1_determinism.py` | `3ea54143b3a4b9f3dc975dfd7d4719671fba0eb3fae95f1e76b892d518713860` |
| INV-2 availability | `research/aci/tests/test_inv2_availability.py` | `e81cb1b91d94b3fb482e82b98c6837ad08a13b0a8daaf044a0a43afe1de00f90` |
| INV-3 state persistence | `research/aci/tests/test_inv3_state_persistence.py` | `90d8c3636bbd43add5ff8005b73fcb0560adfbba5e552053afc2153b7055e8ab` |
| INV-4 duplicates | `research/aci/tests/test_inv4_duplicates.py` | `aca3a11cbdc065e5e7d169dfb40a1859328e1068b93b5cda96216a016d3da6e0` |
| INV-5 recovery | `research/aci/tests/test_inv5_recovery.py` | `b804f43bfba9774afc43af2ef9ca19b73a1cdf8f63e3d4487d135d72c0a48579` |
| INV-6 reprocessing | `research/aci/tests/test_inv6_reprocessing.py` | `ab268a76b031ee282aaf4a6059ab838a48b2f79a19fd60bc23b230b7d7eae65b` |
| INV-7 versioning | `research/aci/tests/test_inv7_versioning.py` | `8cad3c3f9da6a7b1019da7ac5a75171e14e5f0955b8e113118bf01ba29565c8d` |
| INV-8 revisions | `research/aci/tests/test_inv8_revisions.py` | `a7743ba065ac37fe9ddffe8a43c9ba3ec5348f38411ff07e10a8e5220f1d6db8` |
| INV-9 causal ordering | `research/aci/tests/test_inv9_causal_ordering.py` | `8621a11304153de1d5ddbaa83886ea2e25ba881eda612373d67915abd8a0b875` |
| Timestamp integrity | `research/aci/tests/test_timestamps.py` | `d7c3a98bc0e00d1c44176592308468bf03680a11d5029119ac624da44e572367` |
| Phase-1 ingestion integrity (includes the 5 mutation tests `test_mutant_*`) | `research/aci/tests/test_phase1_corrections.py` | `4c77bcd2d51e6fd700eaae44fd9105dc432e90d968ec11839166387aae44f479` |

## Support files (pinned because the suites depend on them)

| File | sha256 |
|---|---|
| `research/aci/tests/conftest.py` (GMI-1 isolation hook for the suite) | `3772483bfaaf91568b6c83655c4f96046299bcc37a967032dc7708827a06a889` |
| `research/aci/tests/fixtures.py` | `3ed940af9cd44cb541aa2d1fd18eb52e1c138e421a88b149942a8ff93bc78b70` |

## Command

`python3 -I -m pytest research/aci/tests`. The full directory also runs the analogue, memory and schema suites, which
are not GR-36 suites but must not be broken.
