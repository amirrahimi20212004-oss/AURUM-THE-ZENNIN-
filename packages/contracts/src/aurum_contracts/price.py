"""Exact decimal price representation (ADR-0003).

`Price` represents a value as `mantissa * 10**-scale` — two plain
integers, never a binary float, at any stage of construction, parsing,
comparison, or serialisation. ADR-0003 records the full evaluation
(float / Decimal / fixed-point / mantissa+scale) that led here; this
module implements only the "Implementation Rules" section of that ADR.

`decimal.Decimal` is used internally, in `from_str` only, purely as an
exact string parser (its `as_tuple()` decomposes a decimal literal into
exact digits + exponent with zero binary rounding). `Price` itself never
stores or exposes a `Decimal` or a `float` — the stored representation
is always the two plain integers.
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

_MIN_SCALE = 0
_MAX_SCALE = 18


@dataclass(frozen=True, slots=True, kw_only=True)
class Price:
    """An exact price: `mantissa * 10**-scale`. Immutable. No float anywhere.

    Canonicalisation (ADR-0003 rule 4): trailing zeros are never
    auto-stripped. `Price(mantissa=190050, scale=2)` ("1900.50") and
    `Price(mantissa=19005, scale=1)` ("1900.5") are distinct, both valid,
    and each always serialises to its own exact bytes — preserving
    whatever precision the vendor actually reported.
    """

    mantissa: int
    scale: int

    def __post_init__(self) -> None:
        if self.mantissa <= 0:
            raise ValueError(
                f"mantissa must be a positive integer, got {self.mantissa}"
            )
        if not (_MIN_SCALE <= self.scale <= _MAX_SCALE):
            raise ValueError(
                f"scale must be between {_MIN_SCALE} and {_MAX_SCALE}, "
                f"got {self.scale}"
            )

    @classmethod
    def from_str(cls, value: str) -> "Price":
        """Parse an exact decimal string (e.g. '1900.05') with no float
        conversion at any point. Only plain decimal notation is accepted —
        no scientific notation, no NaN/Infinity.
        """
        try:
            parsed = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError(f"{value!r} is not a valid decimal number") from exc
        if not parsed.is_finite():
            raise ValueError(f"{value!r} is not a finite decimal number")
        sign, digits, exponent = parsed.as_tuple()
        if not isinstance(exponent, int) or exponent > 0:
            raise ValueError(
                f"{value!r} must be plain decimal notation (no scientific notation)"
            )
        mantissa = int("".join(str(d) for d in digits))
        if sign:
            mantissa = -mantissa
        return cls(mantissa=mantissa, scale=-exponent)

    def as_decimal_string(self) -> str:
        """Canonical human-readable decimal string, e.g. '1900.05'.

        Display/logging helper only — this is never the JSON wire format
        (ADR-0003 rule 5: the wire format is the structured
        {"mantissa": ..., "scale": ...} object, not a string).
        """
        digits = str(self.mantissa)
        if self.scale == 0:
            return digits
        if len(digits) <= self.scale:
            digits = digits.zfill(self.scale + 1)
        integer_part = digits[: len(digits) - self.scale]
        fractional_part = digits[len(digits) - self.scale :]
        return f"{integer_part}.{fractional_part}"

    def rescaled_mantissa(self, target_scale: int) -> int:
        """This price's mantissa expressed at `target_scale` decimal places.

        Exact integer multiplication — never float. `target_scale` must be
        >= this price's own scale (rescaling to fewer places would lose
        digits, which this method refuses rather than silently rounding).
        """
        if target_scale < self.scale:
            raise ValueError(
                f"cannot rescale to fewer decimal places "
                f"({self.scale} -> {target_scale}) without loss"
            )
        return self.mantissa * int(10 ** (target_scale - self.scale))
