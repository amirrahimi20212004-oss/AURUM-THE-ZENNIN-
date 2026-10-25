"""What a storyboard may not say.

These run before a single frame is rendered and again in QA. A failure
stops the job; there is no override flag, because the cases they catch
are exactly the ones an entertaining script drifts toward.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .contract import ExecutionKind, VideoEvidence
from .story import Storyboard, StorySpec, literal_parts

_DIGIT = re.compile(r"\d")

# Phrases no Aurum video may contain, whatever the evidence.
BANNED: tuple[tuple[str, str], ...] = (
    (r"\bguarantee", "guarantees"),
    (r"\brisk[- ]?free\b", "risk-free claims"),
    (r"\bget rich\b", "get-rich language"),
    (r"\bpassive income\b", "income claims"),
    (r"\bfinancial freedom\b", "income claims"),
    (r"\bmoney printer\b", "hype"),
    (r"\beasy money\b", "hype"),
    (r"\bcan'?t lose\b", "certainty"),
    (r"\bsure thing\b", "certainty"),
    (r"\b(proves?|proven)\b", "proof language; research supports or fails to support"),
    (r"\bdefinitely\b", "certainty"),
    (r"\bstatistically certain\b", "certainty"),
    (r"\bbeats? the market\b", "outperformance claims"),
    (r"\bthe secret\b", "hype"),
)

# Language that is only true of live trading. A backtest never says it.
LIVE_ONLY: tuple[str, ...] = (
    r"\b(i|we) (made|earned|lost|banked)\b",
    r"\bmy account\b",
    r"\breal money\b",
    r"\blive (trade|trades|trading|account|results?)\b",
    r"\bin profit\b",
    r"\bpayout\b",
)

# Profit language: allowed only with a negation in the same sentence
# unless the experiment's own gates passed.
PROFIT = re.compile(
    r"\b(profit|profitable|profits|edge works|winning strategy|it works)\b", re.I
)
NEGATION = re.compile(
    r"\b(no|not|never|isn'?t|wasn'?t|without|nothing|none|cannot|can'?t|fails?|failed)\b",
    re.I,
)


@dataclass(frozen=True)
class Violation:
    where: str
    rule: str
    text: str


def lint_literal_digits(spec: StorySpec) -> list[Violation]:
    out = []
    for s in spec.scenes:
        for tpl in s.templates():
            for lit in literal_parts(tpl):
                if _DIGIT.search(lit):
                    out.append(
                        Violation(
                            s.id, "digit typed into template text; use a claim", lit
                        )
                    )
    for where, tpl in [
        ("caption", spec.caption),
        *(("thumbnail." + k, v) for k, v in spec.thumbnail.items()),
    ]:
        for lit in literal_parts(tpl):
            if _DIGIT.search(lit):
                out.append(
                    Violation(where, "digit typed into template text; use a claim", lit)
                )
    return out


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def lint_text(where: str, text: str, ev: VideoEvidence) -> list[Violation]:
    out = []
    low = text.lower()
    for pattern, rule in BANNED:
        if re.search(pattern, low):
            out.append(Violation(where, rule, text))
    if ev.execution_kind is not ExecutionKind.LIVE_TRADING:
        # "Not live trading." is the disclaimer, not the claim.
        for sentence in _sentences(low):
            for pattern in LIVE_ONLY:
                if re.search(pattern, sentence) and not NEGATION.search(sentence):
                    out.append(
                        Violation(where, "implies live trading of a backtest", sentence)
                    )
    allowed = ev.verdict.profitable_edge and ev.verdict.gates_passed
    if not allowed:
        for sentence in _sentences(text):
            if PROFIT.search(sentence) and not NEGATION.search(sentence):
                out.append(
                    Violation(
                        where,
                        "profit language without a passed research gate",
                        sentence,
                    )
                )
    return out


def check(board: Storyboard, spec: StorySpec, ev: VideoEvidence) -> list[Violation]:
    out = lint_literal_digits(spec)
    for s in board.scenes:
        for i, text in enumerate([s.narration, s.headline, *s.lines]):
            out.extend(lint_text(f"{s.spec.id}[{i}]", text, ev))
    out.extend(lint_text("caption", board.caption, ev))
    roles = [s.spec.role for s in board.scenes]
    if roles[-2:] != ["conclusion", "ending"]:
        out.append(
            Violation(
                "storyboard", "must close on the verdict, then the ending", str(roles)
            )
        )
    return out
