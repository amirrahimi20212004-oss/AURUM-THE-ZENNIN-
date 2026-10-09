"""P911 — fetch HistData.com free M1 ASCII bars (BID quotes, EST without DST).

Source pages: https://www.histdata.com/download-free-forex-historical-data/
?/ascii/1-minute-bar-quotes/<pair>/<year>[/<month>]; the zip is POSTed
from /get.php with the page's one-time `tk`. Completed years come as one
yearly zip; the current year only month by month.

Specification (HistData's own page, read 2026-10-09): timestamps are
"Eastern Standard Time (EST) ... WITHOUT Day Light Savings adjustments";
fields "DateTime Stamp;Bar OPEN Bid Quote;Bar HIGH Bid Quote;Bar LOW Bid
Quote;Bar CLOSE Bid Quote;Volume"; volume is always 0; no upstream source
and no licence terms are stated. Raw zips stay in the scratchpad (not
committed); their sha256 go into docs/evidence/p911/hd_manifest.json.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/hd")
EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p911"
PAGE = "https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{p}/{y}{m}"
GET = "https://www.histdata.com/get.php"
PAIRS = {"SPXUSD": "US500", "NSXUSD": "US100", "GRXEUR": "GER40"}
YEARS = range(2015, 2026)
CURRENT = (2026, range(1, 10))


def _curl(args):
    return subprocess.run(["curl", "-sS", "-m", "180", "-A", "Mozilla/5.0", *args],
                          capture_output=True, check=False)


def fetch(pair, year, month=None):
    tag = f"{year}" + (f"{month:02d}" if month else "")
    out = SCRATCH / f"{pair}_{tag}.zip"
    if out.exists() and out.stat().st_size > 1000:
        return out, "cached"
    jar = SCRATCH / "cj.txt"
    url = PAGE.format(p=pair.lower(), y=year, m=f"/{month}" if month else "")
    for k in range(4):
        page = _curl(["-c", str(jar), url]).stdout.decode("utf-8", "replace")
        m = re.search(r'id="tk" value="([0-9a-f]+)"', page)
        if not m:
            time.sleep(5 * (k + 1))
            continue
        _curl(["-b", str(jar), "-e", url, "-X", "POST", "-o", str(out), "-d",
               f"tk={m.group(1)}&date={year}&datemonth={tag}&platform=ASCII"
               f"&timeframe=M1&fxpair={pair}", GET])
        if out.exists() and out.stat().st_size > 1000:
            return out, "ok"
        time.sleep(5 * (k + 1))
    return None, "failed"


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    jobs = [(p, y, None) for p in PAIRS for y in YEARS]
    jobs += [(p, CURRENT[0], m) for p in PAIRS for m in CURRENT[1]]
    man = {}
    for p, y, m in jobs:
        f, st = fetch(p, y, m)
        print(p, y, m, st, flush=True)
        if f is not None:
            man[f.name] = {"sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                           "bytes": f.stat().st_size}
        time.sleep(3)
    EV.mkdir(parents=True, exist_ok=True)
    (EV / "hd_manifest.json").write_text(json.dumps(
        {"source": PAGE, "pairs": PAIRS, "files": man,
         "missing": [f"{p}_{y}{'' if m is None else f'{m:02d}'}" for p, y, m in jobs
                     if f"{p}_{y}{'' if m is None else f'{m:02d}'}.zip" not in man]},
        indent=1))


if __name__ == "__main__":
    sys.exit(main())
