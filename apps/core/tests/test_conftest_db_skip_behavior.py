"""Proves Milestone 15 Part A's two-layer DB-dependent test skip
mechanism (`conftest.py`) actually behaves as designed, using pytest's
own `pytester` plugin to run isolated, throwaway pytest sessions rather
than touching the real suite or a real Postgres connection. Imports the
real hook functions by reference (never a reimplementation), so these
tests prove the actual production hooks, not a copy of them.
"""

import sys
from pathlib import Path

import pytest

import conftest as real_conftest

pytest_plugins = ["pytester"]

_TESTS_DIR = str(Path(real_conftest.__file__).parent)

_ALIAS_MODULE_NAME = "_aurum_real_conftest_under_test"
"""`pytester.runpytest()` runs the isolated session in-process (shared
`sys.modules`), but its own throwaway `conftest.py` is also imported
under the bare name `"conftest"` — the same name this outer, already-
imported module already occupies in `sys.modules`, which would make
`from conftest import ...` inside the isolated file try to import
itself mid-initialization. Registering the already-imported real module
under this second, collision-free alias lets the isolated conftest
import the *exact same object* `monkeypatch.setattr` below patches,
without re-executing the file as a fresh, second module instance."""
sys.modules[_ALIAS_MODULE_NAME] = real_conftest


def _isolated_conftest_importing_real_hooks() -> str:
    return (
        f"import {_ALIAS_MODULE_NAME} as _real\n"
        "pytest_collection_modifyitems = _real.pytest_collection_modifyitems\n"
        "pytest_runtest_makereport = _real.pytest_runtest_makereport\n"
    )


def test_safety_net_converts_an_unclassified_db_error_to_a_clean_skip(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A test file NOT in `_DB_DEPENDENT_FILES` that genuinely raises a
    Postgres connection error must still be reported as skipped, not a
    raw failing traceback — this is the exact gap the audit found."""
    monkeypatch.setattr(real_conftest, "_postgres_is_reachable", lambda: False)
    pytester.makeconftest(_isolated_conftest_importing_real_hooks())
    pytester.makepyfile(
        test_some_new_db_dependent_file_nobody_remembered_to_list="""
        from sqlalchemy.exc import OperationalError
        def test_hits_the_database():
            raise OperationalError("connect", {}, Exception("connection refused"))
        """
    )
    result = pytester.runpytest()
    result.assert_outcomes(skipped=1)


def test_safety_net_never_fires_when_postgres_is_reachable(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The safety net must never mask a genuine bug (a real
    `OperationalError` raised for some other reason) once Postgres is
    confirmed reachable — it only ever softens the already-confirmed
    "Postgres is down" scenario."""
    monkeypatch.setattr(real_conftest, "_postgres_is_reachable", lambda: True)
    pytester.makeconftest(_isolated_conftest_importing_real_hooks())
    pytester.makepyfile(
        test_some_file="""
        from sqlalchemy.exc import OperationalError
        def test_raises_an_operational_error_for_an_unrelated_reason():
            raise OperationalError("connect", {}, Exception("connection refused"))
        """
    )
    result = pytester.runpytest()
    result.assert_outcomes(failed=1)


def test_allowlisted_file_is_preemptively_skipped_without_executing_its_body(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The primary layer: a file already named in `_DB_DEPENDENT_FILES`
    is skipped at collection time, before its body ever runs (proven
    here by a body that would otherwise fail). Uses a synthetic basename
    injected into a monkeypatched copy of the set, rather than a real
    entry (e.g. `test_marketdata_ingestion.py`) — reusing a real
    production basename here would collide, when this file runs as part
    of the *outer* full suite, with that real file already imported
    earlier in the very same process under the identical bare module
    name (no `tests/__init__.py` package marker exists)."""
    synthetic_name = "test_this_is_a_synthetic_allowlist_probe_file.py"
    monkeypatch.setattr(real_conftest, "_DB_DEPENDENT_FILES", {synthetic_name})
    monkeypatch.setattr(real_conftest, "_postgres_is_reachable", lambda: False)
    pytester.makeconftest(_isolated_conftest_importing_real_hooks())
    pytester.makepyfile(
        **{
            synthetic_name[
                :-3
            ]: """
            def test_something():
                assert False, "this body must never actually execute"
            """
        }
    )
    result = pytester.runpytest()
    result.assert_outcomes(skipped=1)


def test_non_db_test_is_unaffected_by_either_layer(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A plain, non-DB test must run and pass normally regardless of
    Postgres reachability — neither layer should ever touch it."""
    monkeypatch.setattr(real_conftest, "_postgres_is_reachable", lambda: False)
    pytester.makeconftest(_isolated_conftest_importing_real_hooks())
    pytester.makepyfile(
        test_pure_unit="""
        def test_arithmetic():
            assert 1 + 1 == 2
        """
    )
    result = pytester.runpytest()
    result.assert_outcomes(passed=1)


def test_every_currently_listed_file_actually_exists_on_disk() -> None:
    """Guards the other direction of drift: a stale allowlist entry for
    a file that was since renamed/removed would silently no-op forever."""
    missing = sorted(
        name
        for name in real_conftest._DB_DEPENDENT_FILES
        if not (Path(_TESTS_DIR) / name).is_file()
    )
    assert missing == []
