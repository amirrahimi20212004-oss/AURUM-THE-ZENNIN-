"""Hand-constructed tests of the v1.2 gate helpers (no generator statistics)."""
from sui1 import gates_v12 as GV


def T(cid, v, status, b):
    return dict(kind="TRANSITION", candidate_id=cid, version=v, status=status, b=b)


def test_terminal_integrity_detects_violations():
    ok = [T("a", 0, "CANDIDATE", 3), T("a", 1, "CONFIRMED", 5), T("b", 0, "CANDIDATE", 11), T("b", 1, "CENSORED", 12)]
    assert GV._terminal_integrity(ok) == 0
    assert GV._terminal_integrity(ok + [T("a", 1, "CENSORED", 12)]) >= 1      # confirmed then censored
    assert GV._terminal_integrity([T("c", 0, "CANDIDATE", 3)]) == 1           # no terminal
    assert GV._terminal_integrity([T("d", 0, "CANDIDATE", 3), T("d", 1, "CENSORED", 9)]) == 1   # censored before 12


def test_constructed_cases_match_frozen_rule():
    inv = {v: k for k, v in GV._MAP.items()}
    for raw, exp in GV.CASES:
        assert "".join(inv[c] for c in GV._confirm_seq([GV._MAP[x] for x in raw])) == exp


def test_derived_constants_loaded():
    assert 0 < GV.Q_UP < 1e-3 and 0.7 < GV.P4 < 0.76 and GV.C3 == 7
