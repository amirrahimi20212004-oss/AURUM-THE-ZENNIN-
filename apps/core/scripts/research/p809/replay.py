"""P809 path replay — real sessions' own paths against other sessions' geometry.

The synthetic walks in this programme draw increments. This one does not:
it replays whole real sessions, bar by bar, with the highs and lows the
tape actually recorded, and resolves the barriers by observation rather
than by bridge. That is the only construction here that carries real
recovery structure, real intraday volatility shape, real autocorrelation
and real intrabar range all at once.

It is also the only one no theorem pins down. A recentred real path is
not a martingale, so optional stopping says nothing about what it should
return, and the usual 10/11 gate does not apply. The gate used instead is
stricter in the one way that matters: given each session its own path
back, un-recentred, the replay must reproduce the tape exactly. If it
does not, nothing else it says can be trusted.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reconcile as rc
import simulator as sm
from state import loaded, mean

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p809"
SEED = 20260929


def main() -> int:
    pop = loaded()
    donors = rc.donors(pop, pop.by_day)
    measured_wide = mean(r.wide.gross_r for r in pop.rows)
    measured_narrow = mean(r.narrow.gross_r for r in pop.rows)
    measured_gap = measured_wide - measured_narrow

    rows = []
    # 1. the gate: own path, own geometry, nothing re-centred
    t0 = time.time()
    self_cfg = sm.Config(
        increments="session_ohlc", donors=donors, pairing="self", recentre=False
    )
    gate = rc.simulate(pop, self_cfg, paths_each=1, seed=SEED)
    err_w = abs(gate["wide"]["mean_r"] - measured_wide)
    err_n = abs(gate["narrow"]["mean_r"] - measured_narrow)
    rows.append(
        {
            "name": "own path, own geometry (the gate)",
            "wide_r": round(gate["wide"]["mean_r"], 6),
            "narrow_r": round(gate["narrow"]["mean_r"], 6),
            "gap": round(gate["gap"], 6),
            "error_vs_tape_wide": round(err_w, 8),
            "error_vs_tape_narrow": round(err_n, 8),
            "reproduces_the_tape": bool(err_w < 1e-6 and err_n < 1e-6),
            "seconds": round(time.time() - t0, 1),
        }
    )
    print(
        f'gate: replay {gate["wide"]["mean_r"]:+.6f} / {gate["narrow"]["mean_r"]:+.6f}  '
        f'tape {measured_wide:+.6f} / {measured_narrow:+.6f}  '
        f'error {err_w:.2e} / {err_n:.2e}',
        flush=True,
    )
    if not rows[0]["reproduces_the_tape"]:
        print("GATE FAILED - the replay is not reporting the trades the tape took", flush=True)

    # 2. other sessions' paths, drift on and drift off
    cfg = sm.Config(increments="session_ohlc", donors=donors)
    for name, drift in (
        ("real paths, measured drift", None),
        ("real paths, drift removed", 0.0),
    ):
        t0 = time.time()
        r = rc.simulate(pop, cfg, drift=drift, paths_each=60, seed=SEED)
        rows.append(
            {
                "name": name,
                "wide_r": round(r["wide"]["mean_r"], 6),
                "narrow_r": round(r["narrow"]["mean_r"], 6),
                "gap": round(r["gap"], 6),
                "narrow_p_target": round(r["narrow"]["p_target"], 6),
                "narrow_p_close": round(r["narrow"]["p_close"], 6),
                "seconds": round(time.time() - t0, 1),
            }
        )
        print(
            f'{name:28s} gap {r["gap"]:+.4f}  narrow {r["narrow"]["mean_r"]:+.4f}  '
            f'nT {r["narrow"]["p_target"]:.4f}  {rows[-1]["seconds"]:.1f}s',
            flush=True,
        )

    payload = {
        "measured": {
            "wide_r": round(measured_wide, 6),
            "narrow_r": round(measured_narrow, 6),
            "gap": round(measured_gap, 6),
        },
        "note": (
            "No theorem fixes the drift-removed replay at zero: a real path "
            "with its mean taken out is not a martingale. Its distance from "
            "zero is the combined effect of real path shape, real recovery "
            "structure and real intrabar range, and it is reported as a "
            "measurement rather than as a bias."
        ),
        "rows": rows,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "replay.json").write_text(json.dumps(payload, indent=2))
    print("written", OUT / "replay.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
