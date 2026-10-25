"""Dataset manifests: provenance, identity and the research gate.

A manifest travels beside every dataset file as `<file>.manifest.json`.
Its `fingerprint` is a SHA-256 over the canonical bytes of the loaded
arrays, so the same file always fingerprints the same, any edit to the
data changes it, and every experiment records exactly which bytes it
ran on.

`assert_research_eligible` mirrors `marketdata.dataset_certification.
assert_dataset_promotable_for_research`: sample and synthetic data can
never produce research evidence, however clean they are.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from aurum_core.strategy_lab.data.bars import (
    BarSeries,
    DataError,
    load_csv,
    load_parquet,
)
from aurum_core.strategy_lab.vocabulary import ContractType, DataLevel, SourceOrigin

MANIFEST_VERSION = "strategy-lab-manifest-v1"


class NotResearchEligibleError(RuntimeError):
    """The dataset may not be used to produce research evidence."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DatasetManifest:
    dataset_id: str
    instrument: str
    contract_type: ContractType
    provider: str
    source_origin: SourceOrigin
    timeframe_seconds: int
    data_level: DataLevel
    volume_type: str
    file: str
    file_format: str
    source_timezone: str
    """Timezone the source *declared* (or 'UTC' after a verified
    conversion). Recorded, never assumed."""
    roll_method: str | None
    """Futures only: e.g. 'back_adjusted_ratio_volume_roll'. `None` on a
    futures dataset is a quality warning: roll gaps masquerade as
    breakouts."""
    licence: str
    lineage: str
    """How the file was produced (export script + version, vendor
    endpoint, Aurum dataset manifest id, ...)."""
    certification_status: str = "UNCERTIFIED"
    fingerprint: str = ""
    n_bars: int = 0
    first_open_utc: str = ""
    last_open_utc: str = ""
    price_decimals: int = 0
    notes: str = ""
    manifest_version: str = MANIFEST_VERSION
    extra: dict[str, str] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=True)

    @staticmethod
    def from_json(text: str) -> DatasetManifest:
        raw = json.loads(text)
        if raw.get("manifest_version") != MANIFEST_VERSION:
            raise DataError(
                f"unsupported manifest version {raw.get('manifest_version')!r}"
            )
        return DatasetManifest(**raw)


def fingerprint_bars(bars: BarSeries) -> str:
    """SHA-256 over the canonical little-endian bytes of every column,
    in a fixed order, plus the identity fields. NaN volume hashes
    deterministically (numpy's canonical quiet NaN)."""
    digest = hashlib.sha256()
    digest.update(
        f"{bars.instrument}|{bars.contract_type}|{bars.timeframe_seconds}|{bars.volume_type}".encode()
    )
    for array in (bars.open_ns, bars.open, bars.high, bars.low, bars.close):
        digest.update(
            np.ascontiguousarray(array).astype(array.dtype.newbyteorder("<")).tobytes()
        )
    vol = np.where(np.isfinite(bars.volume), bars.volume, np.nan)
    digest.update(np.ascontiguousarray(vol).astype("<f8").tobytes())
    if bars.spread is not None:
        digest.update(b"spread")
        digest.update(np.ascontiguousarray(bars.spread).astype("<f8").tobytes())
    return digest.hexdigest()


def manifest_path(data_file: Path) -> Path:
    return data_file.with_name(data_file.name + ".manifest.json")


def load_dataset(data_file: Path) -> tuple[BarSeries, DatasetManifest]:
    """Load a dataset and its manifest, verifying the fingerprint. A
    fingerprint mismatch means the file changed after its manifest was
    written — refused, never re-fingerprinted silently."""
    mpath = manifest_path(data_file)
    if not mpath.exists():
        raise DataError(
            f"{data_file}: no manifest at {mpath}; refusing unprovenanced data"
        )
    manifest = DatasetManifest.from_json(mpath.read_text(encoding="utf-8"))
    if manifest.file_format == "csv":
        bars = load_csv(
            data_file,
            instrument=manifest.instrument,
            contract_type=manifest.contract_type,
            timeframe_seconds=manifest.timeframe_seconds,
            volume_type=manifest.volume_type,
            allow_missing_volume=manifest.volume_type == "none",
        )
    elif manifest.file_format == "parquet":
        bars = load_parquet(
            data_file,
            instrument=manifest.instrument,
            contract_type=manifest.contract_type,
            timeframe_seconds=manifest.timeframe_seconds,
            volume_type=manifest.volume_type,
        )
    else:
        raise DataError(f"unsupported file_format {manifest.file_format!r}")
    actual = fingerprint_bars(bars)
    if manifest.fingerprint and actual != manifest.fingerprint:
        raise DataError(
            f"{data_file}: fingerprint mismatch (manifest {manifest.fingerprint[:12]}..., "
            f"file {actual[:12]}...); the data changed after the manifest was written"
        )
    if bars.data_level != manifest.data_level and not (
        manifest.data_level == "L1" and bars.data_level == "L2"
    ):
        raise DataError(
            f"{data_file}: manifest claims {manifest.data_level} but the file is "
            f"{bars.data_level}"
        )
    return bars, manifest


def write_manifest(
    data_file: Path, bars: BarSeries, manifest: DatasetManifest
) -> DatasetManifest:
    from datetime import UTC, datetime

    def iso(ns: int) -> str:
        return datetime.fromtimestamp(ns / 1e9, tz=UTC).isoformat()

    completed = DatasetManifest(
        **{
            **asdict(manifest),
            "fingerprint": fingerprint_bars(bars),
            "n_bars": len(bars),
            "first_open_utc": iso(int(bars.open_ns[0])),
            "last_open_utc": iso(int(bars.open_ns[-1])),
            "price_decimals": max(manifest.price_decimals, bars.price_decimals),
        }
    )
    manifest_path(data_file).write_text(completed.to_json() + "\n", encoding="utf-8")
    return completed


def assert_research_eligible(manifest: DatasetManifest) -> None:
    if manifest.source_origin != "real_market":
        raise NotResearchEligibleError(
            f"{manifest.dataset_id}: source_origin={manifest.source_origin!r}; only "
            "real_market data can produce research evidence"
        )
    if manifest.certification_status in ("REJECTED", "FAILED"):
        raise NotResearchEligibleError(
            f"{manifest.dataset_id}: certification_status={manifest.certification_status}"
        )
