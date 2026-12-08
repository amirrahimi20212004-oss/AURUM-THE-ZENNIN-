"""Phase 1 (ACI D-1 … D-4) behavioural tests and in-suite mutation tests.

Each `prop_*` function checks one guarantee end to end and returns True / False. The ordinary tests assert the
property holds. The mutation tests re-introduce the original defective behaviour (monkeypatch) and assert that the
same property then FAILS, i.e. the tests detect the defect.
"""
import hashlib
import json
import random
from dataclasses import replace

import pytest

import aci.store as S
from aci.coordinator import Coordinator, MissingFrontierContext, full_recompute, head_of
from aci.ingestion_log import IngestionLog, LogCorrupted
from aci.schemas import Fact
from aci.store import CONFLICTED, FactStore
from aci.stream import SessionStatsStream
from fixtures import DAY, MIN, T0, bars, end_time, revisions

sys_ledger = __import__("ledger")


def conflicting(f, close=-1.0):
    return replace(f, payload=dict(f.payload, close=close))


def correction(of: Fact, vintage=2, close=1.0, lag=MIN):
    return Fact(of.source, of.series, of.key, of.source_event_time, of.source_available_time + lag, vintage,
                of.kind, dict(of.payload, close=close), revision_of=of.content_id())


# ============================================================== D-1 mandatory frontier
def prop_late_fact_never_enters_processed_history(tmp) -> bool:
    facts = bars()
    st = FactStore()
    c = Coordinator(st, SessionStatsStream(), tmp)
    st.extend(facts[1:])
    c.advance(end_time(facts))
    committed, W = c.records(), c.watermark
    st.add(facts[0])                    # receipt (= source availability) far behind the committed frontier
    f0 = [f for f in st.accepted() if f.identity() == facts[0].identity()][0]
    c.advance(end_time(facts) + MIN)
    return (f0.effective_available_at == W + 1 and f0.quality == "LATE_AFTER_FRONTIER"
            and f0.source_available_time == facts[0].source_available_time
            and c.records()[:len(committed)] == committed
            and c.head() == head_of(full_recompute(st, SessionStatsStream(), c.watermark)))


def test_late_fact_after_frontier_advancement(tmp_path):
    assert prop_late_fact_never_enters_processed_history(tmp_path)


def test_missing_frontier_context_rejected(tmp_path):
    facts = bars()
    st = FactStore(tmp_path / "log.jsonl")
    st.extend(facts)
    Coordinator(st, SessionStatsStream(), tmp_path / "out").advance(end_time(facts))
    with pytest.raises(MissingFrontierContext):                  # a store that does not know the frontier
        Coordinator(FactStore(), SessionStatsStream(), tmp_path / "out")
    fresh = FactStore()
    fresh.extend(facts)
    fresh.commit_frontier(T0, "other")                           # a frontier behind the workflow's watermark
    with pytest.raises(MissingFrontierContext):
        Coordinator(fresh, SessionStatsStream(), tmp_path / "out")
    with pytest.raises(TypeError):                               # the caller can no longer supply a frontier
        st.add(facts[0], received_at=None, frontier=0)


def test_ingestion_modes_initial_normal_late_replay(tmp_path):
    facts = bars(n_sessions=2)
    log = tmp_path / "log.jsonl"
    st = FactStore(log)
    assert st.frontier is None                                   # INITIAL: no consumer committed yet
    assert st.add(facts[0]) == "ACCEPTED"
    c = Coordinator(st, SessionStatsStream(), tmp_path / "out")
    c.advance(facts[5].source_available_time)                    # NORMAL: frontier now committed
    assert st.frontier == c.watermark
    assert st.add(facts[10], received_at=facts[10].source_available_time) == "ACCEPTED"   # ahead of frontier
    assert st.add(facts[1]) == "ACCEPTED_LATE"                   # LATE: behind the frontier
    st2 = FactStore.open(log)                                    # REPLAY: re-decided, identical
    assert [(f.content_id(), f.effective_available_at, f.quality) for f in st2.accepted()] == \
           [(f.content_id(), f.effective_available_at, f.quality) for f in st.accepted()]


def test_incremental_equals_full_under_late_duplicates_conflicts_corrections(tmp_path):
    for seed in range(8):
        rng = random.Random(seed)
        base = bars(seed=seed, n_sessions=rng.randint(2, 5), n_bars=rng.randint(4, 10))
        extra = revisions(base, seed=seed + 50, frac=0.2)
        extra += [conflicting(f, close=rng.uniform(1, 2)) for f in rng.sample(base, 2)]
        extra += rng.sample(base, 3)                                                     # exact duplicates
        st = FactStore()
        c = Coordinator(st, SessionStatsStream(), tmp_path / f"s{seed}")
        pool = sorted(base, key=lambda f: f.source_available_time) + extra
        cut = len(base) // 2
        for i, f in enumerate(pool):
            st.add(f, received_at=f.source_available_time + rng.choice([0, MIN, 5 * MIN]))
            if i == cut or rng.random() < 0.1:
                c.advance(f.source_available_time)
        c.advance(end_time(pool) + 10 * MIN)
        assert c.head() == head_of(full_recompute(st, SessionStatsStream(), c.watermark))


