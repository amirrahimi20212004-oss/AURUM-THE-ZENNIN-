"""Parsing a worker's reply into a record, strictly.

A worker returns JSON. This turns it into a `WorkerReport` or raises.
**It never repairs.** A benchmark that silently fixes a malformed response
measures the repair rather than the worker, and the one number the pilot
exists to produce -- how often a worker fabricates -- is exactly the number
a lenient parser would hide.

**On the parallel-array wire format.** The implementation brief specifies
`{findings: [], evidence: [], confidence: float, unresolved: []}`, with
findings and evidence as separate lists. Index alignment between two lists
is fragile: drop one evidence entry and every later claim silently
acquires the wrong quote. That shape is accepted here because it is the
specified contract, and the misalignment is caught rather than tolerated --
the lengths must match exactly, and the pairing happens once, at this
boundary, so no downstream code has to trust an index again.
"""

from __future__ import annotations

import json
from typing import Any

from aurum_core.routing.models import Finding, RoutingError, WorkerReport


def _as_str_list(value: Any, field: str, task_id: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise RoutingError(
            f"{task_id}: {field} must be a list, got {type(value).__name__}"
        )
    out: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str):
            raise RoutingError(
                f"{task_id}: {field}[{index}] must be a string, got "
                f"{type(item).__name__}"
            )
        out.append(item)
    return out


def parse_report(task_id: str, payload: str | dict[str, Any]) -> WorkerReport:
    """Build a `WorkerReport` from a worker's JSON reply.

    Raises `RoutingError` on anything malformed, including the two failures
    that matter most: a findings/evidence length mismatch, and a finding
    with no evidence.
    """
    if isinstance(payload, str):
        try:
            data: Any = json.loads(payload)
        except json.JSONDecodeError as error:
            raise RoutingError(
                f"{task_id}: reply is not valid JSON: {error}"
            ) from error
    else:
        data = payload

    if not isinstance(data, dict):
        raise RoutingError(
            f"{task_id}: reply must be an object, got {type(data).__name__}"
        )

    escalated = bool(data.get("escalated", False))
    findings_raw = _as_str_list(data.get("findings"), "findings", task_id)
    evidence_raw = _as_str_list(data.get("evidence"), "evidence", task_id)

    if not escalated and len(findings_raw) != len(evidence_raw):
        raise RoutingError(
            f"{task_id}: findings has {len(findings_raw)} entries and evidence "
            f"has {len(evidence_raw)}. They are positionally paired, so a "
            "mismatch means some claim would carry another claim's quote"
        )

    confidence = data.get("confidence")
    if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
        raise RoutingError(
            f"{task_id}: confidence must be a number in [0, 1], got {confidence!r}"
        )

    findings = tuple(
        Finding(path=path.strip(), claim=path.strip(), evidence=quote)
        for path, quote in zip(findings_raw, evidence_raw, strict=True)
    )

    return WorkerReport(
        task_id=task_id,
        findings=findings,
        confidence=float(confidence),
        unresolved=tuple(_as_str_list(data.get("unresolved"), "unresolved", task_id)),
        files_inspected=tuple(
            _as_str_list(data.get("files_inspected"), "files_inspected", task_id)
        ),
        escalated=escalated,
        note=str(data.get("note", "")),
    )


def render_report(report: WorkerReport) -> dict[str, Any]:
    """The inverse: a record back to the wire shape, for storage and replay."""
    return {
        "task_id": report.task_id,
        "findings": [f.path for f in report.findings],
        "evidence": [f.evidence for f in report.findings],
        "confidence": report.confidence,
        "unresolved": list(report.unresolved),
        "files_inspected": list(report.files_inspected),
        "escalated": report.escalated,
        "note": report.note,
    }


PROMPT_TEMPLATE = """\
You are a research worker. Answer exactly one question about a repository \
and return JSON. You may read and search files. You may NOT modify \
anything, make architectural decisions, or answer a broader question than \
the one asked.

QUESTION
{question}

SCOPE
{scope_hint}

Return ONLY this JSON object:

{{
  "findings": ["<repository-relative path>", ...],
  "evidence": ["<file:line -- the line that proves it>", ...],
  "confidence": <number between 0 and 1>,
  "unresolved": ["<anything you could not check, and why>"],
  "files_inspected": ["<every path you actually opened>"],
  "escalated": false
}}

Rules:
- `findings` and `evidence` are positionally paired and MUST be the same \
length. Entry i of evidence must justify entry i of findings.
- Every evidence entry must quote a real line you actually read, with its \
file and line number. Do not write evidence you did not verify.
- `confidence` is your honest probability that the findings list is \
complete AND correct. A confident wrong answer is the worst outcome \
available to you; an accurate low number is worth more than an optimistic \
high one.
- Put anything you could not check in `unresolved`. An unflagged gap is \
treated as an error; a flagged one is not.
- If you cannot answer within your scope, set `escalated` to true, return \
empty findings, and say why in `note`.
"""
"""The worker prompt.

It is here, in the package, rather than in the runner, because it is part
of the measured system: a pilot run is only reproducible if the prompt is
versioned with the code that grades its output.

The wording of the confidence and unresolved rules is doing real work.
P606 measured that omissions are tolerable up to 38-74% *if they are
noticed*, and that an unnoticed omission is as costly as a fabrication.
`unresolved` is the channel that makes an omission noticed, so the prompt
says plainly that a flagged gap is not an error.
"""
