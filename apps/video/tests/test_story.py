"""Storyboards: selection rules and the guardrails."""

from __future__ import annotations

from dataclasses import replace

import pytest

from aurum_video import guardrails, story
from aurum_video.story import SceneSpec
from support import evidence, spec


def test_numbers_come_from_claims() -> None:
    board = story.build(evidence(), spec(), "standard")
    res = next(s for s in board.scenes if s.spec.id == "res")
    assert res.narration == "Of 1,200 trades, 25% hit the target."
    assert set(res.claims) >= {"n", "share"}


def test_a_typed_digit_is_rejected() -> None:
    bad = spec("Of 1,200 trades, {share:.0%} hit the target.")
    problems = guardrails.lint_literal_digits(bad)
    assert problems and "use a claim" in problems[0].rule


def test_refuted_findings_may_not_lead_and_the_verdict_finding_twists() -> None:
    board = story.build(evidence(), spec(), "standard")
    assert board.hook_finding == "accounting"  # not the more surprising refuted one
    assert board.twist_finding == "costs"  # decides the verdict, beats surprise
    assert [s.spec.role for s in board.scenes][-2:] == ["conclusion", "ending"]


def test_replay_scene_dropped_without_candles_and_kept_with_them() -> None:
    without = story.build(evidence(), spec(), "standard")
    assert "replay" not in [s.spec.id for s in without.scenes]
    assert any("replay skipped" in line for line in without.selection_log)
    with_data = story.build(evidence(with_replay=True), spec(), "standard")
    assert "replay" in [s.spec.id for s in with_data.scenes]


def test_board_without_verdict_is_refused() -> None:
    s = spec()
    no_verdict = replace(s, scenes=tuple(x for x in s.scenes if x.role != "conclusion"))
    with pytest.raises(ValueError, match="verdict"):
        story.build(evidence(), no_verdict, "standard")


def test_narration_stretches_scenes_to_fit_speech() -> None:
    board = story.build(evidence(), spec(), "standard", narration_seconds={"res": 9.0})
    res = next(s for s in board.scenes if s.spec.id == "res")
    assert res.duration >= 9.0
    starts = [s.start for s in board.scenes]
    assert starts == sorted(starts)


@pytest.mark.parametrize(
    "text",
    [
        "This strategy is guaranteed to work.",
        "Risk-free returns.",
        "It proves the edge.",
        "This is a profitable strategy.",
        "We made money on this trade.",
        "Check my account.",
    ],
)
def test_guardrails_reject(text: str) -> None:
    assert guardrails.lint_text("x", text, evidence())


@pytest.mark.parametrize(
    "text",
    [
        "Not profitable after costs.",
        "Simulated. Not live trading.",
        "The edge fails after costs.",
        "Discovery only.",
    ],
)
def test_guardrails_allow_honest_negations(text: str) -> None:
    assert guardrails.lint_text("x", text, evidence()) == []


def test_profit_language_allowed_only_when_gates_passed() -> None:
    assert (
        guardrails.lint_text("x", "A profitable rule.", evidence(profitable=True)) == []
    )


def test_full_check_on_a_clean_board() -> None:
    s = spec()
    board = story.build(evidence(), s, "standard")
    assert guardrails.check(board, s, evidence()) == []


def test_scene_claim_ids_cover_params() -> None:
    sc = SceneSpec(
        "a",
        "results",
        "x",
        1.0,
        "{n}",
        params={"bar_claim": "share", "rows_claims": ["exp"], "t_tpl": "{verdict}"},
    )
    assert sc.claim_ids() == ["n", "verdict", "share", "exp"]
