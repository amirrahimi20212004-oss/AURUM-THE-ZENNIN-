"""Exact decimal representation for computed feature values (ADR-0010).

`DecimalValue` is `Price`'s sibling, not its replacement: same mantissa +
scale shape, same never-float discipline, but scoped to **derived/
computed** decimal quantities (moving averages, ATR, ratios, percentiles,
slopes, distances) rather than exact vendor-sourced prices. `Price`
(ADR-0003) remains the sole type for raw prices; the two never compete
for the same field.

`decimal.Decimal`, under the pinned `FEATURE_DECIMAL_CONTEXT`, is the
only arithmetic mechanism permitted to produce a `DecimalValue` — never
`float`, at any stage. `Decimal` itself is never the stored, passed, or
serialised representation, exactly as ADR-0003 ruled for `Price`.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Context, Decimal, InvalidOperation

_MIN_SCALE = 0
_MAX_SCALE = 18

FEATURE_DECIMAL_CONTEXT = Context(prec=34, rounding=ROUND_HALF_EVEN)
"""Pinned once, used by every computation that produces a `DecimalValue`
(ADR-0010 rule 5). 34 significant digits matches IEEE 854/general-
decimal-arithmetic's decimal128 precision — generous enough that no
realistic feature computation exhausts it. `ROUND_HALF_EVEN` (banker's
rounding) is the IEEE 754-2008 default and bias-free under repeated
aggregation."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DecimalValue:
    """An exact computed value: `mantissa * 10**-scale`. Immutable. No
    float anywhere. Unlike `Price`, `mantissa` may be zero or negative —
    computed features (slopes, signed distances, flat candles) routinely
    are.
    """

    mantissa: int
    scale: int

    def __post_init__(self) -> None:
        if not (_MIN_SCALE <= self.scale <= _MAX_SCALE):
            raise ValueError(
                f"scale must be between {_MIN_SCALE} and {_MAX_SCALE}, "
                f"got {self.scale}"
            )

    @classmethod
    def from_decimal(cls, value: Decimal, *, scale: int) -> "DecimalValue":
        """Quantize a `decimal.Decimal` (computed under
        `FEATURE_DECIMAL_CONTEXT`) to `scale` decimal places and decompose
        into `(mantissa, scale)`. This is the only sanctioned entry point
        from computation into `DecimalValue` (ADR-0010 rule 6).
        """
        if not value.is_finite():
            raise ValueError(f"{value!r} is not a finite decimal value")
        quantum = Decimal(1).scaleb(-scale, context=FEATURE_DECIMAL_CONTEXT)
        quantized = value.quantize(
            quantum, rounding=ROUND_HALF_EVEN, context=FEATURE_DECIMAL_CONTEXT
        )
        sign, digits, exponent = quantized.as_tuple()
        if not isinstance(exponent, int):
            raise ValueError(f"{value!r} is not a finite decimal value")
        mantissa = int("".join(str(d) for d in digits))
        if sign:
            mantissa = -mantissa
        # exponent may differ from -scale if quantize needed extra
        # digits to represent an exact zero (e.g. Decimal('0E+2')); the
        # quantum forces the common case, this handles the edge case
        # defensively so the stored scale always matches exactly.
        if -exponent != scale:
            mantissa *= 10 ** (scale + exponent)
        return cls(mantissa=mantissa, scale=scale)

    @classmethod
    def from_str(cls, value: str) -> "DecimalValue":
        """Parse an exact decimal string, mirroring `Price.from_str` —
        no float conversion, no scientific notation, no NaN/Infinity.
        Unlike `Price.from_str`, zero and negative values are accepted.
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
        """Canonical human-readable decimal string, e.g. '-1.50', '0.00'.
        Display/logging helper only — never the JSON wire format."""
        sign = "-" if self.mantissa < 0 else ""
        digits = str(abs(self.mantissa))
        if self.scale == 0:
            return f"{sign}{digits}"
        if len(digits) <= self.scale:
            digits = digits.zfill(self.scale + 1)
        integer_part = digits[: len(digits) - self.scale]
        fractional_part = digits[len(digits) - self.scale :]
        return f"{sign}{integer_part}.{fractional_part}"

    def rescaled_mantissa(self, target_scale: int) -> int:
        """Exact integer rescale, identical contract to `Price`'s method
        (refuses lossy narrowing)."""
        if target_scale < self.scale:
            raise ValueError(
                f"cannot rescale to fewer decimal places "
                f"({self.scale} -> {target_scale}) without loss"
            )
        return self.mantissa * int(10 ** (target_scale - self.scale))

    def to_decimal(self) -> Decimal:
        """Return the exact `decimal.Decimal` this value represents —
        for use only as an input to further pinned-context computation
        (e.g. feeding one feature's output into another's EMA
        recurrence), never for storage or serialisation."""
        return Decimal(self.mantissa).scaleb(
            -self.scale, context=FEATURE_DECIMAL_CONTEXT
        )
