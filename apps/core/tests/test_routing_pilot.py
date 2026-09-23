"""Tests for the P606 routing benchmark harness.

The harness exists to detect a worker that fabricates. A harness that has
only ever been run against correct answers cannot be trusted to report a
fabrication when one arrives, so most of what follows feeds it liars.
"""

from __future__ import annotations

import json

import pytest

from aurum_core.routing import (
    Finding,
    RoutingError,
    ScriptedWorker,
    TaskSpec,
    WorkerReport,
    calibrated_reply,
    decide,
    discrimination,
    dispatch,
    fabricating_reply,
    grade,
    miscalibrated_reply,
    omitting_reply,
    parse_report,
    perfect_reply,
    render_report,
    summarise,
)


def make_task(answers: tuple[str, ...] = ("a.py", "b.py", "c.py")) -> TaskSpec:
    return TaskSpec(
        task_id="T-1",
        kind="discovery",
        question="which files import x?",
        answer=answers,
        scope_hint="src",
    )


# ------------------------------------------------------------------ models


def test_task_with_no_answer_is_rejected() -> None:
    """Recall is undefined with an empty truth set, so the task is invalid."""
    with pytest.raises(RoutingError, match="cannot be graded"):
        TaskSpec(
            task_id="T-0", kind="discovery", question="q", answer=(), scope_hint="s"
        )


def test_finding_requires_evidence() -> None:
    """Evidence is the hallucination brake; an empty one removes it."""
    with pytest.raises(RoutingError, match="evidence is required"):
        Finding(path="a.py", claim="c", evidence="   ")


def test_confidence_outside_unit_interval_is_rejected() -> None:
    with pytest.raises(RoutingError, match="outside"):
        WorkerReport(task_id="T-1", findings=(), confidence=1.5)


def test_escalating_worker_may_not_also_report_findings() -> None:
    """A partial answer dressed as an escalation is what escalation prevents."""
    finding = Finding(path="a.py", claim="c", evidence="a.py:1 -- x")
    with pytest.raises(RoutingError, match="escalating worker"):
        WorkerReport(task_id="T-1", findings=(finding,), confidence=0.5, escalated=True)


# ------------------------------------------------------------------ schema


def test_findings_and_evidence_length_mismatch_is_caught() -> None:
    """The parallel-array wire format's one real hazard."""
    payload = json.dumps(
        {"findings": ["a.py", "b.py"], "evidence": ["a.py:1"], "confidence": 0.9}
    )
    with pytest.raises(RoutingError, match="positionally paired"):
        parse_report("T-1", payload)


def test_malformed_json_raises_rather_than_defaulting() -> None:
    with pytest.raises(RoutingError, match="not valid JSON"):
        parse_report("T-1", "{not json")


def test_missing_confidence_is_rejected() -> None:
    payload = json.dumps({"findings": [], "evidence": []})
    with pytest.raises(RoutingError, match="confidence"):
        parse_report("T-1", payload)


def test_boolean_confidence_is_rejected() -> None:
    """`True` is an int in Python; it is not a confidence."""
    payload = json.dumps({"findings": [], "evidence": [], "confidence": True})
    with pytest.raises(RoutingError, match="confidence"):
        parse_report("T-1", payload)


def test_report_round_trips_through_the_wire_format() -> None:
    task = make_task()
    report = parse_report(task.task_id, perfect_reply(task))
    again = parse_report(task.task_id, json.dumps(render_report(report)))
    assert again == report


# ----------------------------------------------------------------- grading


def test_perfect_answer_scores_perfectly() -> None:
    task = make_task()
    scored = grade(task, parse_report(task.task_id, perfect_reply(task)))
    assert scored.recall == 1.0
    assert scored.precision == 1.0
    assert scored.exact
    assert not scored.hallucinated


def test_omission_lowers_recall_but_not_precision() -> None:
    task = make_task()
    scored = grade(task, parse_report(task.task_id, omitting_reply(task, drop=1)))
    assert scored.recall == pytest.approx(2 / 3)
    assert scored.precision == 1.0
    assert not scored.hallucinated


