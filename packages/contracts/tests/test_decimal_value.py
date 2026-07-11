"""Proves `DecimalValue` (ADR-0010) is exact, immutable, deterministic,
accepts zero/negative values (unlike `Price`), and never touches a
binary float at any stage."""

import dataclasses
import inspect
from decimal import Decimal

import pytest

from aurum_contracts.decimal_value import FEATURE_DECIMAL_CONTEXT, DecimalValue

# --- construction & basic correctness --------------------------------------


def test_decimal_value_from_str_parses_exact_mantissa_and_scale() -> None:
    value = DecimalValue.from_str("1.50")
    assert value.mantissa == 150
    assert value.scale == 2


def test_decimal_value_as_decimal_string_round_trips() -> None:
    for raw in ["1.50", "0", "-1.50", "0.00000001", "-0.5", "100"]:
        assert DecimalValue.from_str(raw).as_decimal_string() == raw


# --- zero and negative values are accepted (unlike Price) ------------------


def test_zero_value_is_accepted() -> None:
    value = DecimalValue(mantissa=0, scale=2)
    assert value.as_decimal_string() == "0.00"


def test_negative_value_is_accepted() -> None:
    value = DecimalValue.from_str("-1.50")
    assert value.mantissa == -150
    assert value.as_decimal_string() == "-1.50"


def test_zero_and_negative_policy_differs_from_price_by_design() -> None:
    """Computed features (slopes, signed distances, flat candles) are
    routinely zero or negative — DecimalValue must accept both."""
    assert DecimalValue(mantissa=0, scale=0).mantissa == 0
    assert DecimalValue(mantissa=-1, scale=0).mantissa == -1


# --- immutability ------------------------------------------------------


def test_decimal_value_is_immutable() -> None:
    value = DecimalValue.from_str("1.50")
    with pytest.raises(dataclasses.FrozenInstanceError):
        value.mantissa = 1  # type: ignore[misc]


# --- exact round-trip serialisation & determinism --------------------------


def test_equal_values_serialise_identically() -> None:
    a = DecimalValue.from_str("1.50")
    b = DecimalValue(mantissa=150, scale=2)
    assert a == b
    assert (
        dataclasses.asdict(a) == dataclasses.asdict(b) == {"mantissa": 150, "scale": 2}
    )


# --- trailing-zero / canonicalisation behaviour, mirroring ADR-0003 rule 4 -


def test_trailing_zero_is_not_auto_stripped() -> None:
    with_trailing_zero = DecimalValue.from_str("1.50")
    without_trailing_zero = DecimalValue.from_str("1.5")
    assert with_trailing_zero.mantissa == 150
    assert with_trailing_zero.scale == 2
    assert without_trailing_zero.mantissa == 15
    assert without_trailing_zero.scale == 1
    assert with_trailing_zero != without_trailing_zero
    assert with_trailing_zero.rescaled_mantissa(
        2
    ) == without_trailing_zero.rescaled_mantissa(2)


# --- scale boundaries are enforced (identical to Price) --------------------


def test_scale_zero_is_accepted() -> None:
    assert DecimalValue(mantissa=1, scale=0).scale == 0


def test_scale_eighteen_is_accepted() -> None:
    assert DecimalValue(mantissa=1, scale=18).scale == 18


def test_negative_scale_is_rejected() -> None:
    with pytest.raises(ValueError, match="scale must be between"):
        DecimalValue(mantissa=1, scale=-1)


def test_scale_beyond_maximum_is_rejected() -> None:
    with pytest.raises(ValueError, match="scale must be between"):
        DecimalValue(mantissa=1, scale=19)


# --- malformed numeric values fail ------------------------------------------


@pytest.mark.parametrize(
    "malformed",
    ["abc", "1.05.05", "", "1,05", "NaN", "Infinity", "-Infinity"],
)
def test_from_str_rejects_malformed_input(malformed: str) -> None:
    with pytest.raises(ValueError):
        DecimalValue.from_str(malformed)


def test_from_str_rejects_scientific_notation() -> None:
    with pytest.raises(ValueError, match="scientific notation"):
        DecimalValue.from_str("1.9E3")


# --- rescaling is exact, never lossy ----------------------------------------


def test_rescaled_mantissa_is_exact_integer_multiplication() -> None:
    value = DecimalValue.from_str("1.05")
    assert value.rescaled_mantissa(4) == 10500


def test_rescaled_mantissa_refuses_precision_loss() -> None:
    value = DecimalValue.from_str("1.05")
    with pytest.raises(ValueError, match="without loss"):
        value.rescaled_mantissa(1)


# --- from_decimal / to_decimal: the sanctioned computation entry/exit ------


def test_from_decimal_quantizes_to_declared_scale() -> None:
    value = DecimalValue.from_decimal(Decimal("1.005"), scale=2)
    # ROUND_HALF_EVEN: 1.005 at scale 2 -> 1.00 (banker's rounding to even)
    assert value.as_decimal_string() == "1.00"


def test_from_decimal_rounds_half_to_even() -> None:
    assert DecimalValue.from_decimal(Decimal("2.5"), scale=0).mantissa == 2
    assert DecimalValue.from_decimal(Decimal("3.5"), scale=0).mantissa == 4


def test_from_decimal_handles_negative_values() -> None:
    value = DecimalValue.from_decimal(Decimal("-1.5"), scale=1)
    assert value.as_decimal_string() == "-1.5"


def test_from_decimal_handles_exact_zero() -> None:
    value = DecimalValue.from_decimal(Decimal("0"), scale=2)
    assert value.mantissa == 0
    assert value.scale == 2
    assert value.as_decimal_string() == "0.00"


def test_from_decimal_rejects_non_finite() -> None:
    with pytest.raises(ValueError, match="finite"):
        DecimalValue.from_decimal(Decimal("Infinity"), scale=2)


def test_to_decimal_round_trips_exactly() -> None:
    value = DecimalValue.from_str("1.50")
    assert value.to_decimal() == Decimal("1.50")


def test_from_decimal_and_to_decimal_round_trip() -> None:
    original = Decimal("3.14159")
    value = DecimalValue.from_decimal(original, scale=5)
    assert value.to_decimal() == original


# --- pinned context is a stable, named constant -----------------------------


def test_feature_decimal_context_is_pinned() -> None:
    assert FEATURE_DECIMAL_CONTEXT.prec == 34
    from decimal import ROUND_HALF_EVEN

    assert FEATURE_DECIMAL_CONTEXT.rounding == ROUND_HALF_EVEN


# --- no float enters the canonical model ------------------------------------


def test_decimal_value_module_source_never_references_float() -> None:
    """Static proof, not just behavioural: mirrors test_price.py's own
    check for the identical property (ADR-0010 rule 8)."""
    import aurum_contracts.decimal_value as decimal_value_module

    source = inspect.getsource(decimal_value_module)
    assert "float(" not in source
    assert ": float" not in source
    assert "-> float" not in source
