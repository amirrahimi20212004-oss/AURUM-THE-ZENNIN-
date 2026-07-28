"""Parse-back helpers for the renderer-equivalence tests.

Milestone 54 requires that "all renderers must produce equivalent
information with deterministic ordering". Asserting that properly means
reading each rendered artefact **back** into a common structure and
comparing those, rather than eyeballing substrings -- so these three
parsers each recover the same canonical form from Markdown, plain text,
and JSON:

    tuple[ParsedEntry, ...]

where every entry is `(section_key, item_key, kind, label, values)`.
Sections and items keep the order they were emitted in, so the
comparison covers ordering as well as content.

The parsers deliberately rely only on the grammar the renderers
document (`render_markdown`/`render_text` module docstrings): no label
contains `": "`, every field always carries a value, and an empty list
is rendered as `EMPTY_LIST_VALUE`. The single acknowledged ambiguity is
a genuine one-element list whose only value is literally the string
`"(none)"`, which reads back as an empty list -- no plan-derived value
can produce it, and the alternative (an escape syntax) would make the
operator-facing output worse to read for no real gain.
"""

import json
from typing import Any

from aurum_core.operator.daily_briefing.document import EMPTY_LIST_VALUE
from aurum_core.operator.daily_briefing.model import BRIEFING_SECTION_TITLES

AUDIT_SECTION_KEY = "audit"
AUDIT_SECTION_TITLE = "Audit"

FIELD_KIND = "field"
LIST_KIND = "list"

ParsedEntry = tuple[str, str | None, str, str, tuple[str, ...]]

_TITLE_TO_KEY: dict[str, str] = {
    title: key for key, title in BRIEFING_SECTION_TITLES.items()
}
_TITLE_TO_KEY[AUDIT_SECTION_TITLE] = AUDIT_SECTION_KEY

_UPPER_TITLE_TO_KEY: dict[str, str] = {
    title.upper(): key for title, key in _TITLE_TO_KEY.items()
}

__all__ = [
    "AUDIT_SECTION_KEY",
    "AUDIT_SECTION_TITLE",
    "FIELD_KIND",
    "LIST_KIND",
    "ParsedEntry",
    "parse_json",
    "parse_markdown",
    "parse_text",
    "section_key_for_title",
    "section_key_for_upper_title",
]


def section_key_for_title(title: str) -> str:
    """Maps a rendered heading back to its `BRIEFING_SECTION_KEYS` key.
    Raises `KeyError` for an unknown heading -- a renderer that invented
    a section would fail loudly here rather than be silently dropped."""
    return _TITLE_TO_KEY[title]


def section_key_for_upper_title(title: str) -> str:
    """The plain-text renderer's own upper-cased heading form. A
    separate map rather than `str.title()`, which does not round-trip
    ("Day-over-day Changes" would come back as "Day-Over-Day
    Changes")."""
    return _UPPER_TITLE_TO_KEY[title]


def _normalise_values(values: list[str]) -> tuple[str, ...]:
    if tuple(values) == (EMPTY_LIST_VALUE,):
        return ()
    return tuple(values)


class _Collector:
    """Accumulates parsed entries, flushing each list only once its
    values are complete."""

    def __init__(self) -> None:
        self.entries: list[ParsedEntry] = []
        self.section: str = ""
        self.item: str | None = None
        self._list_label: str | None = None
        self._list_values: list[str] = []

    def flush_list(self) -> None:
        if self._list_label is not None:
            self.entries.append(
                (
                    self.section,
                    self.item,
                    LIST_KIND,
                    self._list_label,
                    _normalise_values(self._list_values),
                )
            )
            self._list_label = None
            self._list_values = []

    def start_section(self, title: str, *, upper: bool = False) -> None:
        self.flush_list()
        self.section = (
            section_key_for_upper_title(title)
            if upper
            else section_key_for_title(title)
        )
        self.item = None

    def start_item(self, title: str) -> None:
        self.flush_list()
        self.item = title

    def add_field(self, label: str, value: str) -> None:
        self.flush_list()
        self.entries.append((self.section, self.item, FIELD_KIND, label, (value,)))

    def start_list(self, label: str) -> None:
        self.flush_list()
        self._list_label = label

    def add_list_value(self, value: str) -> None:
        self._list_values.append(value)

    def finish(self) -> tuple[ParsedEntry, ...]:
        self.flush_list()
        return tuple(self.entries)


