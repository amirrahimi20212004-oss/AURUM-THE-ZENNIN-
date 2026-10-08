# ruff: noqa: RUF001, N802
"""P905 — build docs/evidence/p905/report.html from the stage JSON.

The stylesheet is P904's report stylesheet, copied verbatim so the
milestone reports read as one series.
"""

from __future__ import annotations

import json
import re

from study import OUT
from tables import load, ranking

NAMES = {
    "fn_rapid_50k": "FundedNext Rapid 50K", "ftmo_2step_100k": "FTMO 2-Step 100K",
    "ftmo_1step_100k": "FTMO 1-Step 100K", "tradeify_50k": "Tradeify 50K (unverified)",
    "fn_flex_50k": "FundedNext Flex 50K", "topstep_50k": "Topstep 50K",
    "instant_futures_50k": "Instant futures 50K (assumed)",
    "topstep_100k": "Topstep 100K", "mffu_rapid_50k": "MFFU Rapid 50K",
    "apex_50k_intra": "Apex 50K Intraday", "fn_stellar_instant_20k":
    "FN Stellar Instant 20K", "apex_50k_eod": "Apex 50K EOD",
    "etf_50k_intra": "Elite Trader Funding 50K",
}


def style():
    src = (OUT.parent / "p904" / "report.html").read_text()
    head = src[:src.index("</head>")]
    head = re.sub(r"<title>.*?</title>", "<title>Capital Acquisition Architecture</title>",
                  head, flags=re.S)
    return head + "</head>"


def table(head, rows, num=()):
    th = "".join(f'<th class="n">{h}</th>' if i in num else f"<th>{h}</th>"
                 for i, h in enumerate(head))
    body = []
    for r in rows:
        cls = r[0] if isinstance(r, tuple) and r and r[0] in ("key", "ok", "bad") else ""
        cells = r[1:] if cls else r
        tds = "".join(f'<td class="n">{c}</td>' if i in num else f"<td>{c}</td>"
                      for i, c in enumerate(cells))
        body.append(f'<tr class="{cls}">{tds}</tr>' if cls else f"<tr>{tds}</tr>")
    return (f'<div class="scroll"><table><thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def usd(x):
    return f"−${-x:,.0f}" if x < 0 else f"${x:,.0f}"


def edge_chart(rows):
    pts = sorted((float(r["label"].split("|")[1]), r["ecav"], r["p_pay90"])
                 for r in rows if r["label"].startswith("EDGE"))
    W, H, L, B = 640, 260, 54, 34
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(min(ys), 0), max(ys) * 1.05

    def X(v):
        return L + (v - x0) / (x1 - x0) * (W - L - 12)

    def Y(v):
        return H - B - (v - y0) / (y1 - y0) * (H - B - 12)

    path = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}"
                    for i, (x, y, _) in enumerate(pts))
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="ECAV against edge">']
    for v in range(0, int(y1) + 1, 2000):
        out.append(f'<line class="ax" x1="{L}" x2="{W - 12}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                   f'<text class="axlab" x="{L - 6}" y="{Y(v) + 3:.1f}" text-anchor="end">'
                   f'{usd(v)}</text>')
    out.append(f'<line class="zero" x1="{L}" x2="{W - 12}" y1="{Y(0):.1f}" y2="{Y(0):.1f}"/>')
    for x in (-0.05, -0.02, 0, 0.01, 0.02, 0.05):
        out.append(f'<text class="axlab" x="{X(x):.1f}" y="{H - B + 16}" '
                   f'text-anchor="middle">{x:+.2f}</text>')
    out.append(f'<path d="{path}" fill="none" stroke="var(--accent)" stroke-width="2.2"/>')
    for x, y, _ in pts:
        out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="3.2" fill="var(--accent)"/>')
    out.append(f'<text class="axlab" x="{W - 12}" y="{H - 4}" text-anchor="end">'
               'edge, R per trade (net of friction)</text></svg>')
    return "".join(out)


