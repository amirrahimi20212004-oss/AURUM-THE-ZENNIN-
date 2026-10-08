# ruff: noqa: RUF001
"""P909 — build docs/evidence/p909/report.html from derived.json, with
P904's stylesheet."""

from __future__ import annotations

import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p909"
NAME = {
    "ftmo_1step_100k": "FTMO 1-Step 100K", "ftmo_2step_100k": "FTMO 2-Step 100K",
    "topstep_50k_std": "Topstep 50K", "topstep_50k_noact": "Topstep 50K (no activation)",
    "apex_50k_eod": "Apex 50K EOD", "mffu_rapid_50k": "MFFU Rapid 50K",
    "fn_flex_50k": "FundedNext Flex 50K", "fn_direct_50k": "FundedNext Direct (instant)",
    "tradeify_lightning_50k": "Tradeify Lightning (instant)",
}


def usd(x):
    return f"−${-x:,.0f}" if x < 0 else f"+${x:,.0f}"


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
    return re.sub(r"<title>.*?</title>", "<title>Capital Acquisition Reality Check</title>",
                  h, flags=re.S) + "</head>"


def main():
    d = json.loads((OUT / "derived.json").read_text())
    base = d["worlds"]["base friction 0.06 R"]
    free = d["worlds"]["frictionless"]
    rows = []
    for k, p in sorted(base["no edge"]["programme"].items(), key=lambda t: -t[1]["ecav"]):
        f = free["no edge"]["programme"][k]
        cls = "ok" if p["ecav"] > 0 else "bad"
        rows.append((cls, NAME[k], usd(p["ecav"]), f"{p['p_pay']:.2f}", f"{p['p_repeat']:.2f}",
                     usd(base["no edge"]["single_account_EV"][k]), usd(f["ecav"]), f"{f['p_pay']:.2f}"))
    inc = base["edge_increments_on_best_account"]
    lev = [["better account (best vs median)", usd(base["no edge"]["geometry_best_minus_median"])],
           ["+0.01 R edge", usd(inc["+0.01R"])], ["+0.02 R edge", usd(inc["+0.02R"])],
           ["+0.05 R edge", usd(inc["+0.05R"])],
           ("key", "remove 0.06 R friction (execution)",
            usd(free["no edge"]["programme"]["ftmo_1step_100k"]["ecav"]
                - base["no edge"]["programme"]["ftmo_1step_100k"]["ecav"]))]
    routes = [
        ("key", "1", "Earned or granted seed capital (non-trading)", "0.6–0.85*", "high", "positive, non-random"),
        ["2", "Geometry: one FTMO 1-Step, admissible sizing", "0.15", "0.08", "+$134 per ~$580"],
        ["3", "Discover edge (pre-registered)", "0.03–0.05", "0.02", "0 of ~10 validated so far"],
        ["4", "Replicate trend (FTMO Swing)", "0.02–0.04", "0.015", "gated on FTMO swaps"],
        ("bad", "5", "Multi-account (Topstep × 3)", "~0.97", "0.35 / account", "−$318 per account"),
        ("bad", "6", "Instant-funded (FN Direct, Lightning)", "0.16–0.24", "≤ 0.02", "−$297 to −$425"),
    ]
    body = f"""
<body><div class="wrap">
<p class="eyebrow">Project Aurum &middot; P909 &middot; Reality check</p>
<h1>P909 — Capital Acquisition Reality Check</h1>
<p class="standfirst">What has actually produced prop-firm payouts, and what is the fastest, safest, cheapest path from
£0 to research capital? <em>Mostly variance funded by other traders’ fees, and, without edge, not a trading route.</em></p>

<div class="verdict"><p class="q">The critical question</p>
<p class="a">If Aurum never finds a validated edge, the highest-probability path to capital is <b>seed money earned outside
trading</b>, spent first on a £0 cost measurement and then on at most one positive-EV prop ticket.</p>
<p class="sub">FPFX (300,000+ accounts): 14% pass, 7% of traders are ever paid, and the average payout is 4% of account size.
MyForexFunds (CFTC complaint): ~$310M of fees against $137M paid. Under realistic costs, only FTMO 1-Step is positive at
zero edge: +$134 a year, with a 15% chance of any payout.</p></div>

<h2>Edge versus geometry versus execution (base cost world)</h2>
{table(["lever", "Δ programme ECAV per $1,000 of fees"], lev, num=(1,))}

<h2>The registry at zero edge</h2>
<p>“Most likely to pay” and “most value” are different accounts. Topstep pays someone 71% of the time and still loses
money on average. Instant-funded accounts dominate nothing. Single purchases lose little; rebuying is what loses money.</p>
{table(["account", "ECAV (base)", "P(pay, 12 months)", "P(≥ 3 payouts)", "single ticket EV", "ECAV (frictionless)", "P(pay, frictionless)"], rows, num=(1, 2, 3, 4, 5, 6))}

<h2>Routes from £0, ranked</h2>
{table(["#", "route", "P(first payout or £, 12 months)", "P(repeatable)", "EV"], routes, num=(2, 3))}
<p class="dim">* Judgement about a non-trading activity; it depends on the person.</p>

<h2>Recommended P910</h2>
<p><strong>FTMO free-trial cost and execution ledger (£0, ~4 weeks).</strong> Read the real swaps, spreads and commissions for
~25 symbols, and measure realised friction in R per trade for the admissible FTMO 1-Step policy on the trial.</p>
<ul>
<li>friction ≤ 0.03 R → fund one FTMO 1-Step ticket (and trend replication if swap markups are ≤ 0.5% a year);</li>
<li>friction above 0.06 R → no prop purchase.</li>
</ul>
<p class="dim">Code: <code>apps/core/scripts/research/p909/</code>. Evidence: <code>docs/evidence/p909/</code>.</p>
</div></body></html>"""
    (OUT / "report.html").write_text(head() + body)
    print("wrote report.html")


if __name__ == "__main__":
    main()
