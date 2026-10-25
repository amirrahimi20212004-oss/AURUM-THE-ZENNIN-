"""Builders shared by the tests. Everything here is synthetic and says so."""

from __future__ import annotations

import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

from aurum_video.contract import (
    Candle,
    CandleSeries,
    Claim,
    DataOrigin,
    EvidenceRef,
    ExecutionKind,
    Field,
    Finding,
    Trade,
    TradeLedger,
    Unavailable,
    Verdict,
    VideoEvidence,
)
from aurum_video.story import SceneSpec, StorySpec

REF = EvidenceRef("test/repo", "0" * 40, "results.json", "0" * 64, "/x")
SIM = ExecutionKind.SIMULATED_EXECUTION


def claim(cid: str, value: float | str, kind: ExecutionKind = SIM) -> Claim:
    return Claim(cid, cid, value, kind, (REF,))


def evidence(*, profitable: bool = False, with_replay: bool = False) -> VideoEvidence:
    claims = {
        c.id: c
        for c in (
            claim("n", 1200),
            claim("share", 0.25),
            claim("exp", 0.05),
            claim("verdict", "no edge after costs", ExecutionKind.METHODOLOGY),
        )
    }
    fields: dict[str, Field] = {
        name: Unavailable(name, "synthetic test")
        for name in VideoEvidence.REQUIRED_FIELDS
    }
    candles: tuple[CandleSeries, ...] | Unavailable = Unavailable("candles", "none")
    trades: TradeLedger | Unavailable = Unavailable("trades", "none")
    if with_replay:
        series, ledger = fixture_series()
        candles, trades = (series,), TradeLedger(ledger, REF)
    return VideoEvidence(
        experiment_id="T001",
        title="Synthetic",
        source_commit="0" * 40,
        claims=claims,
        fields=fields,
        findings=(
            Finding("accounting", "an accounting fact", ("n",), "descriptive", 0.6),
            Finding("refuted", "looked real, was not", ("share",), "refuted", 0.99),
            Finding(
                "costs", "costs decide", ("exp",), "oos", 0.3, decides_verdict=True
            ),
        ),
        verdict=Verdict(
            claims["verdict"],
            profitable_edge=profitable,
            gates_passed=profitable,
            status="test",
        ),
        trades=trades,
        candles=candles,
        equity_curve=Unavailable("equity_curve", "none"),
        execution_kind=SIM,
    )


def spec(narration: str = "Of {n:,} trades, {share:.0%} hit the target.") -> StorySpec:
    return StorySpec(
        scenes=(
            SceneSpec(
                "hook_a",
                "hook",
                "hook",
                3.0,
                "Where is the money?",
                headline="Where?",
                finding="accounting",
            ),
            SceneSpec(
                "hook_r",
                "hook",
                "hook",
                3.0,
                "A fluke.",
                headline="Fluke",
                finding="refuted",
            ),
            SceneSpec(
                "res",
                "results",
                "exit_counter",
                4.0,
                narration,
                headline="HOW THEY ENDED",
                params={
                    "rows": [("TARGET", "n", "share", "green")],
                    "row_claims": ["n", "share"],
                    "footer_tpl": "of {n:,} trades",
                },
            ),
            SceneSpec(
                "replay",
                "results",
                "replay",
                4.0,
                "One trade.",
                headline="REPLAY",
                params={"requires": "replay"},
            ),
            SceneSpec(
                "tw_costs",
                "twist",
                "hook",
                4.0,
                "Costs decide.",
                headline="Costs decide.",
                finding="costs",
            ),
            SceneSpec(
                "tw_ref",
                "twist",
                "hook",
                4.0,
                "A fluke.",
                headline="A fluke.",
                finding="refuted",
            ),
            SceneSpec(
                "v",
                "conclusion",
                "verdict",
                3.0,
                "Verdict: {verdict}.",
                lines=("{verdict!c}.",),
                params={"status_tpl": "DISCOVERY ONLY"},
            ),
            SceneSpec(
                "end",
                "ending",
                "outro",
                3.0,
                "Send ideas.",
                headline="Ideas?",
                lines=("Send them.",),
                params={"source_tpl": "Evidence linked."},
            ),
        ),
        caption="{n:,} backtest trades.",
        hashtags=("#test",),
    )


# --- a synthetic tape with one long trade -------------------------------------------------

T0 = datetime(2024, 1, 2, 14, 30, tzinfo=UTC)
BAR = timedelta(minutes=5)


def bar(i: int, o: float, h: float, low: float, c: float) -> Candle:
    return Candle(T0 + i * BAR, BAR, o, h, low, c)


def fixture_series() -> tuple[CandleSeries, tuple[Trade, ...]]:
    """Opening bar up, entry at bar 1's open, stop at bar 0's low, target 2R,
    target reached in bar 4. Clearly a test fixture, not market data."""
    candles = (
        bar(0, 100.0, 101.0, 99.5, 100.8),
        bar(1, 100.9, 101.2, 100.4, 101.0),
        bar(2, 101.0, 101.6, 100.7, 101.4),
        bar(3, 101.4, 102.0, 101.1, 101.9),
        bar(4, 101.9, 103.9, 101.8, 103.5),
        bar(5, 103.5, 103.8, 103.0, 103.2),
    )
    entry, stop = 100.9, 99.5
    target = entry + 2 * (entry - stop)  # 103.7
    trade = Trade(
        symbol="FIXTURE",
        direction=1,
        entry_ts=candles[1].ts,
        entry_price=entry,
        stop=stop,
        target=target,
        exit_bar_ts=candles[4].ts,
        exit_price=target,
        exit_reason="target",
        r_multiple=2.0,
        kind=SIM,
    )
    return CandleSeries("FIXTURE", "5m", candles, DataOrigin.TEST_FIXTURE, None), (
        trade,
    )


def git_repo(tmp: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp)], check=True)
    for k, v in (("user.email", "t@example.invalid"), ("user.name", "test")):
        subprocess.run(["git", "-C", str(tmp), "config", k, v], check=True)
    return tmp


def commit_all(repo: Path, message: str = "c") -> str:
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True)
    out = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True
    )
    return out.stdout.decode().strip()