# ============================================================== D-2 correction provenance
def prop_invalid_corrections_refused() -> bool:
    base = bars(n_sessions=1, n_bars=4)
    v1, other = base[0], base[1]
    st = FactStore()
    st.extend(base)
    good = correction(v1)
    orphan = replace(good, revision_of="0" * 64)
    wrong_datum = Fact(other.source, other.series, other.key, other.source_event_time,
                       other.source_available_time + MIN, 2, "MEASUREMENT", dict(other.payload), revision_of=v1.content_id())
    skipped = replace(good, vintage=3)
    original_citing = Fact(v1.source, v1.series, v1.key, v1.source_event_time + 7, v1.source_available_time + 7, 1,
                           "MEASUREMENT", dict(v1.payload), revision_of=v1.content_id())
    got = [st.add(x) for x in (orphan, wrong_datum, skipped, original_citing, good)]
    vis = {f.content_id() for f in st.as_of(end_time(base) + DAY)}
    return (got == ["PENDING_CORRECTION", "REJECTED_INVALID_CORRECTION", "REJECTED_INVALID_CORRECTION",
                    "REJECTED_INVALID_CORRECTION", "ACCEPTED"]
            and not vis & {orphan.content_id(), wrong_datum.content_id(), skipped.content_id(),
                           original_citing.content_id()}
            and good.content_id() in vis and other.content_id() in vis)


def test_invalid_correction_references(tmp_path):
    assert prop_invalid_corrections_refused()


def test_circular_correction_references_impossible_and_rejected():
    v1 = bars(n_sessions=1, n_bars=1)[0]
    v2 = correction(v1)
    v3 = correction(v2, vintage=3)
    st = FactStore()
    st.extend([v1, v2, v3])
    # content addressing: changing revision_of changes the content id, so a self- or mutual citation cannot be built
    assert replace(v2, revision_of=v2.content_id()).content_id() != v2.content_id()
    back = Fact(v1.source, v1.series, v1.key, v1.source_event_time, v1.source_available_time + 5 * MIN, 2, "MEASUREMENT",
                dict(v1.payload, close=7.0), revision_of=v3.content_id())          # v2 citing v3: points forward
    sibling = replace(back, revision_of=v2.content_id(), payload=dict(v1.payload, close=8.0))   # v2 citing a v2
    assert st.add(back) == "REJECTED_INVALID_CORRECTION"
    assert st.add(sibling) == "REJECTED_INVALID_CORRECTION"
    assert [f.vintage for f in st.lineage(v3.content_id())] == [3, 2, 1]


def test_immutable_correction_lineage():
    v1 = bars(n_sessions=1, n_bars=1)[0]
    v2 = correction(v1, lag=10 * MIN)
    v3 = correction(v2, vintage=3, close=2.0, lag=10 * MIN)
    st = FactStore()
    st.extend([v1, v2, v3])
    base = v1.base_identity()
    chain = st.lineage(v3.content_id())
    assert [f.content_id() for f in chain] == [v3.content_id(), v2.content_id(), v1.content_id()]
    stored = {f.content_id(): f for f in st.accepted()}
    assert stored[v1.content_id()].payload == v1.payload and stored[v1.content_id()].source_available_time == \
        v1.source_available_time                                                          # originals untouched
    assert st.visible(base, v2.source_available_time - 1).content_id() == v1.content_id()
    assert st.visible(base, v2.source_available_time).content_id() == v2.content_id()
    assert st.visible(base, v3.source_available_time).content_id() == v3.content_id()
    assert [s for _f, s in st.provenance(base)] == ["ACCEPTED", "ACCEPTED", "ACCEPTED"]


def test_pending_correction_promoted_when_original_arrives():
    v1 = bars(n_sessions=1, n_bars=1)[0]
    v2 = correction(v1)
    st = FactStore()
    assert st.add(v2) == "PENDING_CORRECTION"
    assert st.as_of(end_time([v2]) + DAY) == []
    assert st.add(v1) == "ACCEPTED"
    assert [f.content_id() for f in st.as_of(end_time([v2]) + DAY)] == [v2.content_id()]
    assert st.pending() == []


# ============================================================== D-3 durable ingestion log
def _drive(st, c, facts, rng):
    for f in facts:
        st.add(f, received_at=f.source_available_time + rng.choice([0, MIN]))
        if rng.random() < 0.15:
            c.advance(f.source_available_time)


