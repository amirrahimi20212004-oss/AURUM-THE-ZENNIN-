"""Evidence is read at a pinned commit, never from the working tree."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from aurum_video.adapters.base import ClaimBook, evaluate, recompute
from aurum_video.sources import EvidenceError, GitEvidence
from support import commit_all, git_repo


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, str]:
    r = git_repo(tmp_path)
    (r / "results.json").write_text(
        json.dumps({"a": {"n": 10, "e": 0.5}, "list": [1, 2]})
    )
    (r / "doc.md").write_text("intro\nthe edge breaks even at **1.87 bps** here\nend\n")
    # Importing this module would raise. The engine must read it without executing it.
    (r / "rules.py").write_text(
        'raise SystemExit("never import research code")\nTARGET = 10.0\nPUB = {"stop": "low"}\n'
    )
    return r, commit_all(r)


def test_pin_must_be_a_full_commit(repo: tuple[Path, str]) -> None:
    r, sha = repo
    with pytest.raises(EvidenceError, match="40-character"):
        GitEvidence(r, "t", sha[:12])


def test_reads_committed_bytes_not_the_working_tree(repo: tuple[Path, str]) -> None:
    r, sha = repo
    (r / "results.json").write_text(json.dumps({"a": {"n": 999}}))  # uncommitted edit
    ev = GitEvidence(r, "t", sha)
    value, ref = ev.json_at("results.json", "/a/n")
    assert value == 10
    assert ref.commit == sha and len(ref.blob_sha256) == 64


def test_missing_pointer_raises_never_defaults(repo: tuple[Path, str]) -> None:
    r, sha = repo
    with pytest.raises(EvidenceError, match="no key"):
        GitEvidence(r, "t", sha).json_at("results.json", "/a/missing")


def test_quotes_must_match_exactly_one_line(repo: tuple[Path, str]) -> None:
    r, sha = repo
    ev = GitEvidence(r, "t", sha)
    _line, ref = ev.text_line("doc.md", "**1.87 bps**")
    assert ref.pointer == "L2"
    with pytest.raises(EvidenceError, match="matches 0 lines"):
        ev.text_line("doc.md", "not there")


def test_constants_are_parsed_not_executed(repo: tuple[Path, str]) -> None:
    r, sha = repo
    ev = GitEvidence(r, "t", sha)
    value, ref = ev.python_constant("rules.py", "TARGET")
    assert value == 10.0 and ref.pointer == "code:TARGET"


def test_claim_book_derivations_are_recomputable(repo: tuple[Path, str]) -> None:
    r, sha = repo
    b = ClaimBook(GitEvidence(r, "t", sha))
    b.json("n", "n", "results.json", "/a/n")
    b.json("e", "e", "results.json", "/a/e")
    d = b.derive("ratio", "ratio", "e0 / n0", {"e0": "e", "n0": "n"})
    assert d.value == pytest.approx(0.05)
    assert recompute(d, b.claims) == d.value
    b.quote("doc", "doc", "doc.md", "**1.87 bps**", value=1.87)
    b.code("pub_stop", "stop", "rules.py", "PUB", "stop")
    assert b.claims["pub_stop"].refs[0].pointer == "code:PUB/stop"


def test_formula_language_is_arithmetic_only() -> None:
    assert evaluate("a / (a - b)", {"a": 2.0, "b": 1.0}) == 2.0
    with pytest.raises(EvidenceError, match="unsupported"):
        evaluate("__import__('os')", {})
