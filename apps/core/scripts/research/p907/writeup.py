# ruff: noqa: RUF001
"""P907 — build docs/evidence/p907/report.html from families.json, with
P904's stylesheet so the milestone reports read as one series."""

from __future__ import annotations

import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p907"


def table(head, rows, num=()):
    th = "".join(f'<th class="n">{h}</th>' if i in num else f"<th>{h}</th>"
                 for i, h in enumerate(head))
    body = []
    for r in rows:
        cls = ""
        if r and r[0] in ("key", "ok", "bad"):
            cls, r = r[0], r[1:]
        tds = "".join(f'<td class="n">{c}</td>' if i in num else f"<td>{c}</td>"
                      for i, c in enumerate(r))
        body.append(f'<tr class="{cls}">{tds}</tr>' if cls else f"<tr>{tds}</tr>")
    return (f'<div class="scroll"><table><thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def head():
    src = (OUT.parent / "p904" / "report.html").read_text()
    h = src[:src.index("</head>")]
    return re.sub(r"<title>.*?</title>", "<title>Minimum Edge Discovery</title>",
                  h, flags=re.S) + "</head>"


def main():
    d = json.loads((OUT / "families.json").read_text())
    rows = sorted((r for r in d["rows"] if not r["overlay"]), key=lambda r: -r["ERV"])
    rank_rows = []
    for r in rows:
        t, c = r["p_targets"], r["p_targets_capital"]
        cls = "bad" if r["kill"] else ("key" if r["rank"] == 1 else "")
        row = [str(r["rank"]), r["name"], f"{r['pe']:.2f}",
               f"{r['p_survive_friction']:.2f}", f"{r['p_validate']:.2f}",
               f"{r['p_fit']:.2f}", f"{r['ERV']:.3f}",
               f"{t['+0.02R']:.2f}", f"{c['+0.02R']:.2f}", f"{c['+0.05R']:.2f}",
               "kill" if r["kill"] else "keep"]
        rank_rows.append((cls, *row) if cls else row)
    rob = d["robustness"]
    cv = d["capital_value"]["ftmo_2step_100k"]
    trend = next(r for r in rows if r["id"] == "TREND")

    body = f"""
<body><div class="wrap">
<p class="eyebrow">Project Aurum &middot; P907 &middot; Research prioritisation</p>
<h1>P907 — Minimum Edge Discovery</h1>
<p class="standfirst">What is the smallest real edge that powers a compliant prop-firm capital engine, and which
research direction most likely delivers it? <em>No backtests, no optimisation, no new strategies.</em> Every input
is a recorded judgement, and the ranking survives ±30% perturbation of all of them.</p>

<div class="verdict"><p class="q">Fund one direction</p>
<p class="a"><b>Diversified trend following</b> on FTMO’s CFD universe, for FTMO 2-Step</p>
<p class="sub">P(+0.02 R net) {trend['p_targets_capital']['+0.02R']:.2f} · P(+0.05 R net)
{trend['p_targets_capital']['+0.05R']:.2f} · ~5 months to a historical verdict, ~11 to a forward-confirmed one ·
ranks first in {rob['first']['TREND'] * 100:.1f}% of 4,000 perturbed worlds · ECAV at +0.02 R ≈
${cv['+0.02_ecav']:,.0f} per $1,000 of fees ({'+'}${cv['+0.02_ecav'] - cv['0.00_ecav']:,.0f} from the edge itself).</p></div>

<h2>Three findings that decide the ranking</h2>
<ol>
<li><strong>Targets are Sharpe ratios.</strong> At one trade a day, +0.01 / +0.02 / +0.03 / +0.05 R is an annual net Sharpe
of 0.16 / 0.32 / 0.48 / 0.79. <strong>+0.05 R is out of reach</strong> for every family (P ≤ 0.03). <strong>+0.02 R is reachable.</strong></li>
<li><strong>Risk capacity.</strong> FTMO caps risk per trade <em>idea</em> at 1–1.5%. Turn-of-month, H1 and FOMC trade 8–12
ideas a year, so they reach only ~5% annual volatility: ~1.5% a year against a 10% target, even if real. A multi-market
trend book has no such ceiling.</li>
<li><strong>Friction kills everything intraday.</strong> P906’s 0.06 R per trade is a Sharpe drag of ~0.95 at one trade a day.
Futures prop firms (and FTMO Futures) are flat-by-close, so every family that survives friction can only use FTMO CFD accounts.</li>
</ol>

<h2>Ranking by Expected Research Value</h2>
<p>ERV = P(exists) × P(survives friction) × P(validates) × P(fits the capital architecture). “Cap.-eq.” scales the edge by risk
capacity. Families below 25% of the best ERV are killed.</p>
{table(["#", "family", "P exists", "P survives", "P validates", "P fit", "ERV", "P(+0.02) edge", "P(+0.02) cap.-eq.", "P(+0.05) cap.-eq.", ""], rank_rows, num=(2, 3, 4, 5, 6, 7, 8, 9))}

<h2>The validation wall</h2>
<p>A +0.02 R edge is an annual Sharpe of 0.32. Detecting it with 80% power in one test needs <strong>62 years</strong> of untouched
data. No Aurum-native discovery (H1, ORB) can be proven at that size. A small edge can only be validated by confirming a
mechanism with independent century-long evidence and then measuring Aurum’s own net costs. That is why trend following wins.</p>

<h2>Answers to the final question</h2>
{table(["", "trend following"], [
    ["best direction", "diversified trend following (time-series momentum), FTMO CFD, 2-Step"],
    ["P(+0.02 R net)", f"{trend['p_targets_capital']['+0.02R']:.2f}"],
    ["P(+0.05 R net)", f"{trend['p_targets_capital']['+0.05R']:.2f}"],
    ["time to validate", "~5 months historical; ~11 months with forward cost confirmation"],
    ["ECAV at +0.02 R", f"${cv['+0.02_ecav']:,.0f} (P any payout {cv['+0.02_p_pay']:.2f})"],
    ["ECAV at +0.05 R", f"${cv['+0.05_ecav']:,.0f} (P any payout {cv['+0.05_p_pay']:.2f})"],
])}
<p class="dim">The capital values use P906’s i.i.d. engine. Trend’s autocorrelated, positively skewed stream will do worse, so
read $1,000–2,500 per $1,000 of fees at +0.02 R as realistic. Code: <code>apps/core/scripts/research/p907/</code>. Evidence:
<code>docs/evidence/p907/</code>.</p>
</div></body></html>"""
    (OUT / "report.html").write_text(head() + body)
    print("wrote report.html")


if __name__ == "__main__":
    main()
