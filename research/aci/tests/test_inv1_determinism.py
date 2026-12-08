"""INV-1 deterministic reproducibility: same information and versions -> identical outputs (and = full recompute)."""
import subprocess
import sys
from pathlib import Path

from aci.coordinator import Coordinator, full_recompute, head_of
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import bars, end_time, revisions


def run(tmp, facts):
    st = FactStore()
    st.extend(sorted(facts, key=lambda f: (f.source_available_time, f.content_id())))
    c = Coordinator(st, SessionStatsStream(), tmp)
    c.advance(end_time(facts))
    return st, c


def test_two_runs_identical_and_equal_full(tmp_path):
    facts = bars() + revisions(bars())
    st1, c1 = run(tmp_path / "a", facts)
    _, c2 = run(tmp_path / "b", facts)
    assert c1.head() == c2.head()
    assert c1.head() == head_of(full_recompute(st1, SessionStatsStream(), end_time(facts)))


def test_separate_process_identical(tmp_path):
    facts = bars() + revisions(bars())
    _, c1 = run(tmp_path / "a", facts)
    here = Path(__file__).resolve().parent
    code = (f"import sys; sys.path[:0]=[{str(here.parents[1])!r},{str(here)!r}];"
            "from test_inv1_determinism import run; from fixtures import bars, revisions; import pathlib;"
            f"print(run(pathlib.Path({str(tmp_path / 'c')!r}), bars()+revisions(bars()))[1].head())")
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True).stdout.strip()
    assert out == c1.head()


def test_equivalence_property_many_seeds(tmp_path):
    """Randomised property check: incremental == full recomputation across 12 fixture seeds with revisions and
    duplicate re-deliveries, advanced in random chunks."""
    import random
    from fixtures import T0
    for seed in range(12):
        rng = random.Random(seed)
        facts = bars(seed=seed, n_sessions=rng.randint(2, 7), n_bars=rng.randint(3, 15))
        facts += revisions(facts, seed=seed + 100, frac=rng.random() * 0.4)
        st = FactStore()
        st.extend(sorted(facts, key=lambda f: (f.source_available_time, f.content_id())))
        st.extend(rng.sample(facts, k=min(5, len(facts))))                 # duplicates: no-ops
        c = Coordinator(st, SessionStatsStream(alpha=rng.choice([0.1, 0.2, 0.5])), tmp_path / f"s{seed}")
        for cut in sorted(rng.randint(T0, end_time(facts)) for _ in range(4)) + [end_time(facts)]:
            c.advance(cut)
        assert c.head() == head_of(full_recompute(st, c.stream, end_time(facts)))
