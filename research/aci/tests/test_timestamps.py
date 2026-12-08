"""Timestamp integrity (owner review item 1; TIMESTAMP_SPEC.md v1.1). Five properties:
(1) late facts cannot be used before receipt; (2) reprocessing is deterministic; (3) replay does not depend on
arrival order; (4) corrections preserve original provenance; (5) nothing is silently back-dated."""
import random
from dataclasses import replace

import pytest

from aci.coordinator import Coordinator, full_recompute, head_of
from aci.schemas import Fact, SchemaError
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import MIN, bars, end_time, revisions
from test_inv9_causal_ordering import live_run, receipts


def test_1_no_use_before_receipt(tmp_path):
    rng = random.Random(4)
    recv = [(f.source_available_time + rng.choice([0, MIN, 20 * MIN, 400 * MIN]), f) for f in bars(n_sessions=4)]
    st, c = live_run(recv, tmp_path, order_seed=4)
    times = sorted({r["eval_time"] for r in c.records()})
    for t in times:
        for f in st.as_of(t):
            assert f.received_at <= t and f.effective_available_at <= t
    assert any(f.quality == "DELAYED_RECEIPT" for f in st.accepted())


def test_2_reprocessing_deterministic(tmp_path):
    """Reprocessing from the durable ingestion log (D-3) reproduces the store and the outputs exactly."""
    from aci.coordinator import Coordinator as C
    log = tmp_path / "ingest.jsonl"
    st = FactStore(log)
    c = C(st, SessionStatsStream(), tmp_path / "live", mode="LIVE")
    for r, f in sorted(receipts(bars(), seed=8), key=lambda x: x[0]):
        st.add(f, received_at=r)
        c.advance(r - 2 * MIN)
    c.advance(end_time(bars()) + 10 * MIN)
    for k in range(3):
        st2 = FactStore.open(log)
        assert [(f.content_id(), f.effective_available_at) for f in st2.accepted()] == \
               [(f.content_id(), f.effective_available_at) for f in st.accepted()]
        assert st2.frontier == st.frontier
        assert head_of(full_recompute(st2, SessionStatsStream(), c.watermark, mode="LIVE")) == c.head()


def test_3_replay_independent_of_arrival_order(tmp_path):
    facts = bars() + revisions(bars())
    heads = set()
    for k in range(4):
        st = FactStore()
        st.extend(random.Random(k).sample(facts, len(facts)))                      # replay: receipt assumed
        c = Coordinator(st, SessionStatsStream(), tmp_path / f"o{k}")
        c.advance(end_time(facts))
        heads.add(c.head())
        assert all(f.receipt_basis == "ASSUMED_AT_SOURCE_AVAILABILITY" for f in st.accepted())
    assert len(heads) == 1
    assert heads == {head_of(full_recompute(st, SessionStatsStream(), end_time(facts)))}


def test_4_corrections_preserve_provenance():
    base = bars()
    revs = revisions(base, frac=1.0)
    st = FactStore()
    st.extend(base + revs)
    r = revs[0]
    chain = [f for f, _status in st.provenance(r.base_identity())]
    assert [f.vintage for f in chain] == [1, 2]
    v1, v2 = chain
    orig = next(f for f in base if f.identity() == v1.identity())
    assert v1.content_id() == orig.content_id() and v1.payload == orig.payload    # original retained, unaltered
    assert v2.revision_of == v1.content_id()                                       # correction cites its original
    assert {f.vintage for f in st.as_of(v2.effective_available_at - 1) if f.base_identity() == r.base_identity()} == {1}
    assert {f.vintage for f in st.as_of(v2.effective_available_at) if f.base_identity() == r.base_identity()} == {2}
    with pytest.raises(SchemaError):
        Fact(r.source, r.series, r.key, r.source_event_time, r.source_available_time, 3, r.kind, r.payload).validate()


def test_5_never_backdated(tmp_path):
    st, _ = live_run(receipts(bars(), seed=2), tmp_path, order_seed=2)
    delivered = {f.identity(): f for f in bars()}
    for f in st.accepted():
        assert f.effective_available_at >= f.received_at
        assert f.effective_available_at >= f.source_available_time
        d = delivered[f.identity()]
        assert (f.source_event_time, f.source_available_time) == (d.source_event_time, d.source_available_time)
    f = st.accepted()[0]
    with pytest.raises(SchemaError):                                               # a backdated record cannot exist
        replace(f, effective_available_at=f.received_at - 1).validate()
    with pytest.raises(SchemaError):                                               # receipt times are set only at ingestion
        FactStore().add(f)
