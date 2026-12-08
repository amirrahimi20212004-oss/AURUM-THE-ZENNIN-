"""INV-5 recovery after interruption: a crash at any commit point leaves no partial output; resume == uninterrupted."""
import pytest

from aci.coordinator import FAULT_POINTS, Coordinator, InjectedFault
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import DAY, T0, bars, end_time, revisions


@pytest.mark.parametrize("point", FAULT_POINTS)
def test_crash_and_resume(tmp_path, point):
    facts = bars() + revisions(bars())
    st = FactStore()
    st.extend(sorted(facts, key=lambda f: (f.source_available_time, f.content_id())))
    ref = Coordinator(st, SessionStatsStream(), tmp_path / "ref")
    ref.advance(end_time(facts))
    root = tmp_path / "crash"
    c0 = Coordinator(st, SessionStatsStream(), root)
    c0.advance(T0 + 2 * DAY)
    committed = c0.records()
    c1 = Coordinator(st, SessionStatsStream(), root, fault=point)
    with pytest.raises(InjectedFault):
        c1.advance(T0 + 4 * DAY)
    c2 = Coordinator(st, SessionStatsStream(), root)
    assert c2.records() == committed                 # nothing partial is visible
    assert c2.watermark == c0.watermark
    c2.advance(end_time(facts))
    assert Coordinator(st, SessionStatsStream(), root).head() == ref.head()
