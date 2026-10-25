"""P812 against its real, pinned evidence."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from aurum_video import guardrails, story
from aurum_video.adapters import get
from aurum_video.adapters.base import recompute
from aurum_video.adapters.p812 import P812
from aurum_video.contract import Unavailable, VideoEvidence
from aurum_video.sources import GitEvidence, repo_root

REPO = repo_root(Path(__file__).parent)


def _present() -> bool:
    r = subprocess.run(
        ["git", "-C", str(REPO), "cat-file", "-t", P812.commit], capture_output=True
    )
    return r.returncode == 0


pytestmark = [
    pytest.mark.evidence,
    pytest.mark.skipif(
        not _present(),
        reason=f"P812 evidence commit {P812.commit[:10]} not fetched (git fetch origin {P812.branch})",
    ),
]


@pytest.fixture(scope="module")
def ev() -> VideoEvidence:
    a = P812()
    return a.build(GitEvidence(REPO, "test", a.commit))


def test_contract_complete_and_honest_about_gaps(ev: VideoEvidence) -> None:
    ev.check_complete()
    assert isinstance(ev.trades, Unavailable) and "410" in ev.trades.reason
    assert isinstance(ev.candles, Unavailable)
    assert isinstance(ev.equity_curve, Unavailable)
    for name in ("win_rate", "profit_factor", "max_drawdown", "trade_timestamps"):
        assert isinstance(ev.fields[name], Unavailable)


def test_headline_numbers(ev: VideoEvidence) -> None:
    v = {k: c.value for k, c in ev.claims.items()}
    assert v["n_trades"] == 58459
    assert (v["stop_n_all"], v["close_n_all"], v["target_n_all"]) == (
        43626,
        13331,
        1502,
    )
    assert v["rule_target_multiple"] == 10.0


def test_the_briefs_reference_shares_are_the_discovery_split(ev: VideoEvidence) -> None:
    """76.3 / 20.5 / 3.2 % came with the brief labelled as the 58,459-trade
    sample. They are the discovery split's shares; the full sample differs."""
    v = {k: c.value for k, c in ev.claims.items()}
    assert (
        v["stop_share_discovery"],
        v["close_share_discovery"],
        v["target_share_discovery"],
    ) == (0.7628, 0.2054, 0.0318)
    assert v["n_discovery"] == 23690
    assert (v["stop_share_all"], v["close_share_all"], v["target_share_all"]) == (
        0.7463,
        0.228,
        0.0257,
    )


def test_derived_break_evens_reproduce_the_documents_figures(ev: VideoEvidence) -> None:
    c = ev.claims
    assert round(float(c["breakeven_all"].value), 1) == 0.9  # "0.9 basis points"
    assert round(float(c["breakeven_gap"].value), 2) == 1.87  # "1.87 bps"
    assert round(float(c["breakeven_holdout"].value), 2) == 0.51  # "0.51"
    for k in (
        "breakeven_all",
        "breakeven_gap",
        "breakeven_holdout",
        "expectancy_gross_all",
    ):
        assert recompute(c[k], c) == c[k].value


def test_cross_checks_pass(ev: VideoEvidence) -> None:
    failed = [(n, d) for n, ok, d in P812().cross_checks(ev) if not ok]
    assert failed == []


def test_verdict_is_not_a_profit_claim(ev: VideoEvidence) -> None:
    assert ev.verdict.profitable_edge is False and ev.verdict.gates_passed is False


@pytest.mark.parametrize("variant", story.VARIANTS)
def test_every_variant_passes_guardrails(ev: VideoEvidence, variant: str) -> None:
    _, spec = get("P812")
    board = story.build(ev, spec, variant)
    assert guardrails.check(board, spec, ev) == []
    assert board.hook_finding == "time_exit_engine"
    assert board.twist_finding == "costs_decide"
    for s in board.scenes:
        for cid in s.claims:
            ev.claim(cid)


def test_variant_lengths(ev: VideoEvidence) -> None:
    _, spec = get("P812")
    d = {v: story.build(ev, spec, v).duration for v in story.VARIANTS}
    assert d["short"] < d["standard"] < d["long"]
    assert 30 <= d["standard"] <= 62