def main():
    sw, lev, stk = load("sweep"), load("levers"), load("stacking")
    rk = [r for r in ranking(sw) if r["edge"] == "e0.0"]
    rk2 = {r["key"]: r for r in ranking(sw) if r["edge"] == "e0.02"}
    L = {r["label"]: r for r in lev["rows"]}
    base = L["EDGE|0.0"]
    S = {r["label"]: r for r in stk["rows"]}

    rank_rows = []
    for i, r in enumerate(rk, 1):
        a = r["ecav"]
        cls = "bad" if r["dominated_by"] else ("key" if i == 1 else "")
        row = [f"{i}", NAMES[r["key"]], f"{usd(a['ecav'])} ± {a['ecav_se']:.0f}",
               f"{a['p_pay90']:.2f}", f"{r['p_pay90']['p_pay90']:.2f}",
               f"{a['t_first_med']}", f"{a['eff']:.2f}",
               f"{a['survival']:.2f}", usd(r["ref"]["ecav"]),
               usd(rk2[r["key"]]["ecav"]["ecav"]),
               "dominated" if r["dominated_by"] else "–"]
        rank_rows.append((cls, *row) if cls else row)

    lever_rows = []
    for lab, name in (
        ("SIZE|default k8/8", "Sizing: reference k 8/8 instead of optimal"),
        ("BUDGET|500", "Fee budget $500 instead of $1,000"),
        ("BUDGET|2000", "Fee budget $2,000 (horizon binds)"),
        ("CONS|none", "Funded consistency 40% → none"),
        ("CONS|0.30", "Funded consistency 40% → 30%"),
        ("STACK|3 same rho1", "Stack ×3, copy-traded (ρ 1)"),
        ("STACK|3 same rho0", "Stack ×3, independent (ρ 0)"),
        ("EDGE|0.01", "Edge +0.01 R"),
        ("EDGE|0.05", "Edge +0.05 R"),
        ("EDGE|-0.02", "Edge −0.02 R (friction only)"),
    ):
        r = L[lab]
        lever_rows.append([name, usd(r["ecav"] - base["ecav"]),
                           f"{r['p_pay90'] - base['p_pay90']:+.2f}",
                           f"{r['p_loss']:.2f}"])

    stack_rows = []
    for lab, name in (
        ("SEQ|fn_rapid_50k|e0.0|B1000.0", "FN Rapid, sequential, $1,000"),
        ("SEQ|fn_rapid_50k|e0.0|B3000.0", "FN Rapid, sequential, $3,000"),
        ("SIM3|fn_rapid_50k|e0.0|rho1.0", "FN Rapid ×3, ρ 1 (copy)"),
        ("SIM3|fn_rapid_50k|e0.0|rho0.5", "FN Rapid ×3, ρ 0.5"),
        ("SIM5|fn_rapid_50k|e0.0|rho0.5", "FN Rapid ×5, ρ 0.5"),
        ("MIXFIRM|ftmo_1step_100k+topstep_50k+fn_rapid_50k|e0.0|rho1.0",
         "FTMO 1-Step + Topstep + FN Rapid, ρ 1"),
        ("EVAL+INST|e0.0", "FN Rapid + instant, ρ 1"),
    ):
        r = S[lab]
        fc = r.get("fail_corr")
        stack_rows.append([name, usd(r["ecav"]), f"{r['p_pay90']:.2f}",
                           f"{r['p_loss']:.2f}", f"{r['eff']:.2f}",
                           "–" if fc is None else f"{fc:.2f}"])

    reg = load("tables")["geometry"]
    reg_rows = []
    for g in reg:
        weakest = "OFFICIAL"
        txt = json.dumps(g["grades"])
        for lvl in ("ASSUMED", "UNVERIFIED", "AGGREGATOR", "P800"):
            if lvl in txt:
                weakest = lvl
                break
        reg_rows.append([NAMES.get(g["key"], g["key"]),
                         f"${g['fee']:,.2f}{'/mo' if g['monthly'] else ''}",
                         g["target"],
                         f"{g['f_dd']:.0%} {g['f_kind']}",
                         "–" if g["f_consistency"] is None else f"{g['f_consistency']:.0%}",
                         f"{g['split']:.0%}", weakest])

    body = f"""
<body><div class="wrap">
<p class="eyebrow">Project Aurum &middot; P905 &middot; Milestone</p>
<h1>P905 — Capital Acquisition Architecture</h1>
<p class="standfirst">Funded accounts as an optimisation problem. 13 account types, one
barrier engine, synthetic trade streams only. No edge is assumed: the edge is a scenario
dial. <em>The answer is that sizing, rules and stacking move capital acquisition more than
any edge the project has measured.</em></p>

<div class="verdict"><p class="q">What moves capital acquisition most</p>
<p class="a">At zero edge, the <b>sizing policy</b> is worth 0.025 R per trade of edge on ECAV.
On the probability of a payout inside 90 days it is worth more than a +0.05 R edge.</p>
<p class="sub">FundedNext Rapid 50K, $1,000 fee budget, 12 months. A reference policy (risk = drawdown/8) gives
ECAV {usd(L['SIZE|default k8/8']['ecav'])} and P(pay ≤ 90d) {L['SIZE|default k8/8']['p_pay90']:.2f}. The two-stage policy (sprint the evaluation at
drawdown/3, protect the funded account at drawdown/8) gives {usd(base['ecav'])} and {base['p_pay90']:.2f}.</p></div>

<div class="cards">
<div class="card"><p class="tag">ECAV breakeven</p><p class="big">≈ −0.035 R</p>
<p class="lbl">per trade, net of friction (FN Rapid)</p>
<p>Zero edge earns {usd(base['ecav'])}; −0.02 R earns {usd(L['EDGE|-0.02']['ecav'])}; −0.05 R loses {usd(-L['EDGE|-0.05']['ecav'])}. P833/P834 measured ORB friction at 0.03–0.05 R.</p></div>
<div class="card"><p class="tag">Value of +0.01 R</p><p class="big">{usd(L['EDGE|0.01']['ecav'] - base['ecav'])}</p>
<p class="lbl">ECAV per slot-year, +{L['EDGE|0.01']['p_pay90'] - base['p_pay90']:.2f} P90</p>
<p>Three copy-traded accounts add {usd(L['STACK|3 same rho1']['ecav'] - base['ecav'])}, the equivalent of +0.042 R.</p></div>
<div class="card"><p class="tag">Weak edges vs one strong</p><p class="big">no gain</p>
<p class="lbl">beyond √K / √(1+(K−1)ρ)</p>
<p>A vol-targeted portfolio does not beat the single stream with its daily Sharpe on P90 in 159 of 162 cells.</p></div>
</div>

<h2>Ranking at zero edge</h2>
<p>Each account at its own ECAV-optimal policy, selected on N = 1,500 and re-run on N = 10,000
with a fresh seed. P90† is at the payout-speed-optimal policy. REF is ECAV at one fixed policy
(drawdown/8, one trade a day). Red rows are Pareto-dominated on ECAV, P90, time to first payout
and funded survival.</p>
{table(["#", "account", "ECAV ± se", "P90", "P90†", "days to 1st", "income/fees", "survival", "REF ECAV", "ECAV at +0.02 R", ""],
       rank_rows, num=(2, 3, 4, 5, 6, 7, 8, 9))}
<p>The cause of the dominated block is a <strong>retained payout buffer</strong> (Apex safety net,
MFFU/ETF drawdown + $100): the funded account must earn about 4–5% before the first dollar is
payable. That is a second evaluation. At +0.02 R the order turns over to FTMO 2-Step first
({usd(rk2['ftmo_2step_100k']['ecav']['ecav'])}), because an uncapped 100K static account pays for drift and capped futures claims do not.</p>

<h2>Edge against the levers</h2>
<figure>{edge_chart(lev['rows'])}<figcaption>ECAV of one FN Rapid 50K programme against the edge
scenario (N = 10,000 per point).</figcaption></figure>
{table(["lever, vs the optimal policy at zero edge", "Δ ECAV", "Δ P90", "P(net loss)"], lever_rows, num=(1, 2, 3))}

<h2>Stacking</h2>
<p>Stacking scales ECAV about linearly and leaves income per fee dollar unchanged. Correlation between
the accounts' trades decides the probability and the downside, not the mean. Copying one stream
across accounts (ρ 1) adds no probability of a payout.</p>
{table(["programme (zero edge)", "ECAV", "P90", "P(net loss)", "income/fees", "failure corr."], stack_rows, num=(1, 2, 3, 4, 5))}

<h2>The barrier, in one paragraph</h2>
<p>At zero edge the probability of passing is set by the geometry, not the profile. It is ≈ 0.40 on a
static 4%/6% barrier and ≈ 0.25 under any trailing floor, flat in win rate and risk until time runs out.
Edge rotates the surface toward higher win rates and more trades before the barrier: at +0.05 R the best
static cell is w 0.8 at k 4–6, P(pass) 0.75. Consistency rules punish lumpy, positive-skew days.
Hard daily limits punish frequency: four trades a day under a 2% hard limit cut P(first payout) from
0.30 to 0.11. The holding period matters only through the rules.</p>

<h2>The registry</h2>
<p>Every number above is conditional on this table. Most futures fields are aggregator-grade or
assumed; the official firm pages for Apex and Elite Trader Funding returned HTTP 403, and Tradeify
served placeholders. Verifying the registry (P906) is the next milestone because the order of the top seven
rests on fields graded below OFFICIAL.</p>
{table(["account", "fee", "target", "funded DD", "funded consistency", "split", "weakest grade"], reg_rows)}

<h2>What comes next</h2>
<ol>
<li><strong>P906</strong> registry verification from primary sources.</li>
<li><strong>P907</strong> conduct-clause audit of the sprint policy (is risk = drawdown/3 admissible?).</li>
<li><strong>P908</strong> friction ledger at the target profile. The kill line is ≥ 0.035 R per trade.</li>
<li><strong>P909</strong> the H1 fresh pre-registration from P904.</li>
<li><strong>P910</strong> a live micro-pilot on two firms.</li>
<li><strong>P911</strong> stack design, only after measured per-slot ECAV &gt; 0.</li>
</ol>
<p class="dim">Code: <code>apps/core/scripts/research/p905/</code>. Evidence: <code>docs/evidence/p905/</code>.
Synthetic Bernoulli streams; no volatility clustering; intraday trails on closed equity (flatters
Apex, ETF and MFFU, which are dominated anyway).</p>
</div></body></html>"""
    (OUT / "report.html").write_text(style() + body)
    print("wrote report.html", len(style() + body))


if __name__ == "__main__":
    main()
