"""`CandidateLike` — a structural `Protocol` matching the fields `risk`
needs from a `SetupCandidate` (`strategies.framework`), without `risk`
importing `strategies` (docs/03 §4: `risk` may import only `common`,
`registry`, `audit` — `strategies` is explicitly forbidden). Mirrors
`strategies.framework.types`'s own `MarketViewLike`/`FeatureViewLike`
decoupling pattern, applied in the opposite direction.
"""

from decimal import Decimal
from typing import Protocol

from aurum_contracts import DecimalValue


class CandidateLike(Protocol):
    """Every member is a `@property` (read-only) so a frozen-dataclass
    `SetupCandidate` structurally satisfies this Protocol — a plain
    `Protocol` attribute is treated as settable by mypy, which a frozen
    dataclass's field is not."""

    @property
    def strategy_id(self) -> str: ...
    @property
    def strategy_version(self) -> str: ...
    @property
    def direction(self) -> str: ...
    @property
    def entry_price(self) -> DecimalValue: ...
    @property
    def stop_price(self) -> DecimalValue: ...
    @property
    def target_price(self) -> DecimalValue: ...
    @property
    def planned_r_multiple(self) -> Decimal: ...
