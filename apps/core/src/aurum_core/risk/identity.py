"""Candidate parameter hashing (docs/02 P-05: "a risk-approval record
whose hash covers the candidate's exact parameters; any tampering
invalidates the FK relationship"). Pure function, no I/O.
"""

from hashlib import sha256
from json import dumps

from aurum_core.risk.types import CandidateLike


def compute_candidate_params_hash(candidate: CandidateLike) -> str:
    """Deterministic hash of exactly the parameters that define this
    candidate's risk — same candidate, same hash, every time; a changed
    entry/stop/target (however slight) produces a different hash, which
    is the entire point (P-05: tampering must be detectable)."""
    payload = {
        "strategy_id": candidate.strategy_id,
        "strategy_version": candidate.strategy_version,
        "direction": candidate.direction,
        "entry_price": candidate.entry_price.as_decimal_string(),
        "stop_price": candidate.stop_price.as_decimal_string(),
        "target_price": candidate.target_price.as_decimal_string(),
    }
    return sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
