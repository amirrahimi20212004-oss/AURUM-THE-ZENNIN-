"""`common.rng.SeededRng` — determinism (docs/02 P-01: "All randomness
is seeded and the seed recorded"). Pure, no database required.
"""

from aurum_core.common.rng import SeededRng


def test_same_seed_produces_identical_sequence() -> None:
    a = SeededRng(seed=42)
    b = SeededRng(seed=42)
    sequence_a = [a.random() for _ in range(20)]
    sequence_b = [b.random() for _ in range(20)]
    assert sequence_a == sequence_b


def test_different_seeds_produce_different_sequences() -> None:
    a = SeededRng(seed=1)
    b = SeededRng(seed=2)
    assert [a.random() for _ in range(10)] != [b.random() for _ in range(10)]


def test_seed_is_exposed_for_persistence() -> None:
    rng = SeededRng(seed=12345)
    assert rng.seed == 12345


def test_shuffled_does_not_mutate_input() -> None:
    rng = SeededRng(seed=7)
    original = [1, 2, 3, 4, 5]
    shuffled = rng.shuffled(original)
    assert original == [1, 2, 3, 4, 5]
    assert sorted(shuffled) == original


def test_shuffled_is_reproducible_given_same_seed() -> None:
    values = list(range(50))
    first = SeededRng(seed=99).shuffled(values)
    second = SeededRng(seed=99).shuffled(values)
    assert first == second


def test_sample_returns_distinct_elements_without_replacement() -> None:
    rng = SeededRng(seed=3)
    population = list(range(100))
    sampled = rng.sample(population, 10)
    assert len(sampled) == len(set(sampled)) == 10


def test_choices_with_replacement_can_repeat_elements() -> None:
    rng = SeededRng(seed=1)
    # With a population of size 1, every draw must be that one element —
    # a deterministic way to prove replacement (not exhaustion) is used.
    result = rng.choices_with_replacement(["only"], 25)
    assert result == ["only"] * 25


def test_choices_with_replacement_rejects_empty_population() -> None:
    import pytest

    rng = SeededRng(seed=1)
    with pytest.raises(ValueError, match="non-empty"):
        rng.choices_with_replacement([], 5)


def test_randint_is_within_bounds() -> None:
    rng = SeededRng(seed=5)
    for _ in range(200):
        value = rng.randint(1, 6)
        assert 1 <= value <= 6
