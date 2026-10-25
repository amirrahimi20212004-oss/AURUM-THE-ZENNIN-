"""Storyboards: which finding leads, which one twists, what is said.

Text is written as templates. A number can only enter a template as a
claim placeholder — ``{n_trades:,}`` — and `guardrails.lint_literal_digits`
rejects any digit typed into the literal text. So every figure a viewer
sees or hears resolves to a claim, and every claim resolves to a file at
a commit.

The selection logic is deliberately simple and written down. It prefers
findings that are surprising *and* that the experiment itself established
(out of sample, or plain accounting), it never lets a refuted finding
lead as if it were a discovery, and the conclusion is always the
experiment's own verdict, whatever made the best hook.
"""

from __future__ import annotations

import string
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from .contract import Claim, Finding, Unavailable, VideoEvidence

VARIANTS = ("short", "standard", "long")
ROLES = (
    "hook",
    "intro",
    "hypothesis",
    "test",
    "results",
    "twist",
    "conclusion",
    "ending",
)

# How much the experiment's own standard of evidence counts toward
# leading a video. UNVALIDATED: a design choice, recorded in the manifest.
STRENGTH_WEIGHT: dict[str, float] = {
    "descriptive": 1.0,
    "oos": 1.0,
    "in_sample": 0.5,
    "refuted": 0.0,  # may twist, may never lead
}


class ClaimFormatter(string.Formatter):
    """`str.format` where field names are claim ids.

    Conversions: ``!y`` year of an ISO date, ``!u`` upper-case, ``!c``
    sentence-case. Negative numbers get a typographic minus.
    """

    def __init__(self, claims: Mapping[str, Claim]):
        self.claims = claims
        self.used: list[str] = []

    def get_value(
        self, key: int | str, args: Sequence[Any], kwargs: Mapping[str, Any]
    ) -> Any:
        if not isinstance(key, str):
            raise KeyError("positional fields are not allowed in templates")
        if key not in self.claims:
            raise KeyError(f"template names unknown claim {key!r}")
        self.used.append(key)
        return self.claims[key].value

    def convert_field(self, value: Any, conversion: str | None) -> Any:
        if conversion == "y":
            return str(value)[:4]
        if conversion == "u":
            return str(value).upper()
        if conversion == "c":
            s = str(value)
            return s[:1].upper() + s[1:]
        return super().convert_field(value, conversion)

    def format_field(self, value: Any, format_spec: str) -> str:
        out: str = super().format_field(value, format_spec)
        if (
            isinstance(value, int | float)
            and not isinstance(value, bool)
            and out.startswith("-")
        ):
            out = "−" + out[1:]
        return out


def fill(template: str, claims: Mapping[str, Claim]) -> tuple[str, list[str]]:
    f = ClaimFormatter(claims)
    return f.format(template), f.used


def literal_parts(template: str) -> list[str]:
    return [lit for lit, _f, _s, _c in string.Formatter().parse(template) if lit]


def template_claims(template: str) -> list[str]:
    return [f for _l, f, _s, _c in string.Formatter().parse(template) if f]


@dataclass(frozen=True)
class SceneSpec:
    """An adapter's description of one possible scene."""

    id: str
    role: str
    component: str
    seconds: float
    narration: str
    headline: str = ""
    lines: tuple[str, ...] = ()
    params: Mapping[str, Any] = field(default_factory=dict)
    finding: str | None = None
    variants: frozenset[str] = frozenset(VARIANTS)
    # A tighter script for the short cut. Spoken narration sets scene length,
    # so a short video needs its own words, not the long ones read faster.
    short_narration: str = ""

    def narration_for(self, variant: str) -> str:
        return (
            self.short_narration
            if variant == "short" and self.short_narration
            else self.narration
        )

    def templates(self) -> list[str]:
        out = [self.narration, self.short_narration, self.headline, *self.lines]
        for k, v in self.params.items():
            if k.endswith("_tpl") and isinstance(v, str):
                out.append(v)
            if k.endswith("_tpls") and isinstance(v, list | tuple):
                out.extend(x for x in v if isinstance(x, str))
        return [t for t in out if t]

    def claim_ids(self) -> list[str]:
        ids: list[str] = []
        for t in self.templates():
            ids.extend(template_claims(t))
        for k, v in self.params.items():
            if k.endswith("_claim") and isinstance(v, str):
                ids.append(v)
            if k.endswith("_claims") and isinstance(v, list | tuple):
                ids.extend(x for x in v if isinstance(x, str))
        return list(dict.fromkeys(ids))


@dataclass(frozen=True)
class Scene:
    spec: SceneSpec
    start: float
    duration: float
    narration: str
    headline: str
    lines: tuple[str, ...]
    claims: tuple[str, ...]

    @property
    def end(self) -> float:
        return self.start + self.duration


@dataclass(frozen=True)
class Storyboard:
    experiment_id: str
    variant: str
    hook_finding: str
    twist_finding: str
    scenes: tuple[Scene, ...]
    caption: str
    selection_log: tuple[str, ...]

    @property
    def duration(self) -> float:
        return self.scenes[-1].end if self.scenes else 0.0

    def all_claims(self) -> list[str]:
        return list(dict.fromkeys(c for s in self.scenes for c in s.claims))


