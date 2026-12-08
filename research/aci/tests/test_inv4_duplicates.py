"""INV-4 duplicates (Phase 1, D-4): exact re-delivery is idempotent; a conflicting delivery is never resolved by
arrival order. It makes the datum CONFLICTED (withdrawn) while two contents are effective, keeps both versions, and
is reported."""
from dataclasses import replace

from aci.coordinator import Coordinator, full_recompute, head_of
from aci.store import CONFLICTED, FactStore
from aci.stream import SessionStatsStream
from fixtures import bars, end_time


def run(facts, tmp):
    st = FactStore()
    statuses = st.extend(facts)
    c = Coordinator(st, SessionStatsStream(), tmp)
    c.advance(end_time(facts))
    return st, c, statuses


def test_exact_duplicates_noop(tmp_path):
    facts = bars()
    _, c1, _ = run(facts, tmp_path / "a")
    st2, c2, statuses = run(facts + facts[:20], tmp_path / "b")
    assert c2.head() == c1.head()
    assert statuses.count("DUPLICATE") == 20


def test_conflicting_duplicate_withdrawn_and_reported(tmp_path):
    facts = bars()
    bad = replace(facts[5], payload=dict(facts[5].payload, close=-1.0))
    st, c, statuses = run(facts + [bad], tmp_path / "a")
    assert statuses[-1] == "CONFLICT"
    assert st.visible(facts[5].base_identity(), end_time(facts)) == CONFLICTED
    assert all(f.base_identity() != facts[5].base_identity() for f in st.as_of(end_time(facts)))
    conf = st.conflicts()
    assert len(conf) == 1 and {cid for cid, _ in conf[0]["versions"]} == {facts[5].content_id(), bad.content_id()}
    assert c.head() == head_of(full_recompute(st, SessionStatsStream(), end_time(facts)))
    assert c.health(0).counts["conflicts_total"] == 1
