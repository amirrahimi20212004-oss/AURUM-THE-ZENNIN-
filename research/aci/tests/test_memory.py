"""Memory seed (AR-5 item 2): reproducible at the pinned commit; negatives first; as-of visibility; repackaging check."""
import json
from pathlib import Path

from aci.memory.index import MemoryIndex
from aci.memory.seed import build, is_negative

SEED = Path(__file__).resolve().parents[1] / "memory_seed"


def test_seed_reproducible_at_pinned_commit():
    m = json.loads((SEED / "SEED_MANIFEST.json").read_text())
    findings, m2 = build(m["pinned_commit"])
    assert m2["content_hash"] == m["content_hash"]
    assert m["counts"] == dict(registry=118, findings_map=113, knowledge_base=9)
    assert len(findings) == m["n_findings"] == 240


def test_negative_findings_first():
    idx = [json.loads(l) for l in (SEED / "findings.jsonl").read_text().splitlines()]
    flags = [is_negative(d["finding_class"], d["status"], d["verdict"]) for d in idx]
    first_pos = flags.index(False)
    assert all(flags[:first_pos]) and not any(flags[first_pos:])


def test_visibility_as_of():
    mi = MemoryIndex.load(SEED / "findings.jsonl")
    earliest = min(f.learned_at for f in mi.visible(10**20))
    assert mi.visible(earliest - 1) == []
    assert all(f.learned_at <= earliest for f in mi.visible(earliest))
    for f in mi.visible(10**20):
        if f.source_kind == "KNOWLEDGE_BASE":
            assert f.learned_at >= 1_700_000_000 * 10**9


def test_repackaging_check_flags_known_overlap():
    mi = MemoryIndex.load(SEED / "findings.jsonl")
    hits = mi.repackaging_check(10**20, dict(family="MECH-OPT", hypothesis="negative naive-sign QQQ GEX day predicts last 30 minute momentum",
                                             mechanism="dealer gamma hedging amplifies moves"))
    ids = {h["experiment_id"] for h in hits}
    assert "O1" in ids
    zone = mi.repackaging_check(10**20, dict(hypothesis="supply demand zone touched rebound revisited broken continuation"))
    assert any(h["experiment_id"].startswith("ONZ") for h in zone)


def test_search_deterministic():
    mi = MemoryIndex.load(SEED / "findings.jsonl")
    a = mi.search(10**20, "pre-FOMC drift")
    b = mi.search(10**20, "pre-FOMC drift")
    assert [f.finding_id for _, f in a] == [f.finding_id for _, f in b] and a