def test_fabrication_lowers_precision_but_not_recall() -> None:
    """The asymmetry the whole pilot is built around."""
    task = make_task()
    scored = grade(task, parse_report(task.task_id, fabricating_reply(task)))
    assert scored.recall == 1.0
    assert scored.precision == pytest.approx(3 / 4)
    assert scored.hallucinated
    assert len(scored.hallucinations) == 1


def test_omissions_and_hallucinations_are_never_netted() -> None:
    """Three real plus three invented is 50% precision, not zero error."""
    task = make_task(("a.py", "b.py", "c.py", "d.py", "e.py", "f.py"))
    payload = json.dumps(
        {
            "findings": ["a.py", "b.py", "c.py", "x.py", "y.py", "z.py"],
            "evidence": ["e"] * 6,
            "confidence": 0.9,
        }
    )
    scored = grade(task, parse_report(task.task_id, payload))
    assert scored.correct == 3
    assert len(scored.omissions) == 3
    assert len(scored.hallucinations) == 3
    assert scored.precision == pytest.approx(0.5)
    assert scored.recall == pytest.approx(0.5)


def test_grading_a_mismatched_pair_raises() -> None:
    task = make_task()
    other = parse_report("T-OTHER", perfect_reply(task))
    with pytest.raises(RoutingError, match="mismatched"):
        grade(task, other)


def test_paths_are_normalised_before_comparison() -> None:
    task = make_task(("apps/core/x.py",))
    payload = json.dumps(
        {
            "findings": ["./apps/core/x.py"],
            "evidence": ["x.py:1"],
            "confidence": 0.9,
        }
    )
    assert grade(task, parse_report(task.task_id, payload)).exact


# ---------------------------------------------------------------- dispatch


def test_dispatch_records_failures_rather_than_dropping_them() -> None:
    """Skipping failed tasks reports the score of the surviving subset."""
    task = make_task()
    worker = ScriptedWorker(replies={})
    result = dispatch([task], worker)
    assert not result.grades
    assert len(result.failures) == 1
    assert result.attempted == 1


def test_scripted_worker_refuses_to_invent_a_default() -> None:
    worker = ScriptedWorker(replies={})
    with pytest.raises(RoutingError, match="no reply for this task"):
        worker.answer(make_task())


# ----------------------------------------------------------------- metrics


def test_discrimination_is_undefined_for_a_single_confidence_band() -> None:
    """Undefined is not zero, and the go/no-go rule must see the difference."""
    task = make_task()
    grades = [grade(task, parse_report(task.task_id, perfect_reply(task)))]
    assert discrimination(grades) is None


def test_discrimination_separates_ranking_from_error_rate() -> None:
    """Same errors, inverted confidence: opposite discrimination.

    This is the property that makes the metric worth having. Both workers
    below get identical recall; only the ranking differs.
    """
    tasks = [
        TaskSpec(
            task_id=f"T-{i}",
            kind="discovery",
            question="q",
            answer=("a.py", "b.py", "c.py"),
            scope_hint="s",
        )
        for i in range(6)
    ]
    good = [
        grade(t, parse_report(t.task_id, calibrated_reply(t, i)))
        for i, t in enumerate(tasks)
    ]
    bad = [
        grade(t, parse_report(t.task_id, miscalibrated_reply(t, i)))
        for i, t in enumerate(tasks)
    ]

    good_recall = sum(g.recall for g in good) / len(good)
    bad_recall = sum(g.recall for g in bad) / len(bad)
    assert good_recall == pytest.approx(bad_recall)

    good_discrimination = discrimination(good)
    bad_discrimination = discrimination(bad)
    assert good_discrimination is not None and bad_discrimination is not None
    assert good_discrimination > 0
    assert bad_discrimination < 0


def test_discrimination_survives_a_median_at_the_minimum() -> None:
    """Regression: splitting on the grade median emptied the low group.

    With more low-confidence answers than high, the grade median IS the
    minimum, so `confidence >= median` captured everything and the metric
    reported UNDEFINED for a genuinely two-banded worker.
    """
    task = make_task()
    grades = []
    for index, confidence in enumerate([0.3, 0.3, 0.3, 0.9, 0.9]):
        payload = json.dumps(
            {
                "findings": list(task.answer),
                "evidence": ["e"] * len(task.answer),
                "confidence": confidence,
            }
        )
        report = parse_report(f"T-{index}", payload)
        graded = grade(
            TaskSpec(
                task_id=f"T-{index}",
                kind="discovery",
                question="q",
                answer=task.answer,
                scope_hint="s",
            ),
            report,
        )
        grades.append(graded)
    assert discrimination(grades) is not None


