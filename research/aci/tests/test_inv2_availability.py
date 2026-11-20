"""INV-2 availability: truncation, future perturbation and a planted future fact."""
from dataclasses import replace

from aci.coordinator import Coordinator, full_recompute
from aci.schemas import Fact
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import DAY, MIN, T0, bars, end_time, revisions


def records_upto(facts, T, tmp):
    st = FactStore()
    st.extend(sorted(facts, key=lambda f: (f.source_available_time, f.content_id())))
    c = Coordinator(st, SessionStatsStream(), tmp)
    c.advance(end_time(facts))
    return [r for r in c.records() if r["eval_time"] <= T], st


def test_prefix_truncation(tmp_path):
    facts = bars() + revisions(bars())
    for i, T in enumerate((T0 + 2 * DAY + 5 * MIN, T0 + 4 * DAY, T0 + 5 * DAY + 7 * MIN)):
        full, _ = records_upto(facts, T, tmp_path / f"f{i}")
        trunc = [f for f in facts if f.source_available_time <= T]
        st = FactStore()
        st.extend(sorted(trunc, key=lambda f: (f.source_available_time, f.content_id())))
        c = Coordinator(st, SessionStatsStream(), tmp_path / f"t{i}")
        c.advance(T)
        assert c.records() == full


def test_future_perturbation(tmp_path):
    facts = bars() + revisions(bars())
    T = T0 + 3 * DAY
    base, _ = records_upto(facts, T, tmp_path / "a")
    pert = [replace(f, payload=dict(f.payload, close=f.payload["close"] * 1.7)) if f.source_available_time > T else f
            for f in facts]
    assert records_upto(pert, T, tmp_path / "b")[0] == base


def test_planted_future_fact_invisible(tmp_path):
    facts = bars()
    T = T0 + 3 * DAY
    late = Fact("synthetic", "bar", "S0000", T0 + MIN, T0 + 300 * DAY, 9, "MEASUREMENT",
                dict(close=1e6, high=1e6, low=1e6), revision_of="planted")
    base, _ = records_upto(facts, T, tmp_path / "a")
    planted, st = records_upto(facts + [late], T, tmp_path / "b")
    assert planted == base
    assert all(f.vintage != 9 for f in st.as_of(T))
    assert [r for r in full_recompute(st, SessionStatsStream(), T)] == base
