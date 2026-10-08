# ruff: noqa: RUF001
"""P906 — build docs/evidence/p906/report.html from the stage JSON, with
P904's stylesheet so the milestone reports read as one series."""

from __future__ import annotations

import json
import re

from study import OUT

NAME = {
    "ftmo_1step_100k": "FTMO 1-Step 100K", "ftmo_2step_100k": "FTMO 2-Step 100K",
    "topstep_50k_std": "Topstep 50K (Standard)",
    "topstep_50k_noact": "Topstep 50K (No-Activation)",
    "apex_50k_eod": "Apex 50K EOD", "mffu_rapid_50k": "MFFU Rapid 50K",
    "fn_flex_50k": "FundedNext Flex 50K", "fn_direct_50k": "FundedNext Direct 50K",
    "fn_rapid_50k": "FundedNext Rapid 50K (discontinued)",
}


def load(n):
    return json.loads((OUT / f"{n}.json").read_text())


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
    return re.sub(r"<title>.*?</title>", "<title>Capital Architecture Falsification</title>",
                  h, flags=re.S) + "</head>"


def fmt(v):
    return v if isinstance(v, str) else f"{v:+.3f}"


def main():
    th, lev, summ, chk = load("thresholds"), load("levers"), load("summary"), load("checks")
    base = next(r for r in lev["rows"] if r["label"] == "BASE")

    kill = []
    for key, nm in NAME.items():
        a = th["map"].get(f"{key}|ADM", {}).get("ECAV>0")
        p = th["map"].get(f"{key}|P905", {}).get("ECAV>0")
        if a is None:
            continue
        worst = min(x for x in (a, p) if not isinstance(x, str))
        cls = "ok" if worst < -0.06 else "bad"
        kill.append((cls, nm, fmt(a), fmt(p), "clears" if cls == "ok" else "fails"))

    lev_rows = []
    order = ["EDGE +0.05", "FRICTION 0.06 -> 0.02 (execution)",
             "ACCOUNTS x3 distinct streams (rho 0.5)", "ACCOUNTS x3 copy (rho 1)",
             "EDGE +0.02", "EDGE +0.01", "BUDGET x2", "CONSISTENCY removed",
             "SIZING P905 policy (with conduct risk)"]
    L = {r["label"]: r for r in lev["rows"]}
    for lab in order:
        r = L[lab]
        d = r["ecav"] - base["ecav"]
        row = [lab.replace("rho", "ρ").replace("->", "→"), usd(d),
               f"{r['p_pay90'] - base['p_pay90']:+.2f}", f"{r['p_loss']:.2f}"]
        lev_rows.append(("bad", *row) if d < 0 else row)
    acc = sorted(((NAME[r["label"].split(" ", 1)[1]], r["ecav"])
                  for r in lev["rows"] if r["label"].startswith("ACCOUNT ")),
                 key=lambda t: -t[1])
    acc = [(NAME[lev["base_key"]], base["ecav"]), *acc]

    sc_rows = []
    for sc in ("best", "base", "worst", "catastrophic"):
        v = summ[sc]
        sc_rows.append([sc, f"{v['machine']:.2f}", usd(v["best_ecav_median"]),
                        f"{v['best_p90_median']:.2f}"])

    ck = {r["label"]: r for r in chk["rows"]}
    pick = ck["FTMO 1-Step k7/k7"]

    body = f"""
<body><div class="wrap">
<p class="eyebrow">Project Aurum &middot; P906 &middot; Falsification</p>
<h1>P906 — Capital Architecture Falsification</h1>
<p class="standfirst">P905 claimed that account and risk architecture matter more than market edge, and that a
zero-edge sprint programme on FundedNext Rapid would earn $2,356 a year on $1,000 of fees. This milestone
tried to break that. <em>Most of it breaks. One part survives.</em></p>

<div class="verdict"><p class="q">Probability P905 is…</p>
<p class="a">materially correct <b>0.10</b> · partially correct <b>0.60</b> · fundamentally wrong <b>0.30</b></p>
<p class="sub">Account choice remains a real lever, worth more than +0.02 R of edge under realistic friction. The
zero-edge machine, the sprint sizing and the #1 account do not survive.</p></div>

<h2>Five breaks</h2>
<ol>
<li><strong>The #1 account cannot be bought.</strong> FundedNext: “Effective 10 July 2026, Rapid and Bolt accounts will
no longer be available for new purchases or account resets.”</li>
<li><strong>The optimal policy is named prohibited conduct.</strong> FundedNext lists “Account Flipping: Maximum-risk activity
to grow or blow accounts quickly” and “Account Rolling”. Topstep lists “Account Stacking”. FTMO lists
“overleveraging, overexposure, one-sided bets, account rolling”.</li>
<li><strong>Zero edge was frictionless.</strong> At P905’s implied 12-point MES stops, measured costs give 0.061 R per trade.
Once conduct is priced, every futures route is ECAV-negative at that friction.</li>
<li><strong>The sizing lever was measured against a straw man.</strong> Against an admissible policy, and once review risk is
priced, P905 sizing loses $145 on the best account.</li>
<li><strong>The registry flattered it.</strong> Flex funded needs five $200 days and pays 50% (ECAV −53%). FTMO prices were
euros read as dollars. Topstep’s 50K cap is $2,000, not $5,000.</li>
</ol>

<h2>Friction kill line</h2>
<p>Each figure is the net edge per trade at which 12-month programme ECAV reaches zero. Against a base friction of 0.06 R
(12-point MES stop, $1.22 commission, P833 stop exits), green clears and red fails.</p>
{table(["account", "admissible policy", "P905 policy", "at 0.06 R"], kill, num=(1, 2))}

<h2>Stress test</h2>
<p>40 sampled worlds per scenario. Each varies friction, gross edge, win rate, review severity, payout delay, bans,
fees and consistency rules. “Machine” means some deployable account has positive ECAV with no gross edge.</p>
{table(["scenario", "machine works", "best ECAV, median", "best P(pay ≤ 90d)"], sc_rows, num=(1, 2, 3))}

<h2>Levers at the base case</h2>
<p>Base: {NAME[lev['base_key']]}, admissible sizing, friction 0.06 R, base review risk, ECAV {usd(base['ecav'])}.</p>
{table(["lever", "Δ ECAV", "Δ P90", "P(net loss)"], lev_rows, num=(1, 2, 3))}
{table(["account (base case)", "programme ECAV"], [[a, usd(e)] for a, e in acc], num=(1,))}

<h2>The $1,000 answer</h2>
<div class="verdict"><p class="q">Deploy</p>
<p class="a">One <b>FTMO 1-Step 100K</b>, sized at 1.4% of balance per trade, one trade a day, wide stops, with $421 kept for one rebuy</p>
<p class="sub">ECAV {usd(pick['ecav'])} ± {pick['ecav_se']:.0f}. P(any payout in 12 months) {pick['p_pay']:.2f}. P(losing the fee)
{pick['p_loss']:.2f}. This is a small-positive lottery, not a machine. Spend the first ~$150 measuring friction (P908):
cutting friction from 0.06 to 0.02 R is worth {usd(L['FRICTION 0.06 -> 0.02 (execution)']['ecav'] - base['ecav'])},
four times this account’s ECAV.</p></div>

<p class="dim">Code: <code>apps/core/scripts/research/p906/</code>. Evidence: <code>docs/evidence/p906/</code>.
Conduct probabilities are judgement anchored to quoted clauses; no firm publishes enforcement rates.</p>
</div></body></html>"""
    (OUT / "report.html").write_text(head() + body)
    print("wrote report.html")


if __name__ == "__main__":
    main()
