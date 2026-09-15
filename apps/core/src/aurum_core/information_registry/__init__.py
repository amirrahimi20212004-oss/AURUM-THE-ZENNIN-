"""information_registry — the map of what Aurum can know.

**Public interface. Import from here, not the submodules.**

M105 concluded that no measurable edge exists in daily OHLC and recommended
acquiring new information. M106 audited the vendor before acting on that and
found the recommendation aimed at the wrong problem. The information is
already bought, already reachable, and has never been touched: options flow,
COT positioning, sovereign yield curves, macro consensus and surprise, and
candles down to one second, all under the key already in use.

This package holds the register, the taxonomy, the ex-ante ranking, and the
five governance rules in executable form. It computes no forecasts and makes
no claim that any source contains alpha — `forecast_value_score` is
explicitly a prior, and the register exists so that priors get replaced by
measurements rather than repeated.

**Leaf discipline.** This package imports nothing from `aurum_core` outside
itself.
"""

from aurum_core.information_registry.governance import (
    GovernanceVerdict,
    check_integration,
    require_integrable,
)
from aurum_core.information_registry.models import (
    Availability,
    Category,
    InformationAssessment,
    InformationCapability,
    InformationGap,
    InformationObservation,
    InformationRegistryError,
    InformationSource,
    ResolutionPath,
)
from aurum_core.information_registry.scoring import (
    REFERENCE_COVERAGE,
    REFERENCE_HISTORY_DAYS,
    REFERENCE_ROWS,
    assess,
    rank,
)

__all__ = [
    "REFERENCE_COVERAGE",
    "REFERENCE_HISTORY_DAYS",
    "REFERENCE_ROWS",
    "Availability",
    "Category",
    "GovernanceVerdict",
    "InformationAssessment",
    "InformationCapability",
    "InformationGap",
    "InformationObservation",
    "InformationRegistryError",
    "InformationSource",
    "ResolutionPath",
    "assess",
    "check_integration",
    "rank",
    "require_integrable",
]
