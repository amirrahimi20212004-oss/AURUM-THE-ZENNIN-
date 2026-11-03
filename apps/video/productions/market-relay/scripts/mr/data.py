"""Evidence for episode 09: project/evidence.json, written by scripts/evidence.py.

Scenes and the script read figures only through `E`, so a number on screen
or in the narration is always a claim with a source (QA checks that no
other figure appears).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def evidence() -> dict[str, Any]:
    return json.loads((ROOT / "project" / "evidence.json").read_text())


class _Claims:
    def __getitem__(self, cid: str) -> str:
        return evidence()["claims"][cid]["display"]

    def value(self, cid: str) -> Any:
        return evidence()["claims"][cid]["value"]

    def speak(self, cid: str) -> str:
        c = evidence()["claims"][cid]
        return c["speak"] if c["speak"] is not None else c["display"]


E = _Claims()


def series(name: str) -> Any:
    return evidence()["series"][name]


_TOKEN = re.compile(r"\{([a-z0-9_]+)(:speak)?\}")


def resolve(template: str) -> str:
    """'{dv_base}' -> '+0.046R'; '{dv_base:speak}' -> 'zero point zero four six R'."""
    return _TOKEN.sub(
        lambda m: E.speak(m.group(1)) if m.group(2) else E[m.group(1)], template
    )


def resolved_script() -> dict[str, Any]:
    script = json.loads((ROOT / "project" / "script.json").read_text())
    for c in script["cues"]:
        c["caption_template"] = c["caption"]
        c["caption"] = resolve(c["caption"])
        if c.get("head"):
            c["head"] = resolve(c["head"]).upper()
        if "speak" in c:
            c["speak"] = resolve(c["speak"])
    return script
