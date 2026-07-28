"""The JSON renderer (`docs/72` §19, ADR-0056).

Walks `BriefingDocument` only, exactly like the other two renderers. The
one place JSON *encodes* differently is the empty list: it emits a
genuine empty array where the text-shaped renderers emit
`EMPTY_LIST_VALUE` (`document.py` docstring). No information differs.

`json.dumps` is called with `sort_keys=False` deliberately: key order is
already fixed by the IR's own hand-written tuple order, and sorting
would *destroy* that ordering rather than stabilise it.
"""

import json
from typing import Any

from aurum_core.operator.daily_briefing.document import (
    BriefingDocument,
    BriefingDocumentSection,
    BriefingField,
    BriefingItem,
    BriefingList,
    build_briefing_document,
)
from aurum_core.operator.daily_briefing.model import DailyBriefing

_JSON_INDENT = 2


def _fields_object(fields: tuple[BriefingField, ...]) -> list[dict[str, str]]:
    return [{"label": field.label, "value": field.value} for field in fields]


def _lists_object(lists: tuple[BriefingList, ...]) -> list[dict[str, Any]]:
    return [{"label": entry.label, "values": list(entry.values)} for entry in lists]


def _items_object(items: tuple[BriefingItem, ...]) -> list[dict[str, Any]]:
    return [
        {
            "key": item.key,
            "title": item.title,
            "fields": _fields_object(item.fields),
            "lists": _lists_object(item.lists),
        }
        for item in items
    ]


def _section_object(section: BriefingDocumentSection) -> dict[str, Any]:
    return {
        "key": section.key,
        "title": section.title,
        "fields": _fields_object(section.fields),
        "lists": _lists_object(section.lists),
        "items": _items_object(section.items),
    }


def render_document_json_object(document: BriefingDocument) -> dict[str, Any]:
    """`docs/72` §19. The plain-Python object form -- useful to a caller
    embedding the briefing in a larger payload without re-parsing the
    serialised string."""
    return {
        "title": document.title,
        "audit": {
            "fields": _fields_object(document.audit_fields),
            "source_artefacts": _items_object(document.audit_items),
        },
        "sections": [_section_object(section) for section in document.sections],
    }


def render_document_json(document: BriefingDocument) -> str:
    """`docs/72` §19. Always ends with exactly one trailing newline, so
    every renderer's output is byte-comparable the same way."""
    return (
        json.dumps(
            render_document_json_object(document),
            indent=_JSON_INDENT,
            sort_keys=False,
            ensure_ascii=False,
        )
        + "\n"
    )


def render_json_object(briefing: DailyBriefing) -> dict[str, Any]:
    """`docs/72` §19."""
    return render_document_json_object(build_briefing_document(briefing))


def render_json(briefing: DailyBriefing) -> str:
    """`docs/72` §19."""
    return render_document_json(build_briefing_document(briefing))