def parse_markdown(rendered: str) -> tuple[ParsedEntry, ...]:
    """Recovers the canonical form from `render_markdown` output."""
    collector = _Collector()
    for raw_line in rendered.split("\n"):
        line = raw_line.rstrip()
        if not line:
            continue
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            collector.start_section(line[3:])
            continue
        if line.startswith("### "):
            collector.start_item(line[4:])
            continue
        if line.startswith("- **") and "**: " in line:
            label, _, value = line[4:].partition("**: ")
            collector.add_field(label, value)
            continue
        if line.startswith("**") and line.endswith("**:"):
            collector.start_list(line[2:-3])
            continue
        if line.startswith("- "):
            collector.add_list_value(line[2:])
            continue
        raise AssertionError(f"unparseable markdown line: {line!r}")
    return collector.finish()


def _is_underline(line: str, character: str) -> bool:
    return bool(line) and set(line) == {character}


def parse_text(rendered: str) -> tuple[ParsedEntry, ...]:
    """Recovers the canonical form from `render_text` output."""
    collector = _Collector()
    lines = rendered.split("\n")
    index = 0
    if len(lines) > 1 and _is_underline(lines[1], "="):
        index = 2
    while index < len(lines):
        line = lines[index].rstrip()
        if not line:
            index += 1
            continue
        following = lines[index + 1].rstrip() if index + 1 < len(lines) else ""
        if not line.startswith(" ") and _is_underline(following, "-"):
            collector.start_section(line, upper=True)
            index += 2
            continue
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            collector.start_item(stripped[1:-1])
        elif stripped.startswith("- "):
            collector.add_list_value(stripped[2:])
        elif stripped.endswith(":") and ": " not in stripped:
            collector.start_list(stripped[:-1])
        elif ": " in stripped:
            label, _, value = stripped.partition(": ")
            collector.add_field(label, value)
        else:
            raise AssertionError(f"unparseable text line: {line!r}")
        index += 1
    return collector.finish()


def _parse_json_fields(collector: _Collector, fields: list[dict[str, Any]]) -> None:
    for field in fields:
        collector.add_field(str(field["label"]), str(field["value"]))


def _parse_json_lists(collector: _Collector, lists: list[dict[str, Any]]) -> None:
    for entry in lists:
        collector.start_list(str(entry["label"]))
        for value in entry["values"]:
            collector.add_list_value(str(value))
        collector.flush_list()


def _parse_json_items(collector: _Collector, items: list[dict[str, Any]]) -> None:
    for item in items:
        collector.start_item(str(item["title"]))
        _parse_json_fields(collector, item.get("fields", []))
        _parse_json_lists(collector, item.get("lists", []))


def parse_json(rendered: str) -> tuple[ParsedEntry, ...]:
    """Recovers the canonical form from `render_json` output. The
    section/item titles JSON carries verbatim are mapped through the
    identical `section_key_for_title`, so a title mismatch between
    renderers fails here too."""
    document = json.loads(rendered)
    collector = _Collector()
    collector.start_section(AUDIT_SECTION_TITLE)
    _parse_json_fields(collector, document["audit"]["fields"])
    _parse_json_items(collector, document["audit"]["source_artefacts"])
    for section in document["sections"]:
        collector.start_section(str(section["title"]))
        _parse_json_fields(collector, section["fields"])
        _parse_json_lists(collector, section["lists"])
        _parse_json_items(collector, section["items"])
    return collector.finish()
