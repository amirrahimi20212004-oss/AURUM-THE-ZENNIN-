"""Seen-condition and prior-testing registry.

Roles
  DESCRIPTIVE              describe performance by period or condition; no inferential claim
  EXPLORATORY              discovery on development data; result can only reach OBSERVED_CORRELATION / PLAUSIBLE_MECHANISM
  PRESPECIFIED             frozen before outcomes (mechanism-first list); inferential, still development evidence
  DEV_CHRONO_CHECK         chronologically later slice of explored data; development evidence only
  INDEPENDENT_CONFIRMATION a slice never used by the family for any purpose AND where the condition was never seen

Owner rule (2026-11-12): previously examined conditions remain usable for development research; they are exhausted only
as independent confirmation evidence on the slices where they were seen.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
SEEN = HERE / "seen_conditions.json"
LEDGER = HERE / "conditions_ledger.csv"
ROLES = ("DESCRIPTIVE", "EXPLORATORY", "PRESPECIFIED", "DEV_CHRONO_CHECK", "INDEPENDENT_CONFIRMATION")
FIELDS = ["cond_id", "family", "variant", "feature", "rule", "role", "slice_start", "slice_end", "spec_ref",
          "registered_utc", "seen_before", "status"]


class LedgerError(ValueError):
    pass


def _overlap(a, b):
    return pd.Timestamp(a[0]) <= pd.Timestamp(b[1]) and pd.Timestamp(b[0]) <= pd.Timestamp(a[1])


class Ledger:
    def __init__(self, path: Path = LEDGER, seen_path: Path = SEEN):
        self.path = Path(path)
        S = json.load(open(seen_path))
        self.seen, self.groups, self.used = S["structured"], S["feature_groups"], S["family_slices_used"]
        self.rows = list(csv.DictReader(open(self.path))) if self.path.exists() else []

    def groups_of(self, feature: str) -> set:
        return {g for g, fs in self.groups.items() if feature in fs} | {feature}

    def seen_on(self, family, variant, feature, slc) -> list[dict]:
        gs = self.groups_of(feature)
        return [s for s in self.seen if s["family"] == family and (s["variants"] == "*" or variant in s["variants"])
                and s["group"] in gs and _overlap(s["slice"], slc)]

    def register(self, family, variant, feature, rule, role, slc, spec_ref, status="REGISTERED") -> str:
        if role not in ROLES:
            raise LedgerError(f"unknown role {role}")
        slc = [str(pd.Timestamp(slc[0]).date()), str(pd.Timestamp(slc[1]).date())]
        seen = self.seen_on(family, variant, feature, slc)
        prior = [r for r in self.rows if r["family"] == family and r["variant"] == variant and r["feature"] == feature
                 and _overlap((r["slice_start"], r["slice_end"]), slc)]
        if any(r["rule"] == rule and r["role"] == role and r["slice_start"] == slc[0] and r["slice_end"] == slc[1] for r in prior):
            raise LedgerError("duplicate: identical condition, role and slice already registered")
        if role == "INDEPENDENT_CONFIRMATION":
            used = self.used.get(family)
            if used and _overlap(used, slc):
                raise LedgerError(f"{family} already used {used[0]}..{used[1]}: not independent")
            if seen:
                raise LedgerError("condition already seen on this slice: not independent")
            if [r for r in prior if r["role"] != "INDEPENDENT_CONFIRMATION"]:
                raise LedgerError("condition was discovered or tested on these observations: not independent")
        cid = f"C{len(self.rows) + 1:04d}"
        row = dict(cond_id=cid, family=family, variant=variant, feature=feature, rule=rule, role=role, slice_start=slc[0],
                   slice_end=slc[1], spec_ref=spec_ref, registered_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   seen_before="yes" if seen else "no", status=status)
        self.rows.append(row)
        return cid

    def save(self):
        with open(self.path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(self.rows)

    def family_count(self, family, inferential_only=True) -> int:
        """Tests counted toward the family's multiplicity (DESCRIPTIVE rows are not tests)."""
        return sum(1 for r in self.rows if r["family"] == family and (not inferential_only or r["role"] != "DESCRIPTIVE"))
