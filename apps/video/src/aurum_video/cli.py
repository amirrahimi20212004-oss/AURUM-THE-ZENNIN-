"""Command line.

aurum-video catalogue                 # what could become a video, and why not
aurum-video build P812 --qa           # one package, checked
aurum-video scan && aurum-video work  # detect completed experiments, render queued jobs
aurum-video review list               # what awaits a person
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .sources import repo_root

DEFAULT_REFS = [
    "main",
    "origin/claude/eager-tesla-90orqs",
    "origin/claude/determined-volta-rjn9xh",
    "origin/claude/aurum-research-engine-yn3nnr",
]
REPO_NAME = "amirrahimi20212004-oss/AURUM-THE-ZENNIN-"


def _paths(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    repo = repo_root(Path(args.repo))
    app = repo / "apps" / "video"
    return repo, app / "library", app / "var"


def cmd_catalogue(args: argparse.Namespace) -> int:
    from .catalogue import render_markdown, scan_ref

    repo, _, _ = _paths(args)
    entries = []
    for ref in args.ref or DEFAULT_REFS:
        entries.extend(scan_ref(repo, REPO_NAME, ref))
    md = render_markdown(entries)
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"wrote {args.out} ({len(entries)} experiments)")
    else:
        print(md)
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    from . import qa as qa_mod
    from . import report
    from .pipeline import BuildOptions, produce
    from .queue import Queue

    repo, library, var = _paths(args)
    out = Path(args.out) if args.out else library
    opts = BuildOptions(
        variant=args.variant,
        narration=args.narration,
        workers=args.workers,
        ss=args.ss,
        preview=args.preview,
    )
    pkg = produce(args.experiment, repo, out, opts, REPO_NAME)
    result: dict[str, object] = {
        "package": str(pkg.directory),
        "video_id": pkg.video_id,
        "timings": pkg.timings,
    }
    if args.qa:
        r = qa_mod.run(pkg.directory, repo)
        report.write(pkg.directory, r)
        result["qa_passed"] = r.passed
        result["qa_failures"] = [c.name for c in r.checks if not c.passed]
        if not args.preview and out.resolve() == library.resolve():
            Queue(var, library, repo).record(
                pkg.directory, "awaiting_review" if r.passed else "failed_qa"
            )
    if args.json:
        print(json.dumps(result))
    else:
        for k, v in result.items():
            print(f"{k}: {v}")
    return 0 if result.get("qa_passed", True) else 2


def cmd_qa(args: argparse.Namespace) -> int:
    from . import qa as qa_mod
    from . import report

    repo, _, _ = _paths(args)
    r = qa_mod.run(Path(args.package), repo)
    report.write(Path(args.package), r)
    for c in r.checks:
        print(f"{'PASS' if c.passed else 'FAIL'}  {c.name}  {c.detail[:100]}")
    return 0 if r.passed else 2


def cmd_queue(args: argparse.Namespace) -> int:
    from .queue import STATES, Queue

    repo, library, var = _paths(args)
    q = Queue(var, library, repo)
    if args.command == "enqueue":
        outcome, job = q.enqueue(
            args.experiment, args.variant, args.narration, retry=args.retry
        )
        print(f"{outcome}: {job.job_id} {job.experiment_id} {job.variant}")
    elif args.command == "scan":
        for exp, outcome in q.scan(args.variant, args.narration):
            print(f"{exp}: {outcome}")
    elif args.command == "work":
        for r in q.work(args.max_jobs, args.timeout, args.workers):
            print(json.dumps(r))
    elif args.command == "status":
        for s in STATES:
            jobs = q.jobs(s)
            print(
                f"{s:8s} {len(jobs)}  "
                + " ".join(f"{j.experiment_id}/{j.variant}" for j in jobs)
            )
        statuses: dict[str, int] = {}
        for e in q.index().values():
            statuses[e["status"]] = statuses.get(e["status"], 0) + 1
        print("archive  " + ", ".join(f"{k} {v}" for k, v in sorted(statuses.items())))
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    from .queue import Queue

    repo, library, var = _paths(args)
    q = Queue(var, library, repo)
    if args.action == "list":
        for vid, e in sorted(q.index().items()):
            print(
                f"{vid}  {e['status']:16s} {e['experiment_id']:6s} {e['variant']:9s} {e['package']}"
            )
        return 0
    if not args.video_id:
        print("a video id is required", file=sys.stderr)
        return 1
    status = {
        "approve": "approved",
        "reject": "rejected",
        "publish": "published",
        "reopen": "awaiting_review",
    }[args.action]
    e = q.transition(args.video_id, status, note=args.note or "", url=args.url or "")
    print(f"{args.video_id}: {e['status']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="aurum-video",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--repo", default=".", help="any path inside the Aurum repository")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("catalogue", help="classify every experiment's video readiness")
    c.add_argument("--ref", action="append", help="git ref to scan (repeatable)")
    c.add_argument("--out")
    c.set_defaults(func=cmd_catalogue)

    b = sub.add_parser("build", help="render one experiment")
    b.add_argument("experiment")
    b.add_argument(
        "--variant", default="standard", choices=["short", "standard", "long"]
    )
    b.add_argument(
        "--narration",
        default="auto",
        choices=["auto", "festival", "espeak-ng", "say", "none"],
    )
    b.add_argument("--workers", type=int, default=2)
    b.add_argument("--ss", type=int, default=2, help="supersampling factor")
    b.add_argument(
        "--preview",
        action="store_true",
        help="1x, watermarked, never queued for review",
    )
    b.add_argument("--out")
    b.add_argument("--qa", action="store_true", help="run QA and write report.md")
    b.add_argument("--json", action="store_true")
    b.set_defaults(func=cmd_build)

    qa = sub.add_parser("qa", help="re-check a finished package")
    qa.add_argument("package")
    qa.set_defaults(func=cmd_qa)

    for name in ("enqueue", "scan"):
        e = sub.add_parser(name)
        if name == "enqueue":
            e.add_argument("experiment")
            e.add_argument("--retry", action="store_true")
        e.add_argument(
            "--variant", default="standard", choices=["short", "standard", "long"]
        )
        e.add_argument(
            "--narration",
            default="auto",
            choices=["auto", "festival", "espeak-ng", "say", "none"],
        )
        e.set_defaults(func=cmd_queue)
    w = sub.add_parser(
        "work", help="render queued jobs, one at a time, at low priority"
    )
    w.add_argument("--max-jobs", type=int, default=1)
    w.add_argument("--timeout", type=float, default=1800)
    w.add_argument("--workers", type=int, default=2)
    w.set_defaults(func=cmd_queue)
    s = sub.add_parser("status")
    s.set_defaults(func=cmd_queue)

    r = sub.add_parser(
        "review", help="the human step: approve, reject, record publication"
    )
    r.add_argument("action", choices=["list", "approve", "reject", "publish", "reopen"])
    r.add_argument("video_id", nargs="?")
    r.add_argument("--note")
    r.add_argument("--url", help="where it was published (required for publish)")
    r.set_defaults(func=cmd_review)

    args = p.parse_args(argv)
    code: int = args.func(args)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
