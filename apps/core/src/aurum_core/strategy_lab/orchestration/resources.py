"""Host resource detection (CPU, memory, disk, load) without psutil.

Linux reads /proc/meminfo; macOS uses `sysctl` values exposed through
`os.sysconf` for total memory and `vm_stat`-free heuristics are avoided:
if *available* memory cannot be measured, it is reported as unknown and
the scheduler falls back to a conservative fraction of total memory.
"""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ResourceSnapshot:
    cpu_count: int
    usable_cpus: int
    load_1m: float | None
    total_memory_gb: float | None
    available_memory_gb: float | None
    available_memory_measured: bool
    disk_free_gb: float
    platform: str

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def _total_memory_bytes() -> int | None:
    try:
        return int(os.sysconf("SC_PAGE_SIZE")) * int(os.sysconf("SC_PHYS_PAGES"))
    except (ValueError, OSError, AttributeError):
        return None


def _available_memory_bytes() -> int | None:
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        for line in meminfo.read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    try:
        import psutil

        return int(psutil.virtual_memory().available)
    except ImportError:
        return None


def snapshot(path: Path) -> ResourceSnapshot:
    cpus = os.cpu_count() or 1
    affinity = getattr(os, "sched_getaffinity", None)  # Linux only; absent on macOS
    usable = len(affinity(0)) if affinity is not None else cpus
    try:
        load = os.getloadavg()[0]
    except (OSError, AttributeError):
        load = None
    total = _total_memory_bytes()
    avail = _available_memory_bytes()
    gb = 1024**3
    path.mkdir(parents=True, exist_ok=True)
    return ResourceSnapshot(
        cpu_count=cpus,
        usable_cpus=usable,
        load_1m=load,
        total_memory_gb=round(total / gb, 2) if total else None,
        available_memory_gb=round(avail / gb, 2) if avail else None,
        available_memory_measured=avail is not None,
        disk_free_gb=round(shutil.disk_usage(path).free / gb, 2),
        platform=sys.platform,
    )


def default_worker_count(snap: ResourceSnapshot, *, cap: int = 6) -> int:
    """Leave one core for the machine (and the scheduler); never exceed
    `cap` on a laptop so fans, battery and interactivity survive."""
    return max(1, min(cap, snap.usable_cpus - 1))