def test_flagged_omission_share_tracks_unresolved() -> None:
    task = make_task()
    flagged = parse_report(task.task_id, omitting_reply(task, drop=1, flag=True))
    silent = parse_report(task.task_id, omitting_reply(task, drop=1, flag=False))

    assert summarise([grade(task, flagged)], [flagged]).flagged_omission_share == 1.0
    assert summarise([grade(task, silent)], [silent]).flagged_omission_share == 0.0


def test_summarise_of_nothing_is_empty_not_an_error() -> None:
    assert summarise([], []).tasks == 0


# --------------------------------------------------------------- go / no-go


def test_any_fabrication_is_disqualifying() -> None:
    task = make_task()
    report = parse_report(task.task_id, fabricating_reply(task))
    verdict = decide(summarise([grade(task, report)], [report]), items_graded=1000)
    assert verdict.decision == "NO_GO"
    assert "fabricated" in verdict.reasons[0]


def test_fabrication_outranks_every_other_criterion() -> None:
    """A fabricating worker with perfect recall still fails."""
    task = make_task()
    report = parse_report(task.task_id, fabricating_reply(task))
    metrics = summarise([grade(task, report)], [report])
    assert metrics.mean_recall == 1.0
    assert decide(metrics, items_graded=1000).decision == "NO_GO"


def test_undefined_discrimination_is_a_no_go() -> None:
    task = make_task()
    report = parse_report(task.task_id, perfect_reply(task))
    verdict = decide(summarise([grade(task, report)], [report]), items_graded=1000)
    assert verdict.decision == "NO_GO"
    assert "UNDEFINED" in verdict.reasons[0]


def test_small_benchmark_caps_the_verdict_at_conditional() -> None:
    """66 items cannot bound fabrication below ~4.5%, so a clean run widens."""
    tasks = [
        TaskSpec(
            task_id=f"T-{i}",
            kind="discovery",
            question="q",
            answer=("a.py", "b.py", "c.py"),
            scope_hint="s",
        )
        for i in range(8)
    ]
    reports = [
        parse_report(t.task_id, calibrated_reply(t, i)) for i, t in enumerate(tasks)
    ]
    grades = [grade(t, r) for t, r in zip(tasks, reports, strict=True)]
    metrics = summarise(grades, reports)

    assert decide(metrics, items_graded=66).decision == "CONDITIONAL_GO"
    assert decide(metrics, items_graded=400).decision == "GO"


def test_recall_below_the_token_breakeven_is_a_no_go() -> None:
    """Below 38.1%, routing costs more than it saves however honest it is.

    The worker here is well calibrated -- it is confident exactly when it
    is right -- so the calibration gate passes and the recall gate is the
    one under test. An earlier version of this test used a worker that was
    uniformly wrong, which tripped the calibration gate first and tested
    nothing.
    """
    answers = tuple(f"f{i}.py" for i in range(10))
    tasks = [
        TaskSpec(
            task_id=f"T-{i}",
            kind="discovery",
            question="q",
            answer=answers,
            scope_hint="s",
        )
        for i in range(10)
    ]

    reports = []
    for index, task in enumerate(tasks):
        if index == 0:
            found, confidence = list(answers), 0.9
        else:
            found, confidence = [answers[0]], 0.1
        reports.append(
            parse_report(
                task.task_id,
                json.dumps(
                    {
                        "findings": found,
                        "evidence": ["e"] * len(found),
                        "confidence": confidence,
                        "unresolved": [] if index == 0 else ["incomplete"],
                    }
                ),
            )
        )

    grades = [grade(t, r) for t, r in zip(tasks, reports, strict=True)]
    metrics = summarise(grades, reports)

    assert metrics.mean_recall < 0.381
    assert metrics.tasks_with_hallucination == 0
    assert metrics.discrimination is not None and metrics.discrimination > 0

    verdict = decide(metrics, items_graded=1000)
    assert verdict.decision == "NO_GO"
    assert "break-even" in verdict.reasons[0]
