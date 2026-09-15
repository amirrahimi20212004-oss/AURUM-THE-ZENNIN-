"""Content-addressed feature identity.

The same construction as `forecast.identity`: a stable hash over exactly
the fields that define the thing, so an identical definition always yields
an identical id and any change to the definition yields a different one.

**What is excluded and why.** `description` and `created_at` are not in the
hash. Two people writing the same feature on different days must get the
same id, or the registry fills with duplicates that look like independent
evidence — which is how a family size gets understated, and M105 has
already been caught doing that once.
"""

from __future__ import annotations

import hashlib

FEATURE_ID_PREFIX = "ft1_"
HASH_LENGTH = 32


def compute_feature_id(
    *,
    name: str,
    category: str,
    instrument: str,
    horizon: str,
    version: str,
    baseline_id: str,
    source_id: str,
    dataset: str,
    transform: str,
    transform_version: str,
    input_symbols: tuple[str, ...],
) -> str:
    """Stable id over the definition. Field names are in the digest so that
    two different fields holding the same string cannot collide."""
    parts = [
        f"name={name}",
        f"category={category}",
        f"instrument={instrument}",
        f"horizon={horizon}",
        f"version={version}",
        f"baseline_id={baseline_id}",
        f"source_id={source_id}",
        f"dataset={dataset}",
        f"transform={transform}",
        f"transform_version={transform_version}",
        "input_symbols=" + ",".join(sorted(input_symbols)),
    ]
    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    return FEATURE_ID_PREFIX + digest[:HASH_LENGTH]
