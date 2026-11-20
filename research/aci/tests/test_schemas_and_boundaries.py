import ast
from pathlib import Path

import pytest
from aci.schemas import (AnalogueResult, DerivedRecord, Fact, FindingRecord, InterpretationRecord, RESERVED_GMI3,
                         SchemaError)
from aci.store import FactStore, ProtectedPeriodError

ACI = Path(__file__).resolve().parents[1]
SRC = [p for p in ACI.rglob("*.py") if "tests" not in p.parts]


def test_measurement_cannot_precede_event_but_schedule_can():
    with pytest.raises(SchemaError):
        Fact("s", "bar", "k", 10, 9, 1, "MEASUREMENT", {}).validate()
    Fact("s", "fomc", "k", 10, 5, 1, "SCHEDULE", {}).validate()


def test_fact_cannot_be_interpreted():
    with pytest.raises(SchemaError):
        Fact("s", "x", "k", 1, 1, 1, "MEASUREMENT", {}, label="INTERPRETED").validate()


def test_derived_record_refuses_predictive_fields():
    for key in ("forecast", "p_up", "signal", "buy"):
        with pytest.raises(SchemaError):
            DerivedRecord("s", "v", 1, {key: 1}, "h").validate()


def test_interpretation_numbers_forbidden_and_findings_cannot_cite_it():
    with pytest.raises(SchemaError):
        InterpretationRecord("t", {"confidence": 0.9}, "m", "h", "FORWARD").validate()
    with pytest.raises(SchemaError):
        FindingRecord("f", "REGISTRY_ROW", "e", "", "", "", "", "", "", "", 0, "", ("interpretation:abc",)).validate()


def test_analogue_result_is_descriptive_only():
    with pytest.raises(SchemaError):
        AnalogueResult(0, "OK", (), 0.0, {}, {}, False, None, None, 0, predictive_status="REGISTERED_MODEL").validate()


def test_protected_period_refused():
    with pytest.raises(ProtectedPeriodError):
        FactStore().add(Fact("s", "bar", "k", 1_640_995_200 * 10**9, 1_640_995_200 * 10**9, 1, "MEASUREMENT", {}))


def test_gmi3_record_types_absent_and_no_market_data_paths():
    for p in SRC:
        tree = ast.parse(p.read_text())
        names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.ClassDef, ast.FunctionDef))}
        assert not names & set(RESERVED_GMI3), p
        assert "aurum_data" not in p.read_text(), p
        mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        mods |= {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        assert not mods & {"databento", "requests", "urllib.request", "anthropic"}, p
