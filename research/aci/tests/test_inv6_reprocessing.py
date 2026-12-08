"""INV-6 reprocessing: a version change recomputes into a new namespace; the old namespace is untouched."""
import hashlib

from aci.coordinator import Coordinator, full_recompute, head_of
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import bars, end_time


def tree_hash(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.iterdir())}


def test_new_version_namespace(tmp_path):
    facts = bars()
    st = FactStore()
    st.extend(facts)
    v1, v2 = SessionStatsStream(alpha=0.2), SessionStatsStream(alpha=0.3)
    assert v1.version != v2.version
    c1 = Coordinator(st, v1, tmp_path)
    c1.advance(end_time(facts))
    before = tree_hash(c1.ns)
    c2 = Coordinator(st, v2, tmp_path)
    c2.advance(end_time(facts))
    assert tree_hash(c1.ns) == before
    assert c2.ns != c1.ns
    assert c2.head() == head_of(full_recompute(st, v2, end_time(facts)))
    assert c2.head() != c1.head()
