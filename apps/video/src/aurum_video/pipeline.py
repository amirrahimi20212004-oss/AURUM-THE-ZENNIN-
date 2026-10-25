"""Evidence in, reviewed-ready package out.

    evidence (pinned commit) -> contract -> storyboard -> guardrails
      -> narration (optional) -> retimed storyboard -> cues
      -> audio mix -> frames -> MP4 -> QA -> review queue

A package is a directory named by a content hash of everything that
determines it, so the same inputs never render twice and a changed input
never overwrites an old video.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from . import ENGINE_VERSION, TEMPLATE, audio, guardrails, story
from .adapters import get
from .adapters.base import Adapter
from .contract import Claim, Unavailable, VideoEvidence
from .render.canvas import Canvas
from .render.components import Ctx, thumbnail
from .render.engine import RenderJob, encode
from .sources import EvidenceError, GitEvidence, repo_root
from .subtitles import build_cues, write_srt

# Research lives here. The engine refuses to write anywhere under these.
PROTECTED = ("docs", "apps/core", "packages", "data_quality", "infra")


class GuardrailError(RuntimeError):
    pass


@dataclass
class BuildOptions:
    variant: str = "standard"
    narration: str = "auto"  # auto | say | espeak-ng | none
    workers: int = 2
    ss: int = 2
    nice: int = 10
    preview: bool = False  # low-res, watermarked, never enters review


@dataclass
class Package:
    directory: Path
    video_id: str
    timings: dict[str, float] = field(default_factory=dict)


def check_output_dir(out: Path, repo: Path) -> None:
    out = out.resolve()
    for part in PROTECTED:
        guarded = (repo / part).resolve()
        if out == guarded or guarded in out.parents:
            raise PermissionError(
                f"refusing to write video output inside research path {guarded}"
            )


def video_id(adapter: Adapter, opts: BuildOptions, voice: audio.Voice) -> str:
    key = json.dumps(
        {
            "experiment": adapter.experiment_id,
            "commit": adapter.commit,
            "variant": opts.variant,
            "narration": voice.backend,
            "voice": voice.voice,
            "template": TEMPLATE,
            "engine": ENGINE_VERSION,
            "preview": opts.preview,
        },
        sort_keys=True,
    )
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def versioning(
    ev_source: GitEvidence, adapter: Adapter, evidence: VideoEvidence
) -> dict[str, Any]:
    """Is the pinned evidence still what the branch says? A video of a
    result that has since been revised must say so."""
    branches = ev_source.branches_containing()
    tip_ref = f"origin/{adapter.branch}"
    paths = sorted({r.path for c in evidence.claims.values() for r in c.refs})
    changed = []
    try:
        tip = GitEvidence(
            ev_source.repo_dir, ev_source.repo_name, _rev(ev_source, tip_ref)
        )
        for p in paths:
            if not tip.exists(p) or tip.sha256(p) != ev_source.sha256(p):
                changed.append(p)
        tip_commit: str | None = tip.commit
    except EvidenceError:
        tip_commit = None
    return {
        "pinned_commit": adapter.commit,
        "expected_branch": adapter.branch,
        "branches_containing_commit": branches,
        "on_a_remote_branch": any(b.startswith("remotes/") for b in branches),
        "branch_tip": tip_commit,
        "evidence_changed_since_pin": changed,
        "evidence_files": {p: ev_source.sha256(p) for p in paths},
    }


def _rev(ev: GitEvidence, ref: str) -> str:
    from .sources import _git

    return _git(ev.repo_dir, "rev-parse", ref).decode().strip()


def claim_record(c: Claim) -> dict[str, Any]:
    return {
        "id": c.id,
        "label": c.label,
        "value": c.value,
        "unit": c.unit,
        "kind": c.kind.value,
        "sources": [
            {
                "uri": r.uri(),
                "repo": r.repo,
                "commit": r.commit,
                "path": r.path,
                "pointer": r.pointer,
                "sha256": r.blob_sha256,
            }
            for r in c.refs
        ],
        "derivation": c.derivation,
        "inputs": list(c.inputs),
        "note": c.note,
    }


def manifest(
    evidence: VideoEvidence,
    board: story.Storyboard,
    vid: str,
    opts: BuildOptions,
    voice: audio.Voice,
    version_info: dict[str, Any],
) -> dict[str, Any]:
    used = set(board.all_claims())
    # pull in the inputs of derived claims, recursively
    stack = list(used)
    while stack:
        c = evidence.claims[stack.pop()]
        for i in c.inputs:
            if i not in used:
                used.add(i)
                stack.append(i)
    return {
        "video_id": vid,
        "engine_version": ENGINE_VERSION,
        "template": TEMPLATE,
        "experiment_id": evidence.experiment_id,
        "title": evidence.title,
        "variant": opts.variant,
        "execution_kind": evidence.execution_kind.value,
        "label_on_screen": "BACKTEST · SIMULATED FILLS ON HISTORICAL DATA · NOT LIVE TRADING",
        "narration": {"backend": voice.backend, "voice": voice.voice},
        "audio_sources": "music and effects synthesised by aurum_video.audio; no third-party audio",
        "versioning": version_info,
        "verdict": {
            "quoted": evidence.verdict.summary.value,
            "status": evidence.verdict.status,
            "profitable_edge": evidence.verdict.profitable_edge,
            "gates_passed": evidence.verdict.gates_passed,
        },
        "story": {
            "hook_finding": board.hook_finding,
            "twist_finding": board.twist_finding,
            "selection_log": list(board.selection_log),
            "strength_weights": story.STRENGTH_WEIGHT,
        },
        "scenes": [
            {
                "id": s.spec.id,
                "role": s.spec.role,
                "component": s.spec.component,
                "start": s.start,
                "duration": s.duration,
                "headline": s.headline,
                "lines": list(s.lines),
                "narration": s.narration,
                "claims": list(s.claims),
            }
            for s in board.scenes
        ],
        "claims": [claim_record(evidence.claims[c]) for c in sorted(used)],
        "contract_fields": {
            name: (
                {"claim": f.id} if isinstance(f, Claim) else {"unavailable": f.reason}
            )
            for name, f in evidence.fields.items()
        },
        "unavailable": {
            "trades": (
                evidence.trades.reason
                if isinstance(evidence.trades, Unavailable)
                else None
            ),
            "candles": (
                evidence.candles.reason
                if isinstance(evidence.candles, Unavailable)
                else None
            ),
            "equity_curve": (
                evidence.equity_curve.reason
                if isinstance(evidence.equity_curve, Unavailable)
                else None
            ),
        },
        "notes": evidence.notes,
        "caption": board.caption,
    }


def produce(
    experiment_id: str,
    repo_dir: Path,
    out_root: Path,
    opts: BuildOptions,
    repo_name: str = "amirrahimi20212004-oss/AURUM-THE-ZENNIN-",
) -> Package:
    clock = time.perf_counter
    timings: dict[str, float] = {}
    t0 = clock()
    repo = repo_root(repo_dir)
    check_output_dir(out_root, repo)
    adapter, spec = get(experiment_id)
    source = GitEvidence(repo, repo_name, adapter.commit)
    evidence = adapter.build(source)
    timings["evidence"] = clock() - t0

    voice = audio.Voice.detect(opts.narration)
    vid = video_id(adapter, opts, voice)
    out = out_root / evidence.experiment_id / vid
    out.mkdir(parents=True, exist_ok=True)
    work = out / ".work"
    work.mkdir(exist_ok=True)

    t = clock()
    board = story.build(evidence, spec, opts.variant)
    problems = guardrails.check(board, spec, evidence)
    if problems:
        raise GuardrailError(
            "; ".join(f"{p.where}: {p.rule}: {p.text}" for p in problems)
        )
    clips: dict[str, audio.Wave] = {}
    if voice.backend != "none":
        clips = audio.narrate(board, voice, work)
        board = story.build(
            evidence, spec, opts.variant, narration_seconds=audio.durations(clips)
        )
    spoken = audio.durations(clips) if clips else None
    cues = build_cues(board, spoken)
    timings["story_and_narration"] = clock() - t

    t = clock()
    wav = work / "mix.wav"
    audio.write_wav(wav, audio.mix(board, clips))
    timings["audio"] = clock() - t

    job = RenderJob(
        evidence,
        board,
        cues,
        ss=1 if opts.preview else opts.ss,
        preview_label="PREVIEW · NOT FOR PUBLICATION" if opts.preview else None,
    )
    t = clock()
    result = encode(job, out / "video.mp4", wav, workers=opts.workers, nice=opts.nice)
    timings["render"] = clock() - t

    cv = Canvas(ss=opts.ss)
    thumbnail(cv, Ctx(evidence, board), dict(spec.thumbnail))
    cv.finish().save(out / "thumbnail.png")
    write_srt(cues, out / "subtitles.srt")
    (out / "caption.txt").write_text(board.caption + "\n", encoding="utf-8")
    man = manifest(
        evidence, board, vid, opts, voice, versioning(source, adapter, evidence)
    )
    man["render"] = {
        "frames": result.frames,
        "fps": job.fps,
        "supersample": job.ss,
        "frame_digest_sha256": result.frame_digest,
        "text_outside_safe_area": {
            str(k): v for k, v in result.text_violations.items()
        },
        # package-relative, so the record does not depend on where it was rendered
        "ffmpeg": [
            a.replace(str(out), "<package>").replace(
                shutil.which("ffmpeg") or "ffmpeg", "ffmpeg"
            )
            for a in result.ffmpeg_cmd
        ],
        "workers": opts.workers,
    }
    man["cross_checks"] = [
        {"check": n, "passed": ok, "detail": d}
        for n, ok, d in adapter.cross_checks(evidence)
    ]
    man["timings_seconds"] = {k: round(v, 2) for k, v in timings.items()}
    (out / "manifest.json").write_text(
        json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    (out / "storyboard.json").write_text(
        json.dumps(
            {
                "cues": [asdict(c) for c in cues],
                "scenes": man["scenes"],
                "duration": board.duration,
            },
            indent=1,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    shutil.rmtree(work)  # intermediate audio; kept only if a step above raised
    timings["total"] = clock() - t0
    return Package(out, vid, timings)
