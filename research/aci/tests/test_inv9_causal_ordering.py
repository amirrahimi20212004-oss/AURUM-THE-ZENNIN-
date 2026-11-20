"""INV-9 causal ordering (TIMESTAMP_SPEC.md v1.1). Given the same recorded receipt times, delivery order is
irrelevant. A delayed fact becomes effective at receipt. A fact whose effective time would fall inside an
already-processed interval becomes effective just after the frontier. Source timestamps are never altered."""
import random

from aci.coordinator import Coordinator, full_recompute, head_of
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import MIN, T0, bars

L = 5 * MIN


def receipts(facts, seed, extra=()):
    rng = random.Random(seed)
    out = [(f.source_available_time + rng.randrange(0, 3 * MIN), f) for f in facts]
    return out + list(extra)


def live_run(recv, tmp, order_seed):
    """recv: list of (received_at, fact). Facts are delivered at their receipt tick, in a seeded random order."""
    rng = random.Random(order_seed)
    pending = sorted(recv, key=lambda x: x[0])
    st = FactStore()
    c = Coordinator(st, SessionStatsStream(), tmp, mode="LIVE", lateness_ns=L)
    tick, i = T0, 0
    end = max(r for r, _ in pending) + 2 * L
    while tick <= end:
        batch = []
        while i < len(pending) and pending[i][0] <= tick:
            batch.append(pending[i])
            i += 1
        rng.shuffle(batch)
        for r, f in batch:
            st.add(f, received_at=r, frontier=c.watermark)
        c.advance(tick)
        tick += MIN
    return st, c


def test_delivery_order_irrelevant_given_receipts(tmp_path):
    recv = receipts(bars(), seed=1)
    st1, c1 = live_run(recv, tmp_path / "a", order_seed=1)
    st2, c2 = live_run(list(reversed(recv)), tmp_path / "b", order_seed=99)
    assert c1.head() == c2.head()
    assert c1.head() == head_of(full_recompute(st1, SessionStatsStream(), c1.watermark, mode="LIVE"))


def test_delayed_fact_effective_at_receipt(tmp_path):
    facts = bars()
    victim, rest = facts[3], facts[:3] + facts[4:]
    r_late = victim.source_available_time + 50 * L
    base = receipts(rest, seed=1)
    _, c0 = live_run(base, tmp_path / "a", order_seed=1)
    st1, c1 = live_run(base + [(r_late, victim)], tmp_path / "b", order_seed=1)
    got = [f for f in st1.accepted() if f.identity() == victim.identity()][0]
    assert got.source_available_time == victim.source_available_time            # source time untouched
    assert got.source_event_time == victim.source_event_time
    assert got.received_at == r_late and got.effective_available_at == r_late
    assert got.quality == "DELAYED_RECEIPT"
    before = lambda c: [r for r in c.records() if r["eval_time"] < r_late]
    assert before(c0) == before(c1)                                               # not used before receipt


def test_receipt_behind_frontier_becomes_effective_after_frontier(tmp_path):
    facts = bars()
    st = FactStore()
    c = Coordinator(st, SessionStatsStream(), tmp_path, mode="LIVE")
    for f in facts[1:]:
        st.add(f, received_at=f.source_available_time, frontier=c.watermark)
    c.advance(facts[-1].source_available_time)
    W = c.watermark
    old_records = c.records()
    status = st.add(facts[0], received_at=facts[0].source_available_time, frontier=W)  # stale receipt stamp
    got = [f for f in st.accepted() if f.identity() == facts[0].identity()][0]
    assert status == "ACCEPTED_LATE" and got.quality == "LATE_AFTER_FRONTIER"
    assert got.effective_available_at == W + 1
    assert got.source_available_time == facts[0].source_available_time
    c.advance(W + MIN)
    assert c.records()[:len(old_records)] == old_records                          # processed history unchanged
