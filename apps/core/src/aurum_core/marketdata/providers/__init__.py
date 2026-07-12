"""marketdata.providers — provider-agnostic production data layer
(Milestone 7). See each submodule's docstring; `../README.md`'s Status
section has the full milestone summary.

Public interface (import from here, not a submodule directly):
"""

from aurum_core.marketdata.providers.base import (
    ProviderCapabilities,
    ProviderInterface,
    ProviderKind,
    ProviderMetadata,
    RegisteredProvider,
    fetch_historical_bars_safely,
)
from aurum_core.marketdata.providers.benchmarks import (
    BenchmarkResult,
    QueueDepthTracker,
    measure_cpu_time_seconds,
    measure_memory_usage_kb,
    measure_operation_latency,
    measure_throughput,
)
from aurum_core.marketdata.providers.bootstrap import (
    build_provider_registry,
    default_provider_priorities,
)
from aurum_core.marketdata.providers.health import (
    ProviderConnectionState,
    ProviderHealth,
    evaluate_heartbeat,
    record_health_transition,
)
from aurum_core.marketdata.providers.latency import (
    LatencySample,
    ProviderLatencyStatistics,
    summarize_latency,
)
from aurum_core.marketdata.providers.outages import (
    LateBar,
    PartialOutage,
    detect_late_bar,
    detect_partial_outage,
)
from aurum_core.marketdata.providers.quality import (
    ConfidenceLabel,
    Finding,
    ProviderConfidence,
    ProviderDriftDetection,
    ProviderGapDetection,
    ProviderPrecisionValidation,
    QuotedBar,
    compute_confidence,
    detect_drift,
    detect_gaps,
    validate_precision,
)
from aurum_core.marketdata.providers.registry import ProviderRegistry
from aurum_core.marketdata.providers.selection import (
    ProviderFailoverEvent,
    ProviderPriority,
    ProviderSelection,
    ProviderSelectionCandidate,
    evaluate_failover,
    record_failover_event,
    select_active_provider,
)
from aurum_core.marketdata.providers.snapshots import (
    ProviderSnapshotManifest,
    build_provider_snapshot,
)
from aurum_core.marketdata.providers.streaming import (
    StreamConnectionManagerState,
    StreamConnectionState,
    StreamHandle,
    StreamingProviderInterface,
    evaluate_stream_state,
    record_stream_state_transition,
)
from aurum_core.marketdata.providers.synchronization import (
    ProviderClockAlignment,
    ProviderSynchronization,
    measure_clock_alignment,
    synchronize_providers,
)

__all__ = [
    "BenchmarkResult",
    "ConfidenceLabel",
    "Finding",
    "LateBar",
    "LatencySample",
    "PartialOutage",
    "ProviderCapabilities",
    "ProviderClockAlignment",
    "ProviderConfidence",
    "ProviderConnectionState",
    "ProviderDriftDetection",
    "ProviderFailoverEvent",
    "ProviderGapDetection",
    "ProviderHealth",
    "ProviderInterface",
    "ProviderKind",
    "ProviderLatencyStatistics",
    "ProviderMetadata",
    "ProviderPrecisionValidation",
    "ProviderPriority",
    "ProviderRegistry",
    "ProviderSelection",
    "ProviderSelectionCandidate",
    "ProviderSnapshotManifest",
    "ProviderSynchronization",
    "QueueDepthTracker",
    "QuotedBar",
    "RegisteredProvider",
    "StreamConnectionManagerState",
    "StreamConnectionState",
    "StreamHandle",
    "StreamingProviderInterface",
    "build_provider_registry",
    "build_provider_snapshot",
    "compute_confidence",
    "default_provider_priorities",
    "detect_drift",
    "detect_gaps",
    "detect_late_bar",
    "detect_partial_outage",
    "evaluate_failover",
    "evaluate_heartbeat",
    "evaluate_stream_state",
    "fetch_historical_bars_safely",
    "measure_clock_alignment",
    "measure_cpu_time_seconds",
    "measure_memory_usage_kb",
    "measure_operation_latency",
    "measure_throughput",
    "record_failover_event",
    "record_health_transition",
    "record_stream_state_transition",
    "select_active_provider",
    "summarize_latency",
    "synchronize_providers",
    "validate_precision",
]
