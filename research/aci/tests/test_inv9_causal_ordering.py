"""INV-9 causal ordering (LIVE mode): arrival order within the lateness window does not matter; a fact arriving after
the frontier passed it is re-stamped (never back-dated) and leaves earlier records unchanged."""
import random

from aci.coordinator import Coordinator, full_recompute, head_of
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import MIN, T0, bars, end_time

L = 5 * MIN


def live_run(facts, tmp, seed, late=()):
    rng = random.Random(seed)
    arrivals = [(f.available_time + rng.randrange(0, L - 1), rng.random(), f) for f in facts]
    arrivals += [(arr, 0.0, f) for arr, f in late]
    arrivals.sort(key=lambda x: (x[0], x[1]))
    st = FactStore()
    c = Coordinator(st, SessionStatsStream(), tmp, mode="LIVE", lateness_ns=L)
    tick, i, statuses = T0, 0, []
    end = max(a for a, _, _ in arrivals) + 2 * L
    while tick <= end:
        batch = []
        while i < len(arrivals) and arrivals[i][0] <= tick:
            batch.append(arrivals[i][2])
            i += 1
        rng.shuffle(batch)
        for f in batch:
            statuses.append((f, st.add(f, mode="LIVE", frontier=c.watermark)))
        c.advance(tick)
        tick += MIN
    return st, c, statuses


def test_order_within_window_irrelevant(tmp_path):
    facts = bars()
    st1, c1, s1 = live_run(facts, tmp_path / "a", seed=1)
    st2, c2, s2 = live_run(facts, tmp_path / "b", seed=2)
    assert all(s == "ACCEPTED" for _, s in s1 + s2)
    assert c1.head() == c2.head()
    assert c1.head() == head_of(full_recompute(st1, SessionStatsStream(), c1.watermark, mode="LIVE"))


def test_late_fact_restamped_not_backdated(tmp_path):
    facts = bars()
    victim = facts[3]
    rest = facts[:3] + facts[4:]
    arrival = victim.available_time + 50 * L
    st0, c0, _ = live_run(rest, tmp_path / "a", seed=1)
    st1, c1, statuses = live_run(rest, tmp_path / "b", seed=1, late=[(arrival, victim)])
    status = [s for f, s in statuses if f is victim][0]
    assert status == "RESTAMPED"
    stamped = [f for f in st1.accepted() if f.identity() == victim.identity()][0]
    assert stamped.quality == "RESTAMPED_LATE" and stamped.available_time > victim.available_time
    assert stamped.available_time > arrival - L - MIN       # stamped at the frontier, i.e. near receipt
    before = lambda c: [r for r in c.records() if r["eval_time"] < stamped.available_time]
    assert before(c0) == before(c1)
    assert c1.head() == head_of(full_recompute(st1, SessionStatsStream(), c1.watermark, mode="LIVE"))
