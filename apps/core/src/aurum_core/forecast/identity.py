"""Content-addressed forecast identity.

`Forecast.forecast_id` is a hash over every field that constitutes the
claim. Two consequences follow, and both are the point:

* **Re-emitting an identical forecast is idempotent.** A producer that
  runs twice on the same inputs writes one row, not two, so a registry
  cannot be inflated by re-runs.
* **Editing a forecast is impossible.** Changing any part of one yields a
  different id, which lands beside the original rather than replacing it.
  Combined with an append-only store, a forecast cannot be quietly
  improved after its outcome is known.

`created_at` is included in the hash. A producer emitting the same
distribution at two different times has made two forecasts, and both
should be scored.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from decimal import Decimal
from typing import Any

_HASH_PREFIX = "fc1_"
"""Version prefix. If the hashed field set ever changes, this changes with
it, so ids from the two schemes can never collide or be silently compared."""


def _canonical(value: Any) -> Any:
    if isinstance(value, Decimal):
        # str() preserves the exact Decimal, including trailing zeros, which
        # are semantically meaningful: 0.50 and 0.5 are the same number but a
        # producer that emitted one did not emit the other.
        return f"D:{value}"
    if isinstance(value, datetime):
        return f"T:{value.isoformat()}"
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in sorted(value.items())}
    if isinstance(value, (list, tuple)):
        return [_canonical(v) for v in value]
    return value


def compute_forecast_id(
    *,
    created_at: datetime,
    producer: str,
    instrument: str,
    forecast_type: str,
    horizon: str,
    probabilities: dict[str, Decimal],
    resolves_at: datetime,
    resolution_key: str,
    baseline_id: str,
    decision_relevance: str,
) -> str:
    """Hash the fields that constitute the claim.

    Deliberately excludes `rationale`, `evidence`, `confidence` and
    `uncertainty`: those are the producer's commentary on the claim, not
    the claim. Rewording a rationale must not mint a new forecast, and
    restating the same distribution with a different stated confidence
    must not either — confidence is scored against outcomes, so allowing
    it to change the id would let a producer emit several confidences for
    one distribution and keep whichever scored best.
    """
    payload = _canonical(
        {
            "created_at": created_at,
            "producer": producer,
            "instrument": instrument,
            "forecast_type": forecast_type,
            "horizon": horizon,
            "probabilities": probabilities,
            "resolves_at": resolves_at,
            "resolution_key": resolution_key,
            "baseline_id": baseline_id,
            "decision_relevance": decision_relevance,
        }
    )
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _HASH_PREFIX + hashlib.sha256(encoded).hexdigest()[:32]
