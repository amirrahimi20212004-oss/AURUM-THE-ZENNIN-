"""INV-4 duplicates: exact re-delivery is a no-op; conflicting duplicates are quarantined and counted."""
from dataclasses import replace

from aci.coordinator import Coordinator
from aci.store import FactStore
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


def test_conflicting_duplicate_quarantined(tmp_path):
    facts = bars()
    bad = replace(facts[5], payload=dict(facts[5].payload, close=-1.0))
    _, c1, _ = run(facts, tmp_path / "a")
    st2, c2, statuses = run(facts + [bad], tmp_path / "b")
    assert statuses[-1] == "QUARANTINED"
    assert c2.head() == c1.head()                    # downstream sees the first accepted version only
    assert [q.content_id() for q in st2.quarantine] == [bad.content_id()]
    assert c2.health(0).counts["quarantined_total"] == 1
