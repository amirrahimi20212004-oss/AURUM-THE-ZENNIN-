"""The renderer registry (`docs/72` §16, ADR-0056) -- one dispatch
point over the three serialised renderers, plus the version stamp every
briefing's own audit metadata records.

Milestone 54's own instruction names **four** renderer targets: Python
domain model, Markdown, plain text, JSON. Only three of them are
*serialised*, and so only three appear in `KNOWN_BRIEFING_FORMATS`: the
Python domain model is the `DailyBriefing` itself, which
`build_daily_briefing` already returns and which every serialised
renderer is derived from. Giving it a `render(...) -> str` entry would
mean inventing a fourth string encoding of the model that nothing
consumes; naming it as a render *target* without pretending it is a
string format is the honest shape.
"""

from collections.abc import Callable

from aurum_core.operator.daily_briefing.model import DailyBriefing
from aurum_core.operator.daily_briefing.render_json import render_json
from aurum_core.operator.daily_briefing.render_markdown import render_markdown
from aurum_core.operator.daily_briefing.render_text import render_text

RENDERER_VERSION = "v1"
"""Bumped whenever any renderer's own *output encoding* changes.
Recorded on every `BriefingAudit`, so a stored briefing can always be
matched to the renderer that produced it. Distinct from
`BRIEFING_PARAMETERS_VERSION` (`audit.py`), which tracks the section
*content* instead."""

KNOWN_BRIEFING_FORMATS: tuple[str, ...] = ("markdown", "text", "json")
"""The three serialised formats `render` dispatches over, in a fixed
order (module docstring explains why the Python domain model is not one
of them)."""

BRIEFING_RENDER_TARGETS: tuple[str, ...] = ("domain", *KNOWN_BRIEFING_FORMATS)
"""All four targets Milestone 54 names, including the non-serialised
Python domain model."""


class UnknownBriefingFormatError(ValueError):
    """Raised when `render` is asked for a format outside
    `KNOWN_BRIEFING_FORMATS` -- never silently defaulted to one of
    them."""


_RENDERERS: dict[str, Callable[[DailyBriefing], str]] = {
    "markdown": render_markdown,
    "text": render_text,
    "json": render_json,
}


def render(briefing: DailyBriefing, *, fmt: str) -> str:
    """`docs/72` §16. Raises `UnknownBriefingFormatError` for any format
    outside `KNOWN_BRIEFING_FORMATS`."""
    renderer = _RENDERERS.get(fmt)
    if renderer is None:
        raise UnknownBriefingFormatError(
            f"unknown briefing format {fmt!r}; known formats: "
            f"{', '.join(KNOWN_BRIEFING_FORMATS)}"
        )
    return renderer(briefing)


def render_all(briefing: DailyBriefing) -> dict[str, str]:
    """`docs/72` §16. Every serialised format, keyed by name, in
    `KNOWN_BRIEFING_FORMATS` order."""
    return {fmt: render(briefing, fmt=fmt) for fmt in KNOWN_BRIEFING_FORMATS}
