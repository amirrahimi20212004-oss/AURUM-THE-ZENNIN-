from __future__ import annotations

from pathlib import Path

from aurum_video.catalogue import scan_ref
from support import commit_all, git_repo


def test_readiness_is_decided_by_committed_files(tmp_path: Path) -> None:
    r = git_repo(tmp_path)
    ev = r / "docs" / "evidence"
    # an experiment with results and a verdict but no adapter
    (ev / "x1").mkdir(parents=True)
    (ev / "x1" / "00-x1.md").write_text(
        "# X1 — VWAP fade\n\n**Verdict.** NO-GO after costs.\n"
    )
    (ev / "x1" / "results.json").write_text("{}")
    # a ledger with outcomes but no prices
    (ev / "x2").mkdir()
    (ev / "x2" / "00-x2.md").write_text("# X2\n\n**Answer.** inconclusive.\n")
    (ev / "x2" / "trades.csv").write_text(
        "date,direction,exit_reason,r\n2024-01-02,1,stop,-1\n"
    )
    # a header-only ledger is a template, not evidence
    (ev / "x3").mkdir()
    (ev / "x3" / "00-x3.md").write_text("# X3\n")
    (ev / "x3" / "ledger.csv").write_text(
        "session_date,direction,exit_kind,entry_fill_ts_utc\n"
    )
    # candles plus a timestamped ledger: replay possible, once someone writes an adapter
    (ev / "x4").mkdir()
    (ev / "x4" / "00-x4.md").write_text("# X4\n\n**Verdict.** rejected.\n")
    (ev / "x4" / "bars.csv").write_text(
        "ts,open,high,low,close\n2024-01-02T14:30:00Z,1,2,0.5,1.5\n"
    )
    (ev / "x4" / "trades.csv").write_text(
        "entry_ts,direction,exit_reason\n2024-01-02T14:35:00Z,1,stop\n"
    )
    sha = commit_all(r)

    found = {e.experiment: e for e in scan_ref(r, "t", sha)}
    assert found["X1"].readiness == "NEEDS_ADAPTER"
    assert "vwap" in found["X1"].topics and "failed hypothesis" in found["X1"].topics
    assert found["X2"].readiness == "LEDGER_NO_PRICES" and not found["X2"].replay
    assert found["X3"].ledger == [] and found["X3"].readiness == "NOT_READY"
    assert found["X4"].replay is True
    assert (
        found["X4"].readiness == "NEEDS_ADAPTER"
    )  # replay-ready data is not enough without an adapter
