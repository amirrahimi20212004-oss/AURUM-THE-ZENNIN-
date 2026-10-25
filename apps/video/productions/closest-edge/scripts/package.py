"""Build final/AURUM_VIDEO_02_EDITABLE.zip: everything needed to edit and re-render.

The archive mirrors apps/video/, so it runs on its own: episode 02, the series
engine it imports (episode 01's gsv, encoder and fonts), the evidence reader
and the style bible. Videos are left out; they are rebuilt from the scripts.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parents[1]
OUT = ROOT / "final" / "AURUM_VIDEO_02_EDITABLE.zip"
TOP = "AURUM_VIDEO_02_EDITABLE"

README = """# Aurum Research 02: editable project

This archive mirrors the repository layout (apps/video/), so it runs on its own.

| path | what |
|---|---|
| productions/closest-edge/ | episode 02: script, evidence, scenes, narration, docs, QA |
| productions/gold-sweeps/scripts/gsv/ | the series design system (episode 01's engine), imported by episode 02 |
| productions/gold-sweeps/scripts/render.py | the series encoder and its master profile |
| productions/gold-sweeps/assets/fonts/ | Montserrat (SIL OFL) |
| productions/AURUM_VIDEO_STYLE_BIBLE.md | the rules |
| src/aurum_video/ | the evidence reader (git blobs at pinned commits) |

Render (needs Python 3.12 with numpy and pillow, and ffmpeg with libx264; festival with
cmu_us_slt_arctic_hts only if a narration line changes):

    cd productions/closest-edge
    python scripts/render.py                 # the final: native Ultra HD 4K, 2160x3840
    python scripts/render.py --res 1080      # a 1080x1920 preview

project/evidence.json is included, so rendering needs no git. Re-extracting figures
(scripts/evidence.py) and QA's cross-episode checks need the full repository with the
research branches fetched. Edit guide: productions/closest-edge/README.md.
"""


def files() -> list[tuple[Path, str]]:
    out = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if (
            p.is_dir()
            or rel.parts[0] in ("renders", ".venv")
            or p.suffix in (".mp4", ".zip")
            or "__pycache__" in rel.parts
        ):
            continue
        out.append((p, f"productions/closest-edge/{rel}"))
    gs = ROOT.parent / "gold-sweeps"
    for p in [
        *sorted((gs / "scripts" / "gsv").glob("*.py")),
        gs / "scripts" / "render.py",
        *sorted((gs / "assets" / "fonts").glob("*")),
    ]:
        out.append((p, f"productions/gold-sweeps/{p.relative_to(gs)}"))
    out.append(
        (
            ROOT.parent / "AURUM_VIDEO_STYLE_BIBLE.md",
            "productions/AURUM_VIDEO_STYLE_BIBLE.md",
        )
    )
    for n in ("__init__.py", "sources.py", "contract.py"):
        out.append((APP / "src" / "aurum_video" / n, f"src/aurum_video/{n}"))
    return out


def main() -> None:
    items = files()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{TOP}/README.md", README)
        for src, arc in items:
            z.write(src, f"{TOP}/{arc}")
    print(
        f"{len(items) + 1} files, {OUT.stat().st_size // 1024:,} KB -> {OUT.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
