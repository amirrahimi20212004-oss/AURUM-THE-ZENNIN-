"""INV-3 state persistence: checkpoint -> new process object -> continue == uninterrupted."""
import random

from aci.coordinator import Coordinator
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import T0, bars, end_time, revisions


def test_restarts_at_random_cuts(tmp_path):
    facts = bars(n_sessions=8) + revisions(bars(n_sessions=8))
    st = FactStore()
    st.extend(sorted(facts, key=lambda f: (f.source_available_time, f.content_id())))
    ref = Coordinator(st, SessionStatsStream(), tmp_path / "ref")
    ref.advance(end_time(facts))
    rng = random.Random(7)
    for trial in range(5):
        cuts = sorted(rng.randint(T0, end_time(facts)) for _ in range(6)) + [end_time(facts)]
        root = tmp_path / f"r{trial}"
        for cut in cuts:
            c = Coordinator(st, SessionStatsStream(), root)        # fresh object: state comes only from the checkpoint
            c.advance(cut)
        c = Coordinator(st, SessionStatsStream(), root)
        assert c.head() == ref.head()
        assert c.state_hash() == ref.state_hash()
