"""routing — the harness that runs P606's routing benchmark.

**Public interface. Import from here, not the submodules.**

P605 measured that routing work to a cheaper model in its own context
saves 14.4-28.1% of token spend, and left one thing unmeasured: whether a
delegated worker's summary is accurate enough to reason from. P606
designed the experiment that answers it and built the benchmark. This
package is the machinery that executes it.

**What it is.** A Protocol-typed worker seam, a strict parser for the
worker's reply, a set-comparison grader, calibration metrics, and the
go/no-go rule transcribed from P606 before any data existed.

**What it is not**, per the implementation brief: production routing,
multi-provider orchestration, dynamic model selection, an agent framework,
or any deployment architecture. `Worker` is the seam a real worker plugs
into; no implementation here calls a model, by the same rule
`execution.venue` states for brokers -- never invent an external system's
behaviour.

**The one asymmetry that shapes everything.** P606 measured that an
omission costs a re-read and is tolerable up to 38-74%, while a
fabrication costs wrong work and has no tolerable rate because it is never
detected. So omissions and hallucinations are counted separately and never
netted, a single fabricated path is disqualifying, and `evidence` is
mandatory on every finding.
"""

from aurum_core.routing.dispatch import DispatchResult, dispatch
from aurum_core.routing.experiment import (
    MIN_DISCRIMINATION,
    MIN_RECALL_CONDITIONAL,
    MIN_RECALL_TOKEN_BREAKEVEN,
    WIDEN_AT_ITEMS,
    Decision,
    Verdict,
    decide,
    load_tasks,
    report_payload,
)
from aurum_core.routing.grading import grade
from aurum_core.routing.metrics import calibration, discrimination, summarise
from aurum_core.routing.models import (
    Arm,
    CalibrationBin,
    Finding,
    Grade,
    RoutingError,
    RunMetrics,
    TaskKind,
    TaskSpec,
    WorkerReport,
)
from aurum_core.routing.schema import (
    PROMPT_TEMPLATE,
    parse_report,
    render_report,
)
from aurum_core.routing.worker import (
    ScriptedWorker,
    Worker,
    calibrated_reply,
    fabricating_reply,
    miscalibrated_reply,
    omitting_reply,
    perfect_reply,
)

__all__ = [
    "MIN_DISCRIMINATION",
    "MIN_RECALL_CONDITIONAL",
    "MIN_RECALL_TOKEN_BREAKEVEN",
    "PROMPT_TEMPLATE",
    "WIDEN_AT_ITEMS",
    "Arm",
    "CalibrationBin",
    "Decision",
    "DispatchResult",
    "Finding",
    "Grade",
    "RoutingError",
    "RunMetrics",
    "ScriptedWorker",
    "TaskKind",
    "TaskSpec",
    "Verdict",
    "Worker",
    "WorkerReport",
    "calibrated_reply",
    "calibration",
    "decide",
    "discrimination",
    "dispatch",
    "fabricating_reply",
    "grade",
    "load_tasks",
    "miscalibrated_reply",
    "omitting_reply",
    "parse_report",
    "perfect_reply",
    "render_report",
    "report_payload",
    "summarise",
]
