"""P809 resolution study — the same trades, watched at four resolutions.

Runs the identical rule over the identical sessions while changing only
how closely the path between the barriers is read: five minutes (P804's
tape), one minute, and, on a subsample, one second. Under each it also
runs the opposite intrabar convention, so the width of the remaining
ambiguity is reported rather than assumed away.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

import tape
from intrabar import census, resolve
from state import loaded, mean

CACHE = tape.SCRATCH / "cache"


def fine_year(year: int, timeframe: str = "1m"):
    path = CACHE / f"QQQ-{timeframe}-{year}.json"
    if not path.exists():
        return {}
    return tape.to_sessions("QQQ", json.loads(path.read_text()))


def study(pop, *, timeframe: str = "1m") -> dict:
    """Re-resolve every trade at `timeframe`, both conventions."""
    by_year: dict[str, list] = {}
    for r in pop.rows:
        by_year.setdefault(r.day[:4], []).append(r)

    out = {
        side: {
            "coarse_stop_first": [],
            "coarse_target_first": [],
            "fine_stop_first": [],
            "fine_target_first": [],
            "coarse_ambiguous_trades": 0,
            "fine_ambiguous_trades": 0,
            "coarse_reason": [],
            "fine_reason": [],
        }
        for side in ("wide", "narrow")
    }
    covered = 0
    for year in sorted(by_year):
        fine = fine_year(int(year), timeframe)
        if not fine:
            continue
        for r in by_year[year]:
            f = fine.get(r.day)
            if f is None:
                continue
            session = pop.by_day[r.day]
            coarse_bars = session.bars[1:]
            fine_bars = [b for b in f.bars if b.ts >= session.bars[1].ts]
            if not fine_bars:
                continue
            covered += 1
            for side in ("wide", "narrow"):
                t = getattr(r, side)
                args = (t.entry, t.stop, t.target, t.direction)
                d = out[side]
                cs = resolve(coarse_bars, *args, order="stop_first")
                ct = resolve(coarse_bars, *args, order="target_first")
                fs = resolve(fine_bars, *args, order="stop_first")
                ft = resolve(fine_bars, *args, order="target_first")
                d["coarse_stop_first"].append(cs.gross_r)
                d["coarse_target_first"].append(ct.gross_r)
                d["fine_stop_first"].append(fs.gross_r)
                d["fine_target_first"].append(ft.gross_r)
                d["coarse_reason"].append(cs.exit_reason)
                d["fine_reason"].append(fs.exit_reason)
                if census(coarse_bars, *args)["ambiguous"]:
                    d["coarse_ambiguous_trades"] += 1
                if census(fine_bars, *args)["ambiguous"]:
                    d["fine_ambiguous_trades"] += 1
    out["sessions_covered"] = covered  # type: ignore[assignment]
    out["timeframe"] = timeframe  # type: ignore[assignment]
    return out


def summarise(study_out: dict) -> dict:
    n = study_out["sessions_covered"]
    res: dict[str, object] = {"sessions_covered": n, "timeframe": study_out["timeframe"]}
    for side in ("wide", "narrow"):
        d = study_out[side]
        block = {}
        for key in (
            "coarse_stop_first",
            "coarse_target_first",
            "fine_stop_first",
            "fine_target_first",
        ):
            block[key] = round(mean(d[key]), 6)
        for label, reasons in (("coarse", d["coarse_reason"]), ("fine", d["fine_reason"])):
            total = len(reasons)
            for reason in ("stop", "target", "close"):
                block[f"{label}_p_{reason}"] = round(
                    sum(1 for x in reasons if x == reason) / total, 6
                )
        block["coarse_ambiguous_share"] = round(d["coarse_ambiguous_trades"] / n, 6)
        block["fine_ambiguous_share"] = round(d["fine_ambiguous_trades"] / n, 6)
        block["coarse_convention_width"] = round(
            mean(d["coarse_target_first"]) - mean(d["coarse_stop_first"]), 6
        )
        block["fine_convention_width"] = round(
            mean(d["fine_target_first"]) - mean(d["fine_stop_first"]), 6
        )
        # how many trades changed their exit when the resolution improved
        changed = sum(
            1
            for a, b in zip(d["coarse_reason"], d["fine_reason"], strict=False)
            if a != b
        )
        block["exit_changed_by_resolution"] = round(changed / n, 6)
        res[side] = block
    w, nn = res["wide"], res["narrow"]  # type: ignore[index]
    res["gap_coarse"] = round(w["coarse_stop_first"] - nn["coarse_stop_first"], 6)
    res["gap_fine"] = round(w["fine_stop_first"] - nn["fine_stop_first"], 6)
    res["gap_moved_by_resolution"] = round(res["gap_fine"] - res["gap_coarse"], 6)
    return res


def main() -> int:
    pop = loaded()
    out = summarise(study(pop, timeframe="1m"))
    path = tape.SCRATCH / "resolution-1m.json"
    path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
