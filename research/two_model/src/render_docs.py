"""Fill {{TABLE}} placeholders in doc_templates/*.md from results/tables.json -> research/two_model/*.md."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
tables = json.load(open(ROOT / "results" / "tables.json"))
for tpl in (ROOT / "doc_templates").glob("*.md"):
    text = tpl.read_text()
    missing = set(re.findall(r"\{\{(\w+)\}\}", text)) - set(tables)
    if missing:
        raise SystemExit(f"{tpl.name}: missing tables {missing}")
    (ROOT / tpl.name).write_text(re.sub(r"\{\{(\w+)\}\}", lambda mm: tables[mm.group(1)], text))
    print("rendered", tpl.name)
