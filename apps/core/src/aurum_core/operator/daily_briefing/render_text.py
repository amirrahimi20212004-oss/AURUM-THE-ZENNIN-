"""The plain-text renderer (`docs/72` §18, ADR-0056).

Walks `BriefingDocument` only, exactly like the Markdown renderer. The
encoding differs (underlined upper-case headings, bracketed item
titles, indentation instead of heading levels) but the information does
not -- the property the renderer-equivalence tests assert directly.

The grammar is deliberately unambiguous so the output can be parsed
back: a field is `Label: value` (always with a value -- `EMPTY_VALUE`
where there is none), while a list header is `Label:` with nothing after
the colon, followed by indented `- value` lines. No label contains
`": "`, so splitting on the first occurrence always recovers the field.
"""

from aurum_core.operator.daily_briefing.document import (
    EMPTY_LIST_VALUE,
    BriefingDocument,
    BriefingDocumentSection,
    BriefingField,
    BriefingItem,
    BriefingList,
    build_briefing_document,
)
from aurum_core.operator.daily_briefing.model import DailyBriefing

AUDIT_SECTION_TITLE = "Audit"

_SECTION_UNDERLINE = "-"
_TITLE_UNDERLINE = "="
_ITEM_INDENT = "  "
_ITEM_FIELD_INDENT = "    "
_LIST_INDENT = "  "


def _field_line(field: BriefingField, *, indent: str = "") -> str:
    return f"{indent}{field.label}: {field.value}"


def _list_lines(entry: BriefingList, *, indent: str = "") -> list[str]:
    values = entry.values if entry.values else (EMPTY_LIST_VALUE,)
    return [
        f"{indent}{entry.label}:",
        *[f"{indent}{_LIST_INDENT}- {value}" for value in values],
    ]


def _item_lines(item: BriefingItem) -> list[str]:
    lines = [f"{_ITEM_INDENT}[{item.title}]"]
    lines.extend(_field_line(field, indent=_ITEM_FIELD_INDENT) for field in item.fields)
    for entry in item.lists:
        lines.extend(_list_lines(entry, indent=_ITEM_FIELD_INDENT))
    lines.append("")
    return lines


def _heading_lines(title: str) -> list[str]:
    heading = title.upper()
    return [heading, _SECTION_UNDERLINE * len(heading)]


def _section_lines(section: BriefingDocumentSection) -> list[str]:
    lines = _heading_lines(section.title)
    lines.extend(_field_line(field) for field in section.fields)
    for entry in section.lists:
        lines.extend(_list_lines(entry))
    lines.append("")
    for item in section.items:
        lines.extend(_item_lines(item))
    return lines


def render_document_text(document: BriefingDocument) -> str:
    """`docs/72` §18. Always ends with exactly one trailing newline."""
    title = document.title.upper()
    lines = [title, _TITLE_UNDERLINE * len(title), ""]
    lines.extend(_heading_lines(AUDIT_SECTION_TITLE))
    lines.extend(_field_line(field) for field in document.audit_fields)
    lines.append("")
    for item in document.audit_items:
        lines.extend(_item_lines(item))
    for section in document.sections:
        lines.extend(_section_lines(section))
    return "\n".join(lines).rstrip("\n") + "\n"


def render_text(briefing: DailyBriefing) -> str:
    """`docs/72` §18."""
    return render_document_text(build_briefing_document(briefing))
