"""Canonical JSON and content hashing (same convention as mr1.ledger / sui1.availability: sorted keys, no NaN)."""
from __future__ import annotations

import hashlib
import json


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def chash(obj) -> str:
    return hashlib.sha256(canon(obj).encode()).hexdigest()