def prop_restart_reconstructs(tmp) -> bool:
    facts = bars(n_sessions=4) + revisions(bars(n_sessions=4))
    facts.sort(key=lambda f: f.source_available_time)
    half = len(facts) // 2
    ref_st = FactStore()
    ref_c = Coordinator(ref_st, SessionStatsStream(), tmp / "ref")
    _drive(ref_st, ref_c, facts, random.Random(1))
    ref_c.advance(end_time(facts) + 10 * MIN)
    log = tmp / "ingest.jsonl"
    st = FactStore(log)
    c = Coordinator(st, SessionStatsStream(), tmp / "run")
    rng = random.Random(1)
    _drive(st, c, facts[:half], rng)
    try:
        st2 = FactStore.open(log)                                    # process restart
        c2 = Coordinator(st2, SessionStatsStream(), tmp / "run")
    except Exception:
        return False
    _drive(st2, c2, facts[half:], rng)
    c2.advance(end_time(facts) + 10 * MIN)
    return c2.head() == ref_c.head() and st2.counts == ref_st.counts and st2.frontier == ref_st.frontier


def test_persistent_ingestion_across_restart(tmp_path):
    assert prop_restart_reconstructs(tmp_path)


def test_byte_identical_replay(tmp_path):
    facts = bars() + revisions(bars()) + [conflicting(bars()[7])]
    heads, logs = [], []
    for k in ("a", "b"):
        log = tmp_path / f"{k}.jsonl"
        st = FactStore(log)
        c = Coordinator(st, SessionStatsStream(), tmp_path / f"out_{k}")
        _drive(st, c, sorted(facts, key=lambda f: f.source_available_time), random.Random(3))
        c.advance(end_time(facts) + 10 * MIN)
        heads.append(c.head())
        logs.append(log.read_bytes())
    assert logs[0] == logs[1] and heads[0] == heads[1]
    st3 = FactStore.open(tmp_path / "a.jsonl")
    assert head_of(full_recompute(st3, SessionStatsStream(), st3.frontier)) == heads[0]


def _rehash(lines):
    prev, out = sys_ledger.GENESIS, []
    for line in lines:
        rec = json.loads(line)
        body = {k: v for k, v in rec.items() if k not in ("prev_hash", "record_hash")}
        h = hashlib.sha256((prev + sys_ledger._canon(body)).encode()).hexdigest()
        out.append(sys_ledger._canon(dict(body, prev_hash=prev, record_hash=h)))
        prev = h
    return out


def test_corrupted_ingestion_log_detected(tmp_path):
    facts = bars(n_sessions=2) + revisions(bars(n_sessions=2))
    log = tmp_path / "log.jsonl"
    st = FactStore(log)
    c = Coordinator(st, SessionStatsStream(), tmp_path / "out")
    _drive(st, c, sorted(facts, key=lambda f: f.source_available_time), random.Random(5))
    c.advance(end_time(facts))
    lines = log.read_text().splitlines()

    def write(ls, name):
        p = tmp_path / name
        p.write_text("\n".join(ls) + "\n")
        return p

    edited = list(lines)
    edited[3] = edited[3].replace('"close":', '"close":1', 1)
    for bad in (write(edited, "edit.jsonl"),                                  # byte edit
                write(lines[:4] + lines[5:], "delete.jsonl"),                 # missing entry
                write(lines[:4] + [lines[5], lines[4]] + lines[6:], "swap.jsonl"),   # reordered
                write(lines[:5] + [lines[4]] + lines[5:], "dup.jsonl")):     # duplicated entry
        with pytest.raises(LogCorrupted):
            FactStore.open(bad)
    with pytest.raises(LogCorrupted):                                         # partial final line (crash mid-write)
        FactStore.open(write(lines[:-1] + [lines[-1][:40]], "partial.jsonl"))
    rec = json.loads(lines[2])                                                # semantic tamper, chain re-hashed
    assert rec["kind"] == "DELIVERY"
    rec["effective_available_at"] -= 1
    forged = _rehash(lines[:2] + [json.dumps(rec)] + lines[3:])
    with pytest.raises(LogCorrupted):
        FactStore.open(write(forged, "forged.jsonl"))
    trunc = FactStore.open(write(lines[:-3], "trunc.jsonl"))                  # tail truncation: a valid prefix ...
    with pytest.raises(MissingFrontierContext):                               # ... loses the frontier: refused
        Coordinator(trunc, SessionStatsStream(), tmp_path / "out")
    other = FactStore(tmp_path / "other.jsonl")                               # a different history whose frontier
    other.extend(bars(seed=99, n_sessions=2))                                 # is ahead of the watermark ...
    other.commit_frontier(c.watermark + DAY, "x")
    with pytest.raises(LogCorrupted):                                         # ... lacks the pinned entry: refused
        Coordinator(FactStore.open(tmp_path / "other.jsonl"), SessionStatsStream(), tmp_path / "out")


