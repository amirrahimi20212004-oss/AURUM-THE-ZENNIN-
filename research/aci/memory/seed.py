"""EME memory seed from existing authorised research records (AR-5 item 2).

Sources, read from git at a pinned commit (so the seed is reproducible forever):
* research/two_model/EXPERIMENT_REGISTRY.csv   -> REGISTRY_ROW findings
* research/mbil/FINDINGS_MAP.csv               -> FINDINGS_MAP_ROW findings
* research/market_intelligence/knowledge_base/ -> KNOWLEDGE_BASE findings

learned_at (visibility time) is conservative:
* registry and findings-map rows: the commit time at which the row's exact current content first appeared in the file;
* knowledge-base entries: max(the entry's own learned_at, the commit time the file first appeared).

Seed order puts negative findings first (rejected, negative, NO-GO, blocked, inconclusive) and positives last.
No market data is read.
Usage (repo root):  python3 -I research/aci/memory/seed.py build [<commit>]
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "research") not in sys.path:
    sys.path.insert(0, str(ROOT / "research"))
from aci.canon import canon, chash  # noqa: E402
from aci.schemas import FindingRecord  # noqa: E402

REG = "research/two_model/EXPERIMENT_REGISTRY.csv"
FMAP = "research/mbil/FINDINGS_MAP.csv"
KB = "research/market_intelligence/knowledge_base"
OUT = ROOT / "research/aci/memory_seed"
NEG_WORDS = ("REJECT", "NEGATIVE", "NO-GO", "NO_GO", "STOP", "BLOCK", "INCONCLUSIVE", "INSUFFICIENT", "INVALID",
             "NOT_TESTED", "CLOSED", "FAIL")


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def iso_to_ns(s: str) -> int:
    import datetime as dt
    return int(dt.datetime.fromisoformat(s).timestamp()) * 1_000_000_000


def first_appearance(path: str, key: str, at: str) -> dict:
    """(row key, row hash) -> ns of the first commit (<= at) whose version of `path` contains that exact row."""
    first: dict = {}
    for line in git("log", "--reverse", "--format=%H %cI", at, "--", path).splitlines():
        h, t = line.split(" ", 1)
        try:
            rows = list(csv.DictReader(io.StringIO(git("show", f"{h}:{path}"))))
        except subprocess.CalledProcessError:
            continue
        for r in rows:
            first.setdefault((r.get(key, ""), chash(r)), iso_to_ns(t))
    return first


def is_negative(*texts) -> bool:
    u = " ".join(texts).upper()
    return any(w in u for w in NEG_WORDS)


def build(at: str) -> tuple[list[FindingRecord], dict]:
    reg_rows = list(csv.DictReader(io.StringIO(git("show", f"{at}:{REG}"))))
    fm_rows = list(csv.DictReader(io.StringIO(git("show", f"{at}:{FMAP}"))))
    fm_by = {r["experiment_id"]: r for r in fm_rows}
    reg_first, fm_first = first_appearance(REG, "experiment_id", at), first_appearance(FMAP, "experiment_id", at)
    out = []
    for r in reg_rows:
        fm = fm_by.get(r["experiment_id"], {})
        out.append(FindingRecord(
            finding_id=f"REG:{r['experiment_id']}", source_kind="REGISTRY_ROW", experiment_id=r["experiment_id"],
            family=r["family"], finding_class=fm.get("finding_class", "UNMAPPED"), status=r["status"],
            verdict=r["verdict"], hypothesis=r["hypothesis"], mechanism=r["mechanism"],
            data_exposure=fm.get("data_exposure", r.get("data_status", "")),
            learned_at=reg_first[(r["experiment_id"], chash(r))],
            learned_at_basis="git commit time of first appearance of this exact registry row",
            evidence_refs=(f"{REG}#{r['experiment_id']}@{at[:12]}",)).validate())
    for r in fm_rows:
        out.append(FindingRecord(
            finding_id=f"FMAP:{r['experiment_id']}", source_kind="FINDINGS_MAP_ROW", experiment_id=r["experiment_id"],
            family=r["family"], finding_class=r["finding_class"], status=r["status"], verdict=r["verdict"],
            hypothesis=r["tested_specification"], mechanism=r.get("mechanism_adequately_tested", ""),
            data_exposure=r["data_exposure"], learned_at=fm_first[(r["experiment_id"], chash(r))],
            learned_at_basis="git commit time of first appearance of this exact findings-map row",
            evidence_refs=(f"{FMAP}#{r['experiment_id']}@{at[:12]}",)).validate())
    kb_files = sorted(p for p in git("ls-tree", "--name-only", f"{at}:{KB}").split() if p.endswith(".json"))
    for name in kb_files:
        rel = f"{KB}/{name}"
        d = json.loads(git("show", f"{at}:{rel}"))
        commit_t = iso_to_ns(git("log", "--reverse", "--format=%cI", at, "--", rel).splitlines()[0])
        own = iso_to_ns(d["result"]["learned_at"])
        out.append(FindingRecord(
            finding_id=f"KB:{d['finding_id']}", source_kind="KNOWLEDGE_BASE",
            experiment_id=d["experiment"].get("experiment_id", d["finding_id"]),
            family=d["experiment"].get("experiment_type", ""), finding_class=d["result"].get("validation_status", ""),
            status=d["result"].get("outcome", ""), verdict=str(d["result"].get("summary", ""))[:2000],
            hypothesis=str(d["experiment"].get("related_hypothesis", "")), mechanism=str(d.get("lesson", ""))[:2000],
            data_exposure=json.dumps(d.get("scope", {}).get("evidence_window", "")), learned_at=max(own, commit_t),
            learned_at_basis="max(knowledge-base learned_at, git commit time of first appearance)",
            evidence_refs=(f"{rel}@{at[:12]}",)).validate())
    out.sort(key=lambda f: (0 if is_negative(f.finding_class, f.status, f.verdict) else 1, f.finding_id))
    manifest = dict(pinned_commit=at, counts=dict(registry=len(reg_rows), findings_map=len(fm_rows), knowledge_base=len(kb_files)),
                    n_findings=len(out), n_negative_first=sum(is_negative(f.finding_class, f.status, f.verdict) for f in out),
                    content_hash=chash([f.content_hash() for f in out]),
                    source_blob_hashes={p: git("rev-parse", f"{at}:{p}").strip() for p in (REG, FMAP, KB)},
                    label="METADATA", evidence_mode="REPLAY")
    return out, manifest


def write(at: str):
    OUT.mkdir(parents=True, exist_ok=True)
    findings, manifest = build(at)
    from dataclasses import asdict
    (OUT / "findings.jsonl").write_text("".join(canon(asdict(f)) + "\n" for f in findings))
    (OUT / "SEED_MANIFEST.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return manifest


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"]:
        commit = sys.argv[2] if len(sys.argv) > 2 else git("rev-parse", "HEAD").strip()
        print(json.dumps(write(commit), indent=1))
    else:
        print(__doc__)
