"""INV-8 data-quality revisions: a correction is a new vintage; earlier records are unchanged; later ones reflect it."""
from aci.coordinator import Coordinator, full_recompute, head_of
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import bars, end_time, revisions


def run(facts, tmp):
    st = FactStore()
    st.extend(sorted(facts, key=lambda f: (f.source_available_time, f.content_id())))
    c = Coordinator(st, SessionStatsStream(), tmp)
    c.advance(end_time(facts))
    return st, c


def test_revisions(tmp_path):
    base = bars()
    revs = revisions(base, frac=0.3)
    assert revs
    t_rev = min(f.source_available_time for f in revs)
    _, c0 = run(base, tmp_path / "a")
    st1, c1 = run(base + revs, tmp_path / "b")
    before0 = [r for r in c0.records() if r["eval_time"] < t_rev]
    before1 = [r for r in c1.records() if r["eval_time"] < t_rev]
    assert before0 == before1
    assert c1.head() == head_of(full_recompute(st1, SessionStatsStream(), end_time(base + revs)))
    assert c1.head() != c0.head()
    r = revs[0]
    v_before = {f.vintage for f in st1.as_of(r.source_available_time - 1) if f.base_identity() == r.base_identity()}
    v_after = {f.vintage for f in st1.as_of(r.source_available_time) if f.base_identity() == r.base_identity()}
    assert v_before == {1} and v_after == {2}
