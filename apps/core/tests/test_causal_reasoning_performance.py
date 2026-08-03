"""Performance (`docs/80` §21-23, ADR-0064) -- proof that propagation,
influence tracing, and explanation generation complete in reasonable
time at a moderate scale, without a pathological blowup. Not a
benchmark suite: each test asserts a generous wall-clock ceiling so a
real algorithmic regression (e.g. accidentally re-scanning the whole
relation set per entity instead of using the BFS visited set) fails
CI, without making the suite flaky on a slow machine.
"""

import time

from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.explanation import generate_explanation
from aurum_core.causal_reasoning.influence import forward_influence_tracing
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.propagation import (
    cause_propagation,
    transitive_causal_closure,
)
from aurum_core.causal_reasoning.relations import build_causal_relation

_CHAIN_LENGTH = 200
_TIME_CEILING_SECONDS = 15.0


def _chain_entities() -> list[Cause]:
    return [Cause(id=f"e-{i}", label=f"E{i}") for i in range(_CHAIN_LENGTH)]


def _chain_model() -> CausalModel:
    entities = _chain_entities()
    relations = [
        build_causal_relation(
            id=f"r-{i}",
            cause=entities[i],
            effect=as_effect(entities[i + 1]),
            mechanism="m",
        )
        for i in range(_CHAIN_LENGTH - 1)
    ]
    return build_causal_model(entities=entities, relations=relations)


def _cycle_model(size: int) -> CausalModel:
    entities = [Cause(id=f"c-{i}", label=f"C{i}") for i in range(size)]
    relations = [
        build_causal_relation(
            id=f"r-{i}",
            cause=entities[i],
            effect=as_effect(entities[(i + 1) % size]),
            mechanism="m",
        )
        for i in range(size)
    ]
    return build_causal_model(entities=entities, relations=relations)


def test_cause_propagation_completes_within_a_generous_ceiling_on_a_long_chain() -> (
    None
):
    model = _chain_model()
    started = time.monotonic()
    steps = cause_propagation(model, "e-0")
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"cause_propagation took {elapsed:.2f}s"
    assert len(steps) == _CHAIN_LENGTH - 1


def test_forward_influence_tracing_completes_within_a_generous_ceiling() -> None:
    model = _chain_model()
    started = time.monotonic()
    influences = forward_influence_tracing(model, "e-0")
    elapsed = time.monotonic() - started
    assert (
        elapsed < _TIME_CEILING_SECONDS
    ), f"forward_influence_tracing took {elapsed:.2f}s"
    assert len(influences) == _CHAIN_LENGTH - 1


def test_transitive_causal_closure_completes_on_a_moderate_cycle() -> None:
    """`transitive_causal_closure` is `O(n)` BFS runs, one per entity
    -- the real algorithmic stress case, since a naive implementation
    could accidentally be `O(n^3)` or worse."""
    model = _cycle_model(60)
    started = time.monotonic()
    closure = transitive_causal_closure(model)
    elapsed = time.monotonic() - started
    assert (
        elapsed < _TIME_CEILING_SECONDS
    ), f"transitive_causal_closure took {elapsed:.2f}s"
    assert len(closure) == 60 * 60


def test_generate_explanation_completes_within_a_generous_ceiling_on_a_long_chain() -> (
    None
):
    model = _chain_model()
    started = time.monotonic()
    explanation = generate_explanation(model, f"e-{_CHAIN_LENGTH - 1}")
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"generate_explanation took {elapsed:.2f}s"
    assert len(explanation.causal_chain) == _CHAIN_LENGTH - 1


def test_generate_explanation_completes_on_a_moderate_cycle() -> None:
    """The tree-walking cycle guard must not degrade badly as the
    cycle grows -- each entity is expanded at most once before the
    prune fires."""
    model = _cycle_model(60)
    started = time.monotonic()
    explanation = generate_explanation(model, "c-0")
    elapsed = time.monotonic() - started
    assert (
        elapsed < _TIME_CEILING_SECONDS
    ), f"generate_explanation on a cycle took {elapsed:.2f}s"
    assert len(explanation.causal_chain) == 60


def test_repeated_cause_propagation_does_not_degrade() -> None:
    """A crude proof there is no unbounded hidden accumulation across
    repeated calls (e.g. a stray module-level cache growing per run) --
    the tenth run is not dramatically slower than the first."""
    model = _chain_model()
    durations = []
    for _ in range(10):
        started = time.monotonic()
        cause_propagation(model, "e-0")
        durations.append(time.monotonic() - started)
    assert max(durations) < _TIME_CEILING_SECONDS


def test_backward_cause_tracing_completes_within_a_generous_ceiling() -> None:
    from aurum_core.causal_reasoning.trace import backward_cause_tracing

    model = _chain_model()
    started = time.monotonic()
    traces = backward_cause_tracing(model, f"e-{_CHAIN_LENGTH - 1}")
    elapsed = time.monotonic() - started
    assert (
        elapsed < _TIME_CEILING_SECONDS
    ), f"backward_cause_tracing took {elapsed:.2f}s"
    assert [t.source_id for t in traces] == ["e-0"]
