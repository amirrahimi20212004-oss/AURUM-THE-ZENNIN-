"""Read every figure episode 03 shows or speaks and write project/evidence.json.

The research is BARAR-ZENIN's (the owner's portfolio-research repository):
its scoreboard of return signals against buy-and-hold, and its two-window
check of volatility targeting. Every figure is read from the committed
findings page at a pinned commit through `aurum_video.sources.GitEvidence`
(git blobs, never the working tree), matched by the content of its table
row, and cross-checked against milestone 001 where the milestone states it.
Nothing is typed in by hand; plain-language forms are recorded derivations.

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check  # recompute and require identical output

Needs a clone of BARAR-ZENIN containing the pinned commit, at ../BARAR-ZENIN
beside this repository or wherever BARAR_ZENIN_REPO points.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parents[1]
sys.path.insert(0, str(APP / "src"))

from aurum_video.sources import GitEvidence, repo_root  # noqa: E402

# episode 02's claim book and number words, imported rather than copied
_spec = importlib.util.spec_from_file_location(
    "ep02_evidence", ROOT.parent / "closest-edge" / "scripts" / "evidence.py"
)
assert _spec and _spec.loader
_ep02 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ep02)
Book, words, say_decimal, MINUS = _ep02.Book, _ep02.words, _ep02.say_decimal, _ep02.MINUS

COMMIT = "e6dded9dd3cd1d7c5a5b2a855aa38317a0bf295b"  # BARAR-ZENIN, "Add CLAUDE.md ..."
FINDINGS = "research-notes/findings.md"
MILESTONE = "docs/milestones/001-foundation-and-first-evidence.md"


def bz_repo() -> Path:
    env = os.environ.get("BARAR_ZENIN_REPO")
    return Path(env) if env else repo_root(ROOT).parent / "BARAR-ZENIN"


def cells(row: str) -> list[str]:
    return [c.strip().strip("*").strip() for c in row.strip().strip("|").split("|")]


def num(s: str) -> float:
    return float(s.replace("−", "-").replace("%", "").replace("*", "").split()[0])


def two_places(v: float) -> float:
    """Half-up to two places from the decimal text, so 0.565 shows as 0.57
    (binary floats would round it down)."""
    return float(Decimal(repr(v)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def score_display(v: float) -> str:
    return f"{two_places(v):.2f}".replace("-", MINUS)


def say_score(v: float) -> str:
    return say_decimal(two_places(v), 2)


def build() -> dict[str, Any]:
    bz = GitEvidence(bz_repo(), "BARAR-ZENIN", COMMIT)
    b = Book(bz, bz)
    b.ev = {"bz": bz}

    def row(needle: str) -> tuple[list[str], str]:
        text, ref = b.line("bz", FINDINGS, needle)
        return cells(text), ref

    # ---- the universes ----
    head, ref = b.line("bz", FINDINGS, "### Crypto — Coinbase, 2019–2026, 2,785 daily bars")
    days = int(re.search(r"([\d,]+) daily bars", head).group(1).replace(",", ""))  # type: ignore[union-attr]
    y0, y1 = re.search(r"(\d{4})–(\d{4})", head).groups()  # type: ignore[union-attr]
    b.add("crypto_days", "crypto daily bars", days, [ref], display=f"{days:,}", speak=words(days))
    b.add("crypto_years", "crypto period", f"{y0}–{y1}", [ref], display=f"{y0}–{y1}")
    b.add("crypto_first", "first crypto year", int(y0), [ref], display=y0, speak=_ep02.say_year(int(y0)))
    b.add("crypto_last", "last crypto year", int(y1), [ref], display=y1, speak=_ep02.say_year(int(y1)))
    head, ref = b.line("bz", FINDINGS, "### FX — ECB fixings + carry, 2015–2026, 2,974 daily bars")
    fx_days = int(re.search(r"([\d,]+) daily bars", head).group(1).replace(",", ""))  # type: ignore[union-attr]
    b.add("fx_days", "FX daily bars", fx_days, [ref], display=f"{fx_days:,}")
    b.add("fx_years", "FX period", "2015–2026", [ref], display="–".join(re.search(r"(\d{4})–(\d{4})", head).groups()))  # type: ignore[union-attr]

    # ---- the cost levels the scoreboard was run at (column headers) ----
    # both scoreboards share this header; it must appear exactly twice, identically
    needle = "| Desk | Sharpe @5bp | Sharpe @20bp | Edge vs null @20bp |"
    lines = bz.read(FINDINGS).decode().splitlines()
    hits = [i for i, ln in enumerate(lines) if needle in ln]
    if len(hits) != 2:
        raise SystemExit(f"expected the scoreboard header twice, found {len(hits)}")
    hdr, ref = lines[hits[0]], bz.ref(FINDINGS, f"L{hits[0] + 1}").uri()
    lo, hi = (int(x) for x in re.findall(r"@(\d+)bp", hdr)[:2])
    for cid, v in (("cost_low", lo), ("cost_high", hi)):
        b.add(
            cid,
            f"trading cost, basis points ({v} bp of $100 is {v} cents)",
            v,
            [ref],
            display=f"{v}¢",
            speak=f"{words(v)} cents",
            unit="cents per $100 traded",
        )
    b.add("usd_100", "the $100 that cents are quoted against", 100, [], display="$100",
          derivation="unit: 1 bp of $100 is 1 cent", inputs=("cost_low", "cost_high"))

    # ---- crypto scoreboard ----
    for cid, needle in (
        ("c_null", "| random-walk (null) | 0.570 | 0.566 | — |"),
        ("c_ewma", "| EWMA | 0.570 | 0.566 | **+0.000** |"),
        ("c_mom", "| ts-momentum | 0.628 | 0.568 | **+0.002** |"),
        ("c_bh", "| **buy & hold** | **0.748** | **0.748** | **+0.182** |"),
    ):
        c, ref = row(needle)
        for col, tag in ((1, "lo"), (2, "hi")):
            v = num(c[col])
            b.add(
                f"{cid}_{tag}",
                f"crypto Sharpe, {c[0]}, at {lo if tag == 'lo' else hi} bp",
                v,
                [ref],
                display=score_display(v),
                speak=say_score(v),
                unit="Sharpe ratio (return per unit of volatility)",
            )

    # ---- FX scoreboard (20 bp) ----
    for cid, needle in (
        ("f_null", "| random-walk (null) | −0.430 | −0.435 | — |"),
        ("f_ewma", "| EWMA | −0.408 | −0.412 | +0.022 |"),
        ("f_mom", "| ts-momentum | −0.403 | −0.407 | +0.028 |"),
        ("f_carry", "| carry | −0.383 | −0.388 | **+0.046** |"),
        ("f_bh", "| **buy & hold** | **−0.248** | **−0.248** | **+0.187** |"),
    ):
        c, ref = row(needle)
        v = num(c[2])
        b.add(f"{cid}_hi", f"FX Sharpe, {c[0]}, at {hi} bp", v, [ref],
              display=score_display(v), speak=say_score(v), unit="Sharpe ratio")
    ideas = ("c_ewma", "c_mom", "f_carry")
    b.add("n_ideas", "return signals tested against the null (EWMA, momentum, carry)", len(ideas), [],
          display=str(len(ideas)), speak=words(len(ideas)),
          derivation="EWMA, ts-momentum and carry rows of the two scoreboards", inputs=("c_ewma_hi", "c_mom_hi", "f_carry_hi"))
    verdict, ref = b.line("bz", FINDINGS, "**Nothing has beaten buy-and-hold. Nothing has cleared Gate 2 (+0.3 vs null).**")
    b.add("verdict", "the scoreboard's verdict", verdict.strip("*"), [ref], display="NOTHING HAS BEATEN BUY-AND-HOLD")

    # ---- volatility targeting: two disjoint windows (crypto, 20 bp, random-walk desk) ----
    _, ref_ctx = b.line("bz", FINDINGS, "Volatility targeting (`portfolio/vol_target.py`) — crypto, 20bp, random-walk")
    for k, needle in (
        ("w1", "| 2019–2022 | 0.525 | 0.565 ✅ | 79% | **30%** | **28%** |"),
        ("w2", "| 2022–2026 | 0.492 | 0.355 ❌ | 60% | **34%** | **30%** |"),
    ):
        c, ref = row(needle)
        ya, yb = (int(y) for y in c[0].split("–"))
        b.add(f"{k}_years", f"window {k[1]}", c[0], [ref, ref_ctx], display=c[0],
              speak=f"{_ep02.say_year(ya)} to {_ep02.say_year(yb)}")
        for col, cid, label in (
            (1, f"{k}_s_none", "Sharpe without volatility targeting"),
            (2, f"{k}_s_vt", "Sharpe with volatility targeting (EWMA)"),
        ):
            v = num(c[col])
            b.add(cid, f"{label}, {c[0]}", v, [ref], display=score_display(v), speak=say_score(v), unit="Sharpe ratio")
        for col, cid, label in (
            (3, f"{k}_dd_none", "max drawdown without volatility targeting"),
            (4, f"{k}_dd_vt", "max drawdown with volatility targeting (EWMA)"),
        ):
            v = num(c[col])
            b.add(cid, f"{label}, {c[0]}", v, [ref], display=f"{v:.0f}%", speak=f"{words(int(v))} percent", unit="% fall from a peak")

    # milestone 001 states the same split result; require that it does
    ms, ref_ms = b.line("bz", MILESTONE, "then −0.14); drawdown reduction held on both (79%→30%, 60%→34%). Reported split")
    want = f"{b.claims['w1_dd_none']['display']}→{b.claims['w1_dd_vt']['display']}, {b.claims['w2_dd_none']['display']}→{b.claims['w2_dd_vt']['display']}"
    if want not in ms:
        raise SystemExit(f"milestone 001 disagrees with the findings table: {want!r} not in {ms!r}")
    for k in ("w1", "w2"):
        b.claims[f"{k}_dd_vt"]["refs"].append(ref_ms)
    return {
        "pins": {"barar_zenin": {"repo": "BARAR-ZENIN", "commit": COMMIT}},
        "claims": b.claims,
        "series": {},
    }


def main() -> None:
    out = ROOT / "project" / "evidence.json"
    data = json.dumps(build(), indent=1, ensure_ascii=False)
    if "--check" in sys.argv:
        if out.read_text() != data:
            raise SystemExit("evidence.json differs from a fresh extraction")
        print("evidence.json reproduces")
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(data)
    claims = json.loads(data)["claims"]
    print(f"{len(claims)} claims -> {out.relative_to(ROOT)}")
    for k, v in claims.items():
        print(f"  {k:14s} {v['display']!s:16s} {v['label']}")


if __name__ == "__main__":
    main()
