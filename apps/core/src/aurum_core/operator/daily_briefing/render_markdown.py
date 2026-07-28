"""The Markdown renderer (`docs/72` §17, ADR-0056).

Walks `BriefingDocument` only -- never `DailyBriefing` directly
(`document.py` docstring: that restriction is what keeps the three
renderers equivalent by construction). Emits a strictly hierarchical
document: `#` title, `##` section, `###` item, so the structure is
recoverable by a parser, which is exactly what the renderer-equivalence
tests do.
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


def _field_line(field: BriefingField) -> str:
    return f"- **{field.label}**: {field.value}"


def _list_lines(entry: BriefingList) -> list[str]:
    values = entry.values if entry.values else (EMPTY_LIST_VALUE,)
    return [f"**{entry.label}**:", "", *[f"- {value}" for value in values]]


def _item_lines(item: BriefingItem, *, heading: str) -> list[str]:
    lines = [f"{heading} {item.title}", ""]
    if item.fields:
        lines.extend(_field_line(field) for field in item.fields)
        lines.append("")
    for entry in item.lists:
        lines.extend(_list_lines(entry))
        lines.append("")
    return lines


def _section_lines(section: BriefingDocumentSection) -> list[str]:
    lines = [f"## {section.title}", ""]
    if section.fields:
        lines.extend(_field_line(field) for field in section.fields)
        lines.append("")
    for entry in section.lists:
        lines.extend(_list_lines(entry))
        lines.append("")
    for item in section.items:
        lines.extend(_item_lines(item, heading="###"))
    return lines


def render_document_markdown(document: BriefingDocument) -> str:
    """`docs/72` §17. Always ends with exactly one trailing newline --
    a stable, byte-comparable output (ADR-0056 Consequences)."""
    lines = [f"# {document.title}", "", f"## {AUDIT_SECTION_TITLE}", ""]
    lines.extend(_field_line(field) for field in document.audit_fields)
    lines.append("")
    for item in document.audit_items:
        lines.extend(_item_lines(item, heading="###"))
    for section in document.sections:
        lines.extend(_section_lines(section))
    return "\n".join(lines).rstrip("\n") + "\n"


def render_markdown(briefing: DailyBriefing) -> str:
    """`docs/72` §17."""
    return render_document_markdown(build_briefing_document(briefing))