@dataclass(frozen=True)
class StorySpec:
    scenes: tuple[SceneSpec, ...]
    caption: str
    hashtags: tuple[str, ...]
    # kicker_tpl, stat_tpl, stat_label_tpl, question_tpl
    thumbnail: Mapping[str, str] = field(default_factory=dict)


def score(f: Finding) -> float:
    return f.surprise * STRENGTH_WEIGHT.get(f.strength, 0.0)


def choose(ev: VideoEvidence, spec: StorySpec) -> tuple[Finding, Finding, list[str]]:
    """Pick the hook and the twist, and say why."""
    log: list[str] = []
    hookable = {s.finding for s in spec.scenes if s.role == "hook" and s.finding}
    twistable = {s.finding for s in spec.scenes if s.role == "twist" and s.finding}
    ranked = sorted(ev.findings, key=score, reverse=True)
    for f in ranked:
        log.append(
            f"finding {f.id}: surprise {f.surprise} x weight[{f.strength}] = {score(f):.2f}"
        )
    hook = next((f for f in ranked if f.id in hookable and score(f) > 0), None)
    if hook is None:
        raise ValueError(
            f"{ev.experiment_id}: no finding may lead (all refuted or unscripted)"
        )
    log.append(f"hook: {hook.id} (highest score with a hook scene)")
    deciding = [
        f
        for f in ev.findings
        if f.decides_verdict and f.id in twistable and f.id != hook.id
    ]
    if deciding:
        twist = deciding[0]
        log.append(
            f"twist: {twist.id} (the finding that decides the verdict outranks a more entertaining one)"
        )
    else:
        rest = [
            f
            for f in sorted(ev.findings, key=lambda f: f.surprise, reverse=True)
            if f.id in twistable and f.id != hook.id
        ]
        if not rest:
            raise ValueError(f"{ev.experiment_id}: no twist available")
        twist = rest[0]
        log.append(f"twist: {twist.id} (most surprising remaining finding)")
    return hook, twist, log


def build(
    ev: VideoEvidence,
    spec: StorySpec,
    variant: str,
    narration_seconds: Mapping[str, float] | None = None,
) -> Storyboard:
    """Assemble a storyboard. `narration_seconds` (scene id -> spoken
    length) stretches a scene so speech always fits inside it."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    hook, twist, log = choose(ev, spec)
    picked: list[SceneSpec] = []
    for role in ROLES:
        for s in spec.scenes:
            if s.role != role or variant not in s.variants:
                continue
            if role == "hook" and s.finding != hook.id:
                continue
            if role == "twist" and s.finding != twist.id:
                continue
            if role == "results" and s.finding in (twist.id,):
                continue
            need = s.params.get("requires")
            if need == "replay" and (
                isinstance(ev.candles, Unavailable)
                or isinstance(ev.trades, Unavailable)
            ):
                why = (
                    ev.candles.reason
                    if isinstance(ev.candles, Unavailable)
                    else "no trade ledger"
                )
                log.append(
                    f"scene {s.id} skipped: replay needs candles and trades; {why}"
                )
                continue
            if need == "equity" and isinstance(ev.trades, Unavailable):
                log.append(
                    f"scene {s.id} skipped: an equity curve needs the trade ledger"
                )
                continue
            picked.append(s)
    if not any(s.role == "conclusion" for s in picked):
        raise ValueError("a storyboard must end on the experiment's verdict")
    if not any(
        ev.verdict.summary.id in s.claim_ids() for s in picked if s.role == "conclusion"
    ):
        raise ValueError(
            "the conclusion scene must quote the experiment's verdict claim"
        )

    scenes: list[Scene] = []
    t = 0.0
    for s in picked:
        narration, used_n = fill(s.narration_for(variant), ev.claims)
        headline, used_h = fill(s.headline, ev.claims) if s.headline else ("", [])
        lines: list[str] = []
        used: list[str] = [*used_n, *used_h]
        for tpl in s.lines:
            text, u = fill(tpl, ev.claims)
            lines.append(text)
            used.extend(u)
        for cid in s.claim_ids():
            ev.claim(cid)  # raises on an unknown claim
        duration = s.seconds
        if narration_seconds and s.id in narration_seconds:
            duration = max(duration, narration_seconds[s.id] + 0.7)
        scenes.append(
            Scene(
                spec=s,
                start=round(t, 3),
                duration=round(duration, 3),
                narration=narration,
                headline=headline,
                lines=tuple(lines),
                claims=tuple(dict.fromkeys([*used, *s.claim_ids()])),
            )
        )
        t += duration
    caption, _ = fill(spec.caption, ev.claims)
    caption = caption + "\n\n" + " ".join(spec.hashtags)
    return Storyboard(
        experiment_id=ev.experiment_id,
        variant=variant,
        hook_finding=hook.id,
        twist_finding=twist.id,
        scenes=tuple(scenes),
        caption=caption,
        selection_log=tuple(log),
    )


def retime(board: Storyboard, durations: Mapping[str, float]) -> Storyboard:
    """Re-lay scenes end to end with new durations (after narration)."""
    t = 0.0
    out = []
    for s in board.scenes:
        d = max(s.duration, durations.get(s.spec.id, 0.0))
        out.append(replace(s, start=round(t, 3), duration=round(d, 3)))
        t += d
    return replace(board, scenes=tuple(out))