# ============================================================== D-4 duplicates and conflicts
def test_identical_duplicate_idempotent(tmp_path):
    facts = bars()
    st1 = FactStore()
    c1 = Coordinator(st1, SessionStatsStream(), tmp_path / "a")
    st1.extend(facts)
    c1.advance(end_time(facts))
    st2 = FactStore()
    c2 = Coordinator(st2, SessionStatsStream(), tmp_path / "b")
    st2.extend(facts)
    statuses = [st2.add(f, received_at=f.source_available_time + 3 * MIN) for f in facts[:10]]   # later copies
    c2.advance(end_time(facts))
    assert statuses == ["DUPLICATE"] * 10
    assert c2.head() == c1.head()


def test_conflicting_duplicate_detected_and_resolved():
    facts = bars(n_sessions=1, n_bars=3)
    a = facts[1]
    b = conflicting(a)
    st = FactStore()
    st.extend(facts)
    assert st.add(b, received_at=a.source_available_time + 2 * MIN) == "CONFLICT"
    base, t_b = a.base_identity(), a.source_available_time + 2 * MIN
    assert st.visible(base, t_b - 1).content_id() == a.content_id()        # history before the conflict kept
    assert st.visible(base, t_b) == CONFLICTED                              # withdrawn, not arrival-resolved
    (conf,) = st.conflicts()
    assert {cid for cid, _ in conf["versions"]} == {a.content_id(), b.content_id()} and conf["conflicted_from"] == t_b
    fix = correction(a, close=a.payload["close"], lag=10 * MIN)               # resolution: v2 cites version a
    assert st.add(fix) == "ACCEPTED"
    assert st.visible(base, fix.source_available_time).content_id() == fix.content_id()
    assert {s for _f, s in st.provenance(base)} == {"ACCEPTED", "CONFLICT"}


def prop_conflicts_order_free(tmp) -> bool:
    base = bars(n_sessions=3)
    batch = base + [conflicting(base[4]), conflicting(base[9], 2.0)] + base[:5] + revisions(base, seed=9, frac=0.3)
    results = set()
    for k in range(5):
        st = FactStore()
        for f in random.Random(k).sample(batch, len(batch)):
            st.add(f)
        c = Coordinator(st, SessionStatsStream(), tmp / f"o{k}")
        c.advance(end_time(batch))
        views = tuple(tuple(f.content_id() for f in st.as_of(t)) for t in range(T0, end_time(batch), 7 * MIN))
        results.add((c.head(), views, json.dumps(st.conflicts(), sort_keys=True)))
    return len(results) == 1


def test_arrival_orders_with_conflicting_duplicates(tmp_path):
    assert prop_conflicts_order_free(tmp_path)


# ============================================================== mutation tests (original defects restored)
def test_mutant_frontier_optional_is_detected(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "effective_availability",
                        lambda a, r, w: (max(a, r), "DELAYED_RECEIPT" if r > a else "OK"))     # frontier ignored
    assert not prop_late_fact_never_enters_processed_history(tmp_path)


def test_mutant_no_lineage_validation_is_detected(monkeypatch):
    orig = FactStore._classify

    def no_lineage(self, f):
        return orig(self, replace(f, vintage=1, revision_of=None)) if f.vintage > 1 or f.revision_of else orig(self, f)
    monkeypatch.setattr(FactStore, "_classify", no_lineage)
    assert not prop_invalid_corrections_refused()


def test_mutant_non_durable_log_is_detected(tmp_path, monkeypatch):
    orig = IngestionLog.append

    def memory_only(self, body):                                             # log kept in memory, never persisted
        chain, self._chain = self._chain, None
        try:
            return orig(self, body)
        finally:
            self._chain = chain
    monkeypatch.setattr(IngestionLog, "append", memory_only)
    assert not prop_restart_reconstructs(tmp_path)


def test_mutant_first_copy_wins_is_detected(tmp_path, monkeypatch):
    def first_copy(copies, t):
        vis = [c for c in copies if c.effective_available_at <= t]
        return vis[0] if vis else None                                       # arrival order decides
    monkeypatch.setattr(FactStore, "_canonical", staticmethod(first_copy))
    assert not prop_conflicts_order_free(tmp_path)


def test_mutant_receipt_ignored_is_detected(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "effective_availability", lambda a, r, w: (a, "OK"))         # v1.0-style back-dating
    from aci.schemas import SchemaError
    victim = bars()[3]
    st = FactStore()
    with pytest.raises(SchemaError):                       # the schema invariant effective >= received_at refuses it
        st.add(victim, received_at=victim.source_available_time + 4 * DAY)
    assert st.accepted() == [] and len(st.log) == 0        # nothing admitted, nothing logged
