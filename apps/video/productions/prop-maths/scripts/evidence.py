"""Read every figure episode 06 shows or speaks and write project/evidence.json.

The research is Aurum P910's account-rule and risk audit: 5,000 simulated
traders per setting through a published $100,000 one-step prop-firm
challenge, at four risk levels and five assumed edges, and P909's industry
figures (FPFX: 14% pass, 7% of traders paid). Every figure is read through
`aurum_video.sources.GitEvidence` at the pinned eager-tesla commit, from a
JSON row selected by its settings or a line matched by its content. The firm
is named in the evidence, not on screen.

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check  # recompute and require identical output
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parents[1]
sys.path.insert(0, str(APP / "src"))

from aurum_video.sources import GitEvidence, repo_root  # noqa: E402

_spec = importlib.util.spec_from_file_location("ep02_evidence", ROOT.parent / "closest-edge" / "scripts" / "evidence.py")
assert _spec and _spec.loader
_ep02 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ep02)
Book, words = _ep02.Book, _ep02.words
EAGER = _ep02.EAGER

AUDIT = "docs/evidence/p910/risk_audit.json"
AUDIT_DOC = "docs/evidence/p910/06-account-rule-and-risk-audit.md"
P909 = "docs/evidence/p909/00-capital-acquisition-reality-check.md"


def usd(v: float) -> str:
    s = f"${abs(round(v)):,}"
    return ("+" if v > 0 else "−" if v < 0 else "") + s


def say_usd(v: float) -> str:
    n = abs(round(v))
    return ("plus " if v > 0 else "minus " if v < 0 else "") + f"{words(n)} dollars"


def pct(v: float) -> str:
    return f"{round(v * 100)}%"


def say_pct(v: float) -> str:
    return f"{words(round(v * 100))} percent"


def build() -> dict[str, Any]:
    ev = GitEvidence(repo_root(ROOT), "AURUM-THE-ZENNIN-", EAGER)
    b = Book(ev, ev)
    b.ev = {"eager": ev}

    n, ref = b.j("eager", AUDIT, "/config/N")
    b.add("n_sims", "simulated traders per setting", n, [ref], display=f"{n:,}", speak=words(n))
    fee, ref = b.j("eager", AUDIT, "/config/fee")
    b.add("fee", "challenge fee, US dollars", fee, [ref], display=f"${round(fee):,}", speak=f"{words(round(fee))} dollars")
    _, ref = b.line("eager", AUDIT_DOC, "# P910 Phase 4 — Account Rule and Risk Audit (FTMO 1-Step 100K)")
    b.add("account", "the challenge simulated (named in the evidence, not on screen)", "1-Step 100K", [ref], display="$100,000",
          speak="a hundred thousand dollar")
    txt, ref = b.line("eager", AUDIT_DOC, "At 0.25% the 10% target is 40 R away.")
    tgt = int(re.search(r"the (\d+)% target", txt).group(1))  # type: ignore[union-attr]
    b.add("target", "profit target, % of the account", tgt, [ref], display=f"{tgt}%")
    txt, ref = b.line("eager", AUDIT_DOC, "| risk per trade | k (losses to the 10% limit) |")
    lim = int(re.search(r"the (\d+)% limit", txt).group(1))  # type: ignore[union-attr]
    b.add("max_loss", "maximum loss limit, % of the account", lim, [ref], display=f"{lim}%")
    txt, ref = b.line("eager", AUDIT_DOC, "One loss at 1.4% is under the 3% daily limit")
    day = int(re.search(r"the (\d+)% daily limit", txt).group(1))  # type: ignore[union-attr]
    b.add("daily_loss", "daily loss limit, % of the account", day, [ref], display=f"{day}%")

    rows, _ = b.j("eager", AUDIT, "/rows")

    def row(label: str, edge: float) -> tuple[dict, int]:
        hits = [i for i, r in enumerate(rows) if r["label"] == label and r["edge"] == edge and not r["reinvest"]]
        if len(hits) != 1:
            raise SystemExit(f"{label} {edge}: {len(hits)} rows")
        return rows[hits[0]], hits[0]

    for cid, label in (("r025", "0.25%"), ("r050", "0.50%"), ("r100", "1.00%"), ("r140", "1.40%")):
        r, i = row(label, 0.0)
        ref = ev.ref(AUDIT, f"/rows/{i}").uri()
        b.add(f"{cid}_risk", f"risk per trade, {label}", r["risk_eval_pct"], [ref], display=label.replace(".00%", "%").replace("0.50%", "0.5%").replace("1.40%", "1.4%"),
              speak={"0.25%": "a quarter of a percent", "0.50%": "half a percent", "1.00%": "one percent", "1.40%": "one point four percent"}[label])
        b.add(f"{cid}_ev", f"expected net $ per ticket after fees, zero edge, {label}", r["ev_net_usd"], [ref], display=usd(r["ev_net_usd"]),
              speak=say_usd(r["ev_net_usd"]))
        b.add(f"{cid}_loss", f"share of traders who lose money, zero edge, {label}", r["p_net_loss"], [ref], display=pct(r["p_net_loss"]),
              speak=say_pct(r["p_net_loss"]))
        b.add(f"{cid}_open", f"share still short of the target after 12 months, zero edge, {label}", r["p_open_first_eval_12m"], [ref],
              display=pct(r["p_open_first_eval_12m"]), speak=say_pct(r["p_open_first_eval_12m"]))
        b.add(f"{cid}_pass", f"share passing the first evaluation, zero edge, {label}", r["p_pass_first_eval"], [ref], display=pct(r["p_pass_first_eval"]))
        b.add(f"{cid}_paid", f"share with a first payout within 12 months, zero edge, {label}", r["p_first_payout_12m"], [ref], display=pct(r["p_first_payout_12m"]))
        b.add(f"{cid}_p90", f"the luckiest tenth's net result (p90), zero edge, {label}", r["net_p90"], [ref], display=usd(r["net_p90"]))
    loss = b.claims["r140_loss"]["value"]
    b.add("r140_lose_n", "the same, of every 100 traders", round(loss * 100), [], display=str(round(loss * 100)),
          derivation="round(r140_loss × 100)", inputs=("r140_loss",))
    r, i = row("1.40%", -0.1)
    b.add("r140_neg_ev", "expected net $ at 1.4% risk and an edge of −0.10R (a losing trader)", r["ev_net_usd"],
          [ev.ref(AUDIT, f"/rows/{i}").uri()], display=usd(r["ev_net_usd"]), speak=say_usd(r["ev_net_usd"]))

    txt, ref = b.line("eager", P909, "**FPFX** (300,000+ accounts, 100,000 traders, 10 firms, 2024)")
    pa, pd = (int(x) for x in re.findall(r"\*\*(\d+)%\*\* pass.*?\(\*\*(\d+)%\*\* of traders\)", txt)[0])
    b.add("ind_pass", "industry: share of challenge traders who pass (FPFX, 2024)", pa, [ref], display=f"{pa}%", speak=f"{words(pa)} percent")
    b.add("ind_paid", "industry: share of traders ever paid (FPFX, 2024)", pd, [ref], display=f"{pd}%", speak=f"{words(pd)} percent")
    _, ref = b.line("eager", AUDIT_DOC, "which nothing in P800–P910 has measured above zero.")
    b.add("no_edge", "no measured net edge above zero in P800-P910", "none measured above zero", [ref], display="NONE MEASURED ABOVE ZERO")
    return {"pins": {"eager": {"branch": "claude/eager-tesla-90orqs", "commit": EAGER}}, "claims": b.claims, "series": {}}


def main() -> None:
    out = ROOT / "project" / "evidence.json"
    data = json.dumps(build(), indent=1, ensure_ascii=False)
    if "--check" in sys.argv:
        if out.read_text() != data:
            raise SystemExit("evidence.json differs from a fresh extraction")
        print("evidence.json reproduces")
        return
    out.write_text(data)
    claims = json.loads(data)["claims"]
    print(f"{len(claims)} claims -> {out.relative_to(ROOT)}")
    for k, v in claims.items():
        print(f"  {k:12s} {v['display']!s:24s} {v['label']}")


if __name__ == "__main__":
    main()
