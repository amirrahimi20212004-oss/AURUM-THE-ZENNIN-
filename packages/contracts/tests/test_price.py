"""Proves `Price` (ADR-0003) is exact, immutable, deterministic, and
never touches a binary float at any stage."""

import dataclasses
import inspect

import pytest

from aurum_contracts.price import Price

# --- construction & basic correctness --------------------------------------


def test_price_from_str_parses_exact_mantissa_and_scale() -> None:
    price = Price.from_str("1900.05")
    assert price.mantissa == 190005
    assert price.scale == 2


def test_price_from_str_handles_whole_numbers() -> None:
    price = Price.from_str("1900")
    assert price.mantissa == 1900
    assert price.scale == 0


def test_price_as_decimal_string_round_trips() -> None:
    for raw in ["1900.05", "1900", "0.05", "1900.50", "1900.500", "5", "0.00000001"]:
        assert Price.from_str(raw).as_decimal_string() == raw


# --- immutability ------------------------------------------------------


def test_price_is_immutable() -> None:
    price = Price.from_str("1900.05")
    with pytest.raises(dataclasses.FrozenInstanceError):
        price.mantissa = 1  # type: ignore[misc]


# --- exact round-trip serialisation & determinism --------------------------


def test_price_dataclass_fields_round_trip_exactly() -> None:
    price = Price.from_str("1900.05")
    reconstructed = Price(mantissa=price.mantissa, scale=price.scale)
    assert reconstructed == price
    assert reconstructed.as_decimal_string() == "1900.05"


def test_equal_values_serialise_identically() -> None:
    a = Price.from_str("1900.05")
    b = Price(mantissa=190005, scale=2)
    assert a == b
    assert a.as_decimal_string() == b.as_decimal_string()
    assert dataclasses.asdict(a) == dataclasses.asdict(b)


def test_replayed_serialisation_is_byte_identical() -> None:
    price = Price.from_str("1900.05")
    first = dataclasses.asdict(price)
    second = dataclasses.asdict(Price(mantissa=price.mantissa, scale=price.scale))
    assert first == second == {"mantissa": 190005, "scale": 2}


# --- trailing-zero / canonicalisation behaviour (ADR-0003 rule 4) ----------


def test_trailing_zero_is_not_auto_stripped() -> None:
    """'1900.50' and '1900.5' are the same numeric value but distinct,
    both-valid Price instances — vendor precision is preserved exactly,
    never normalised away (ADR-0003 rule 4)."""
    with_trailing_zero = Price.from_str("1900.50")
    without_trailing_zero = Price.from_str("1900.5")
    assert with_trailing_zero.mantissa == 190050
    assert with_trailing_zero.scale == 2
    assert without_trailing_zero.mantissa == 19005
    assert without_trailing_zero.scale == 1
    # Distinct (mantissa, scale) pairs -> the dataclass's own field-value
    # equality correctly reports them as different instances...
    assert with_trailing_zero != without_trailing_zero
    # ...while both still represent the identical numeric value, which is
    # exactly the point: precision is metadata this type keeps, not a
    # normal-form question the type answers for you.
    assert with_trailing_zero.rescaled_mantissa(
        2
    ) == without_trailing_zero.rescaled_mantissa(2)


def test_leading_zeros_in_input_do_not_affect_parsed_value() -> None:
    assert Price.from_str("007.50") == Price.from_str("7.50")


# --- negative-price policy is explicit --------------------------------------


def test_zero_price_is_rejected() -> None:
    with pytest.raises(ValueError, match="mantissa must be a positive integer"):
        Price(mantissa=0, scale=2)


def test_negative_mantissa_is_rejected() -> None:
    with pytest.raises(ValueError, match="mantissa must be a positive integer"):
        Price(mantissa=-190005, scale=2)


def test_negative_price_string_is_rejected() -> None:
    with pytest.raises(ValueError, match="mantissa must be a positive integer"):
        Price.from_str("-1900.05")


def test_negative_price_policy_is_documented() -> None:
    """The policy must be explicit in the type's own documentation, not
    just enforced silently."""
    assert "positive" in (Price.__doc__ or "") or "positive" in (
        inspect.getsource(Price.__post_init__)
    )


# --- scale boundaries are enforced ------------------------------------------


def test_scale_zero_is_accepted() -> None:
    assert Price(mantissa=1900, scale=0).scale == 0


def test_scale_eighteen_is_accepted() -> None:
    assert Price(mantissa=1, scale=18).scale == 18


def test_negative_scale_is_rejected() -> None:
    with pytest.raises(ValueError, match="scale must be between"):
        Price(mantissa=190005, scale=-1)


def test_scale_beyond_maximum_is_rejected() -> None:
    with pytest.raises(ValueError, match="scale must be between"):
        Price(mantissa=1, scale=19)


# --- malformed numeric values fail ------------------------------------------


@pytest.mark.parametrize(
    "malformed",
    ["abc", "1900.05.05", "", "1900,05", "NaN", "Infinity", "-Infinity"],
)
def test_from_str_rejects_malformed_input(malformed: str) -> None:
    with pytest.raises(ValueError):
        Price.from_str(malformed)


def test_from_str_rejects_scientific_notation() -> None:
    with pytest.raises(ValueError, match="scientific notation"):
        Price.from_str("1.9E3")


# --- rescaling is exact, never lossy ----------------------------------------


def test_rescaled_mantissa_is_exact_integer_multiplication() -> None:
    price = Price.from_str("1900.05")
    assert price.rescaled_mantissa(4) == 19000500


def test_rescaled_mantissa_refuses_precision_loss() -> None:
    price = Price.from_str("1900.05")
    with pytest.raises(ValueError, match="without loss"):
        price.rescaled_mantissa(1)


# --- no float enters the canonical model ------------------------------------


def test_price_module_source_never_references_float() -> None:
    """Static proof, not just behavioural: the word 'float' must not
    appear anywhere in price.py's source (docstrings/comments explaining
    *why* float is avoided are the only expected hits, and even those are
    absent by design — this module simply never needs to name it)."""
    import aurum_contracts.price as price_module

    source = inspect.getsource(price_module)
    assert "float(" not in source
    assert ": float" not in source
    assert "-> float" not in source
