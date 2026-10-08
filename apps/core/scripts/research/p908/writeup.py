# ruff: noqa: RUF001
"""P908 — build docs/evidence/p908/report.html from model.json, capital.json
and verdict.json, with P904's stylesheet."""

from __future__ import annotations

import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p908"


def load(n):
    return json.loads((OUT / f"{n}.json").read_text())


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
    return re.sub(r"<title>.*?</title>", "<title>Retail Trend Feasibility</title>",
                  h, flags=re.S) + "</head>"


def main():
    m, cap, v = load("model"), load("capital"), load("verdict")
    med = m["base"]["median"]
    chain = [
        ["institutional gross (60–100 futures, bonds, no markup)", f"{med['institutional']:.2f}"],
        [f"× breadth and missing bonds (×{med['breadth_factor']:.2f})", f"{med['retail_gross']:.2f}"],
        ("bad", "− financing markup on ~15× notional per unit of volatility",
         f"−{med['financing']:.2f}"),
        ["− execution, construction, rebalancing, data", f"−{med['other']:.2f}"],
        ("key", "FTMO net (median)", f"{m['base']['net_p50']:.2f}"),
    ]
    worlds = []
    for k, lab in (("base", "retail-typical markups (prior 0.6)"),
                   ("markup_half", "half of retail-typical (0.3)"),
                   ("markup_zero", "near zero, futures-like (0.1)")):
        t = m[k]["p_targets"]
        worlds.append([lab, f"{m[k]['net_p50']:.2f}", f"{t['+0.01R']:.2f}",
                       f"{t['+0.02R']:.3f}", f"{t['+0.05R']:.3f}"])
    p = v["p_targets"]
    worlds.append(("key", "weighted", "—", f"{p['+0.01R']:.2f}", f"{p['+0.02R']:.3f}",
                   f"{p['+0.05R']:.3f}"))
    div = []
    for n, d in m["diversification"].items():
        div.append([n, f"{d['n_eff']:.1f}", f"{d['G']:.1f}", f"{d['mc']['net_p50']:+.2f}",
                    f"{d['mc']['p_targets']['+0.02R']:.3f}"])
    sk = m["swap_kill"]["20"]
    caprows = []
    for r in cap["rows"]:
        if r["edge"] in (0.0, 0.02, 0.05):
            pr = r["programme"]
            caprows.append([r["account"].replace("_100k", "").replace("ftmo_", "FTMO ")
                            .replace("1step", "1-Step").replace("2step", "2-Step"),
                            r["vol"], f"{r['edge']:+.2f}", f"{pr['p_pay90']:.2f}",
                            f"{pr['p_pay']:.2f}", f"${pr['ecav']:,.0f}", f"{pr['p_loss']:.2f}"])

    body = f"""
<body><div class="wrap">
<p class="eyebrow">Project Aurum &middot; P908 &middot; Feasibility and falsification</p>
<h1>P908 — Retail Trend Feasibility</h1>
<p class="standfirst">Can a retail trend-following book on FTMO keep +0.02 R net? <em>Before costs, mostly.
After financing, almost certainly not, unless FTMO’s swap markups are far below retail norms.</em> That one number
is readable for free, so it comes next.</p>

<div class="verdict"><p class="q">Verdict</p>
<p class="a">Suspend trend. <b>Measure FTMO’s swaps first</b> (one week, $0).</p>
<p class="sub">P(+0.02 R) {p['+0.02R']:.3f} · P(+0.05 R) &lt; 0.001 · P(capital engine)
{v['p_capital_engine(+0.02R and survives FTMO)']:.2f} · swap kill line ≈ {sk['kill_+0.02R_median_world'] * 100:.2f}% a year
average markup (median world), {sk['kill_+0.02R_p90_world'] * 100:.1f}% (optimistic world); retail-typical is 1–3%.</p></div>

<h2>Institutional edge → FTMO edge (annual Sharpe, median world)</h2>
{table(["stage", "Sharpe"], chain, num=(1,))}
<p>A volatility-targeted book carries about {med['G']:.0f}× its volatility in notional, most of it low-volatility FX.
Each 1% a year of swap markup over futures-equivalent carry costs about {med['G'] / 100:.2f} of Sharpe, whatever the
volatility target. Dropping FX does not help: indices and commodities carry higher markups.</p>

<h2>Everything turns on the swap markup</h2>
{table(["financing world", "median net Sharpe", "P(+0.01 R)", "P(+0.02 R)", "P(+0.05 R)"], worlds, num=(1, 2, 3, 4))}

<h2>Diversification</h2>
<p>FTMO lists no bonds or rates. Its ~166 symbols collapse to about 17 independent bets. Beyond ~20 markets, extra symbols add
correlated, low-volatility notional and therefore more financing, but no new bets.</p>
{table(["markets", "effective bets", "notional per unit vol", "median net Sharpe", "P(+0.02 R)"], div, num=(1, 2, 3, 4))}

<h2>Capital value (P906 engine, $1,000 fees, 12 months)</h2>
<p>Zero net edge already shows positive ECAV: that is FTMO’s payout option, not trend. Trend buys only the increment,
about +$460–700 a year at +0.02 R.</p>
{table(["account", "book vol", "net edge", "P(pay ≤ 90d)", "P(pay, 12 months)", "ECAV", "P(fee loss)"], caprows, num=(2, 3, 4, 5, 6))}

<h2>Next milestone</h2>
<p><strong>P909 — FTMO Cost Ledger.</strong> Read swap points, spreads and commissions for ~25 symbols from a free FTMO trial over
2–3 weeks, including a triple-swap Wednesday, then rerun this model. Decision rule:</p>
<ul>
<li>average markup ≤ 0.5% a year → fund trend replication;</li>
<li>0.5–1% → fund only daily index mean reversion;</li>
<li>above 1% → terminate trend and all multi-week FTMO families.</li>
</ul>
<p class="dim">Code: <code>apps/core/scripts/research/p908/</code>. Evidence: <code>docs/evidence/p908/</code>. Swap markups are assumed
ranges; FTMO’s tables could not be read.</p>
</div></body></html>"""
    (OUT / "report.html").write_text(head() + body)
    print("wrote report.html")


if __name__ == "__main__":
    main()
