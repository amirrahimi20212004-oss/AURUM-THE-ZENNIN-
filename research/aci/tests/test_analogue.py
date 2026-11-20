"""Descriptive analogue retrieval: outcome visibility (F-7), embargo, OOD / ignorance, determinism, no predictive fields."""
import random
from dataclasses import asdict

from aci.analogue import EpisodeIndex
from aci.schemas import FORBIDDEN_PREDICTIVE_KEYS, EpisodeIndexEntry
from fixtures import DAY, T0


def episodes(n=80, seed=5):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        a = T0 + i * DAY
        out.append(EpisodeIndexEntry(f"E{i:03d}", a, {"state": "expanding" if i % 2 else "neutral"},
                                     {"rv": rng.gauss(1, 0.2), "trend": rng.gauss(0, 1)},
                                     ({"name": "move_next_session", "value": rng.gauss(0, 1), "available_time": a + DAY},),
                                     "synthetic"))
    return out


def all_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from all_keys(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from all_keys(v)


def test_outcomes_only_if_available_and_embargo():
    idx = EpisodeIndex(episodes())
    T = T0 + 60 * DAY
    r = idx.query(T, {"state": "neutral"}, {"rv": 1.0, "trend": 0.0}, k=5, embargo_ns=2 * DAY, min_visible=10)
    for nb in r.neighbours:
        e = next(x for x in idx.entries if x.episode_id == nb["episode_id"])
        assert e.anchor_time <= T - 2 * DAY
    late = EpisodeIndexEntry("LATE", T0 + 59 * DAY, {"state": "neutral"}, {"rv": 1.0, "trend": 0.0},
                             ({"name": "move_next_session", "value": 99.0, "available_time": T0 + 61 * DAY},), "synthetic")
    r2 = EpisodeIndex(episodes() + [late]).query(T, {"state": "neutral"}, {"rv": 1.0, "trend": 0.0}, k=5, min_visible=10)
    assert r2.neighbours[0]["episode_id"] == "LATE"          # it is the nearest analogue ...
    assert r2.outcome_summary["move_next_session"]["n"] == len(r2.neighbours) - 1   # ... but its outcome is unknown at T
    assert r2.outcome_summary["move_next_session"]["q90"] < 50


def test_ignorance_outputs():
    idx = EpisodeIndex(episodes())
    few = idx.query(T0 + 5 * DAY, {"state": "neutral"}, {"rv": 1.0, "trend": 0.0}, min_visible=20)
    assert few.status == "NO_COMPARABLE_HISTORY"
    far = idx.query(T0 + 79 * DAY, {"state": "neutral"}, {"rv": 25.0, "trend": 40.0}, min_visible=10)
    assert far.ood and far.status == "NO_COMPARABLE_HISTORY"
    none = idx.query(T0 + 79 * DAY, {"state": "never_seen"}, {"rv": 1.0, "trend": 0.0}, min_visible=10)
    assert none.status == "NO_COMPARABLE_HISTORY" and none.n_visible == 0


def test_deterministic_and_descriptive():
    idx = EpisodeIndex(episodes())
    q = (T0 + 79 * DAY, {"state": "expanding"}, {"rv": 1.1, "trend": 0.2})
    a, b = idx.query(*q, min_visible=10), idx.query(*q, min_visible=10)
    assert asdict(a) == asdict(b)
    assert a.predictive_status == "NOT_ESTABLISHED"
    assert not set(all_keys(asdict(a))) & set(FORBIDDEN_PREDICTIVE_KEYS)
