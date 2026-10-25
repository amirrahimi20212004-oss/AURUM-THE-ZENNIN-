"""Read every figure this episode shows or speaks, from research evidence at
pinned commits, and write project/evidence.json.

Nothing here is typed in by hand. Each claim is read through
`aurum_video.sources.GitEvidence` (git blobs at a 40-character commit: no
file handle on research, no uncommitted result can leak in), or derived
from claims that were, with the formula recorded. The script, the scenes
and QA all read numbers from evidence.json; a figure that is not here
cannot reach the screen (QA checks this).

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check  # recompute and require identical output

Needs the research branches fetched:
    git fetch origin claude/eager-tesla-90orqs claude/aurum-research-engine-yn3nnr
"""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parents[1]
sys.path.insert(0, str(APP / "src"))

from aurum_video.sources import GitEvidence, repo_root  # noqa: E402

# Pins. eager-tesla carries P800-P912; aurum-research-engine carries AREE.
EAGER = "db00d8cc47cb192cf2f742b93d3718bfaebe4394"
AREE = "06ab549899f6432fb4a6a5fa012f9ef6913f9455"

P808 = "docs/evidence/p808/path-mechanism.json"
P911_RULES = "apps/core/scripts/research/p911/rules.py"
P911_SIM = "apps/core/scripts/research/p911/sim.py"
P911_RUN = "apps/core/scripts/research/p911/run.py"
P911_PREREG = "docs/evidence/p911/03-preregistration.md"
REPAIR = "docs/evidence/p912/repair_results.json"
BREAKEVEN = "docs/evidence/p912/breakeven_repaired.json"
COSTS = "docs/evidence/p912/cost_results.json"
TAIL = "docs/evidence/p912/tail_risk.json"
FFILL = "docs/evidence/p912/ffill_audit.json"
TAIL_DOC = "docs/evidence/p912/06-tail-risk-investigation.md"
GATE_DOC = "docs/evidence/p912/07-evidence-gate-and-next-step.md"
INVENTORY = "docs/evidence/aree/inventory.json"
H1 = "/hypotheses/H1_OPEN_DRIFT"

MINUS = "−"

# --- spoken numbers ------------------------------------------------------------------------

ONES = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
TENS = [
    "_",
    "_",
    "twenty",
    "thirty",
    "forty",
    "fifty",
    "sixty",
    "seventy",
    "eighty",
    "ninety",
]


def words(n: int) -> str:
    """Integer to words, for the narrator (0 <= n < 1,000,000)."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])
    if n < 1000:
        rest = n % 100
        return (
            ONES[n // 100] + " hundred" + ("" if rest == 0 else " and " + words(rest))
        )
    rest = n % 1000
    return words(n // 1000) + " thousand" + ("" if rest == 0 else " " + words(rest))


def say_decimal(x: float, places: int, sign: bool = False) -> str:
    s = f"{abs(x):.{places}f}"
    whole, _, frac = s.partition(".")
    out = words(int(whole)) + (
        " point " + " ".join(ONES[int(d)] for d in frac) if frac else ""
    )
    if sign:
        out = ("plus " if x > 0 else "minus " if x < 0 else "") + out
    elif x < 0:
        out = "minus " + out
    return out


def say_year(y: int) -> str:
    return f"{words(y // 100)} {words(y % 100)}" if y % 100 else words(y)


def fmt_signed(x: float, places: int, suffix: str = "") -> str:
    s = f"{x:+.{places}f}{suffix}"
    return s.replace("-", MINUS)


# --- claims --------------------------------------------------------------------------------


class Book:
    def __init__(self, eager: GitEvidence, aree: GitEvidence) -> None:
        self.ev = {"eager": eager, "aree": aree}
        self.claims: dict[str, dict[str, Any]] = {}
        self.series: dict[str, Any] = {}

    def add(
        self,
        cid: str,
        label: str,
        value: Any,
        refs: list[str],
        display: str | None = None,
        speak: str | None = None,
        unit: str = "",
        derivation: str | None = None,
        inputs: tuple[str, ...] = (),
        note: str = "",
    ) -> Any:
        if not refs and derivation is None:
            raise ValueError(f"{cid}: no source and no derivation")
        if derivation is not None and not inputs:
            raise ValueError(f"{cid}: derivation names no inputs")
        self.claims[cid] = {
            "label": label,
            "value": value,
            "display": display if display is not None else str(value),
            "speak": speak,
            "unit": unit,
            "refs": refs,
            "derivation": derivation,
            "inputs": list(inputs),
            "note": note,
        }
        return value

    def j(self, repo: str, path: str, pointer: str) -> tuple[Any, str]:
        v, ref = self.ev[repo].json_at(path, pointer)
        return v, ref.uri()

    def line(self, repo: str, path: str, needle: str) -> tuple[str, str]:
        text, ref = self.ev[repo].text_line(path, needle)
        return text, ref.uri()

    def const(self, repo: str, path: str, name: str) -> tuple[Any, str]:
        v, ref = self.ev[repo].python_constant(path, name)
        return v, ref.uri()


def build() -> dict[str, Any]:
    repo = repo_root(ROOT)
    b = Book(
        GitEvidence(repo, "AURUM-THE-ZENNIN-", EAGER),
        GitEvidence(repo, "AURUM-THE-ZENNIN-", AREE),
    )

    # ---- the research log (AREE inventory, 27 rows verified at pinned commits) ----
    rows, ref = b.j("aree", INVENTORY, "/rows")
    b.add(
        "log_families",
        "strategy families in Aurum's research log",
        len(rows),
        [ref],
        display=str(len(rows)),
        speak=words(len(rows)),
        derivation="len(rows)",
        inputs=("inventory_rows",),
    )
    b.series["inventory_rows"] = [
        {
            "id": r["id"],
            "name": r["name"],
            "status": r["status"],
            "warrants_more": r["warrants_more"],
        }
        for r in rows
    ]
    s14 = next(r for r in rows if r["id"] == "AUR-S14")
    i14 = rows.index(s14)
    _, ref14 = b.j("aree", INVENTORY, f"/rows/{i14}/warrants_more")
    b.add(
        "open_lead",
        "the one inventory row marked as the open intraday lead",
        s14["warrants_more"],
        [ref14],
        display="STILL OPEN",
    )
    b.add(
        "open_lead_status",
        "status of OPEN_DRIFT (AUR-S14)",
        s14["status"],
        [ref14.replace("warrants_more", "status")],
        display=s14["status"],
    )

    # ---- the rule (P911 rules.py, frozen defaults; P911 preregistration) ----
    sig, ref_sig = b.line(
        "eager", P911_RULES, "def open_drift(s, w=5, stop_mult=0.5, anchor=0):"
    )
    w = int(re.search(r"w=(\d+)", sig).group(1))  # type: ignore[union-attr]
    stop_mult = float(re.search(r"stop_mult=([\d.]+)", sig).group(1))  # type: ignore[union-attr]
    b.add(
        "rule_window_min",
        "signal window, minutes from the open",
        w,
        [ref_sig],
        display=str(w),
        speak=words(w),
    )
    b.add(
        "rule_stop_mult",
        "stop distance as a multiple of D20",
        stop_mult,
        [ref_sig],
        display=f"{stop_mult:g} × D20",
        speak="half" if stop_mult == 0.5 else say_decimal(stop_mult, 2),
    )
    lookback, ref = b.const("eager", P911_RULES, "LOOKBACK")
    b.add(
        "rule_lookback",
        "sessions in D20, the average daily range",
        lookback,
        [ref],
        display=str(lookback),
        speak=words(lookback),
    )
    _, ref_open = b.line(
        "eager",
        P911_RULES,
        "Bar indices are minutes from the exchange open (US 09:30 ET",
    )
    _, ref_len = b.line("eager", P911_PREREG, "US sessions: 390 minutes from 09:30 ET.")
    _, ref_exit = b.line("eager", P911_RULES, "return len(s) - 5")
    open_min = 9 * 60 + 30
    entry = open_min + w
    close = open_min + 390
    exit_ = close - 5
    b.add(
        "rule_open",
        "US session open, ET",
        "09:30",
        [ref_open],
        display="09:30",
        speak="nine thirty",
    )
    b.add(
        "rule_entry_time",
        "entry: market order at the open of bar w",
        f"{entry // 60:02d}:{entry % 60:02d}",
        [ref_sig, ref_open],
        display=f"{entry // 60:02d}:{entry % 60:02d}",
        speak="nine thirty-five",
        derivation="09:30 + w minutes",
        inputs=("rule_open", "rule_window_min"),
    )
    b.add(
        "rule_exit_time",
        "time exit: open of bar len-5",
        f"{exit_ // 60:02d}:{exit_ % 60:02d}",
        [ref_len, ref_exit],
        display=f"{exit_ // 60:02d}:{exit_ % 60:02d}",
        speak="three fifty-five",
        derivation="09:30 + 390 min - 5 min",
        inputs=("rule_open",),
    )
    b.add(
        "rule_exit_12h",
        "time exit, 12-hour clock",
        f"{exit_ // 60 - 12}:{exit_ % 60:02d}",
        [ref_len, ref_exit],
        display=f"{exit_ // 60 - 12}:{exit_ % 60:02d}",
        derivation="rule_exit_time - 12 h",
        inputs=("rule_exit_time",),
    )
    b.add(
        "rule_entry_12h",
        "entry, 12-hour clock",
        f"{entry // 60}:{entry % 60:02d}",
        [ref_sig, ref_open],
        display=f"{entry // 60}:{entry % 60:02d}",
        derivation="rule_entry_time",
        inputs=("rule_entry_time",),
    )
    _, ref = b.line(
        "eager",
        P911_PREREG,
        "**Primary universe:** US500 (SPXUSD) and US100 (NSXUSD), pooled.",
    )
    b.add(
        "universe",
        "instruments, pooled",
        "US500 · US100",
        [ref],
        display="US500 · US100",
    )

    # ---- P808: the drift that motivated it ----
    n, ref = b.j("eager", P808, "/persistence/signal_direction_at_close/n")
    b.add("p808_sessions", "P808 sessions", n, [ref], display=f"{n:,}", speak=words(n))
    m, ref = b.j("eager", P808, "/persistence/signal_direction_at_close/mean")
    b.add(
        "p808_close_bp",
        "P808 mean drift to the close, opening direction",
        m,
        [ref],
        display=fmt_signed(m, 1),
        speak=say_decimal(m, 1, sign=True),
        unit="bp",
    )
    t, ref = b.j("eager", P808, "/persistence/signal_direction_at_close/t")
    b.add("p808_t", "P808 t at the close", t, [ref], display=f"{t:.2f}")
    win, ref = b.j("eager", P808, "/window")
    b.add(
        "p808_years",
        "P808 window",
        f"{win[0][:4]}–{win[1][:4]}",
        [ref],
        display=f"{win[0][:4]}–{win[1][:4]}",
    )
    _, ref_q = b.line("eager", P911_PREREG, "QQQ panel covering 2008–2026")
    b.add("p808_instrument", "P808 instrument", "QQQ", [ref_q], display="QQQ")
    prof, ref = b.j("eager", P808, "/persistence/profile")
    b.series["p808_profile"] = {
        "ref": ref,
        "rows": [
            {
                "time": r["time"],
                "bar": r["bar"],
                "mean": r["mean"],
                "ci95": r["ci95"],
                "t": r["t"],
                "survives": r["survives"],
            }
            for r in prof
        ],
    }
    b.add("p808_horizons", "P808 horizons", len(prof), [ref], display=str(len(prof)))
    _, ref_ci = b.j("eager", P808, "/persistence/profile/0/ci95")
    b.add(
        "p808_ci",
        "confidence level of P808's intervals (the field is ci95)",
        95,
        [ref_ci],
        display="95%",
    )
    b.add(
        "p808_survive",
        "P808 horizons surviving Bonferroni",
        sum(r["survives"] for r in prof),
        [ref],
        display=str(sum(r["survives"] for r in prof)),
        derivation="count(survives)",
        inputs=("p808_horizons",),
    )

    # ---- costs (P911 sim.py scenarios: ASSUMED, between two other feeds' measurements) ----
    _, ref_o = b.line("eager", P911_SIM, '"optimistic": Cost("optimistic", 0.3, 0.0),')
    _, ref_b = b.line("eager", P911_SIM, '"base": Cost("base", 1.0, 0.5),')
    _, ref_c = b.line(
        "eager", P911_SIM, '"conservative": Cost("conservative", float("nan"), 1.0),'
    )
    cons, ref_cc = b.const("eager", P911_SIM, "COST_CONS_BP")
    b.add("cost_opt_rt", "optimistic round trip, bp", 0.3, [ref_o], display="0.3")
    b.add("cost_base_rt", "base round trip, bp", 1.0, [ref_b], display="1.0")
    b.add("cost_base_stop", "base stop slippage, bp", 0.5, [ref_b], display="0.5")
    b.add(
        "cost_cons_stop", "conservative stop slippage, bp", 1.0, [ref_c], display="1.0"
    )
    b.add(
        "cost_cons_us500",
        "conservative round trip US500, bp",
        cons["US500"],
        [ref_cc],
        display=f"{cons['US500']:.1f}",
    )
    b.add(
        "cost_cons_us100",
        "conservative round trip US100, bp",
        cons["US100"],
        [ref_cc],
        display=f"{cons['US100']:.1f}",
    )

    # ---- P912 repaired results: H1 under P911's frozen rule, sessions with any filled minute dropped ----
    def r3(cid: str, label: str, pointer: str, places: int = 3) -> float:
        v, ref = b.j("eager", REPAIR, H1 + pointer)
        b.add(
            cid,
            label,
            v,
            [ref],
            display=fmt_signed(v, places, "R"),
            speak=say_decimal(v, places, sign=False) + " R",
            unit="R per trade",
        )
        return v

    def tt(cid: str, label: str, pointer: str) -> float:
        v, ref = b.j("eager", REPAIR, H1 + pointer)
        b.add(cid, label, v, [ref], display=f"{v:.2f}")
        return v

    r3("dv_gross", "disc+val 2015-22, gross", "/disc_val/gross/mean")
    r3("dv_opt", "disc+val, optimistic costs", "/disc_val/optimistic/mean")
    r3("dv_base", "disc+val, base costs", "/disc_val/base/mean")
    r3("dv_cons", "disc+val, conservative costs", "/disc_val/conservative/mean")
    tt("dv_gross_t", "disc+val gross t (date-clustered)", "/disc_val/gross/t")
    tt("dv_base_t", "disc+val base t (date-clustered)", "/disc_val/base/t")
    tt("dv_cons_t", "disc+val conservative t", "/disc_val/conservative/t")
    nd, ref = b.j("eager", REPAIR, H1 + "/disc_val/base/n")
    b.add("dv_n", "disc+val trades", nd, [ref], display=f"{nd:,}")
    r3("disc_base", "discovery 2015-19, base", "/discovery/base/mean")
    r3("val_base", "validation 2020-22, base", "/validation/base/mean")
    r3("ho_base", "holdout 2023-26, base", "/holdout/base/mean")
    r3("ho_gross", "holdout, gross", "/holdout/gross/mean")
    tt("ho_base_t", "holdout base t", "/holdout/base/t")
    nh, ref = b.j("eager", REPAIR, H1 + "/holdout/base/n")
    b.add("ho_n", "holdout trades", nh, [ref], display=f"{nh:,}")
    b.add(
        "n_trades",
        "repaired trades, all periods",
        nd + nh,
        [],
        display=f"{nd + nh:,}",
        derivation="dv_n + ho_n",
        inputs=("dv_n", "ho_n"),
    )
    hd, ref = b.j("eager", REPAIR, "/holm/discovery/H1_OPEN_DRIFT")
    b.add("holm_disc", "Holm-adjusted p, discovery", hd, [ref], display=f"{hd:.2f}")
    hv, ref = b.j("eager", REPAIR, "/holm/validation/H1_OPEN_DRIFT")
    b.add("holm_val", "Holm-adjusted p, validation", hv, [ref], display=f"{hv:.2f}")
    b.add(
        "alpha",
        "preregistered alpha (one-sided)",
        0.05,
        [
            b.line(
                "eager",
                P911_PREREG,
                "separately in discovery and in validation, at α = 0.05 one-sided.",
            )[1]
        ],
        display="0.05",
    )

    rp, ref = b.j("eager", REPAIR, H1 + "/random_direction/p")
    draws, ref_d = b.const("eager", P911_RUN, "RAND_DRAWS")
    ge = round(rp * (draws + 1)) - 1
    b.add(
        "rand_draws",
        "random-direction draws",
        draws,
        [ref_d],
        display=f"{draws:,}",
        speak=words(draws),
    )
    b.add("rand_p", "random-direction p", rp, [ref], display=f"{rp:.3f}")
    b.add(
        "rand_ge",
        "random draws at least as good as the real directions",
        ge,
        [ref, ref_d],
        display=str(ge),
        speak=words(ge),
        derivation="p = (ge + 1) / (draws + 1)",
        inputs=("rand_p", "rand_draws"),
    )
    for k in ("obs", "null_mean", "null_p95"):
        v, ref = b.j("eager", REPAIR, H1 + f"/random_direction/{k}")
        b.add(
            f"rand_{k}",
            f"random-direction {k}",
            v,
            [ref],
            display=fmt_signed(v, 3, "R"),
        )

    ex, ref = b.j("eager", REPAIR, H1 + "/disc_val/describe_base/mean_ex_top1pct")
    b.add(
        "ex_top1",
        "disc+val mean without the top 1% of trades",
        ex,
        [ref],
        display=fmt_signed(ex, 4, "R"),
        speak=say_decimal(ex, 4) + " R",
        unit="R per trade",
        note="-0.0025 at four places; P912 06 rounds it to -0.003",
    )
    b.add(
        "top1_n",
        "trades in the top 1%",
        nd // 100,
        [],
        display=str(nd // 100),
        speak=words(nd // 100),
        derivation="n // 100 (stats.describe)",
        inputs=("dv_n",),
    )
    b.add("top1_pct", "top share removed", 1, [ref], display="1%", speak="one percent")

    years, ref = b.j("eager", REPAIR, H1 + "/by_year_base")
    b.series["by_year_base"] = {"ref": ref, "rows": years}
    dv_years = [y for y in years if int(y) <= 2022]
    total = sum(years[y]["mean"] * years[y]["n"] for y in dv_years)
    share = years["2018"]["mean"] * years["2018"]["n"] / total
    b.add(
        "share_2018",
        "2018's share of the disc+val summed R",
        share,
        [ref],
        display=f"{share * 100:.0f}%",
        derivation="mean_2018 * n_2018 / sum(mean_y * n_y), 2015-2022",
        inputs=("dv_base",),
    )

    # ---- costs, feasibility ----
    be, ref = b.j("eager", BREAKEVEN, "/disc_val/breakeven_rt_bp_with_half_stop_slip")
    b.add(
        "breakeven_bp",
        "break-even round trip (stop slippage = half), bp",
        be,
        [ref],
        display=f"{be:.2f}",
        speak=say_decimal(be, 1),
    )
    b.add(
        "breakeven_bp1",
        "break-even, one decimal",
        round(be, 1),
        [ref],
        display=f"{be:.1f}",
        speak=say_decimal(be, 1),
        derivation="round(breakeven_bp, 1)",
        inputs=("breakeven_bp",),
    )
    rec, ref = b.j("eager", COSTS, "/recorded")
    b.add(
        "ftmo_sessions",
        "FTMO opening-cost sessions recorded",
        rec,
        [ref],
        display=str(rec),
    )
    dec, ref = b.j("eager", COSTS, "/decision")
    b.add("ftmo_decision", "cost experiment decision", dec, [ref], display=dec)
    sens, ref = b.j("eager", TAIL, "/extra_stop_slippage_sensitivity")
    b.series["stop_slip_sensitivity"] = {"ref": ref, "rows": sens}
    mdd, ref = b.j("eager", TAIL, "/repaired_disc_val/max_drawdown_R_daily_path")
    b.add(
        "max_dd", "max drawdown, disc+val daily path", mdd, [ref], display=f"{mdd:.1f}R"
    )
    ss, ref = b.j("eager", TAIL, "/repaired_disc_val/stop_exit_share")
    b.add("stop_share", "stop exits, disc+val", ss, [ref], display=f"{ss * 100:.0f}%")

    _, ref = b.line(
        "eager",
        GATE_DOC,
        "| +0.046 R (repaired estimate, likely inflated by selection) | ≈ 3,800 | ≈ 15 |",
    )
    b.add(
        "years_needed",
        "years of data for 80% power at the repaired estimate",
        15,
        [ref],
        display="15",
        speak="fifteen",
        note="P912: the repaired estimate is 'likely inflated by selection'",
    )
    b.add("dates_needed", "trading dates for 80% power", 3800, [ref], display="3,800")

    # ---- the data defect (P911's worst trade, traced in P912) ----
    wt, ref = b.j("eager", FFILL, "/disc_val/worst_10/0")
    b.add(
        "defect_r",
        "P911's worst trade, base R",
        wt["r_base"],
        [ref],
        display=fmt_signed(wt["r_base"], 2, "R"),
        speak=say_decimal(wt["r_base"], 2) + " R",
    )
    b.add(
        "defect_minutes",
        "forward-filled minutes in that session's path",
        wt["ffill_minutes"],
        [ref],
        display=str(wt["ffill_minutes"]),
        speak=words(wt["ffill_minutes"]),
    )
    b.add("defect_date", "date", wt["date"], [ref], display=wt["date"])
    b.add("defect_inst", "instrument", wt["inst"], [ref], display=wt["inst"])
    bars = {}
    for key, needle in (
        ("bar0", "| 0 (09:30) | 1857.50"),
        ("bar1_4", "| 1–4 (09:31–09:34) |"),
        ("filled", "| **5–10 (09:35–09:40)** |"),
        ("bar11", "| 11 (09:41) |"),
    ):
        txt, ref = b.line("eager", TAIL_DOC, needle)
        nums = [float(x) for x in re.findall(r"\d{4}\.\d{2}", txt)]
        bars[key] = {"prices": nums, "ref": ref, "row": txt}
    b.series["defect_bars"] = bars
    risk_line, ref = b.line("eager", TAIL_DOC, "stop distance 0.5 × D20 =")
    b.add(
        "defect_risk",
        "stop distance that day, points",
        float(re.search(r"= ([\d.]+) points", risk_line).group(1)),
        [ref],  # type: ignore[union-attr]
        display=re.search(r"= ([\d.]+) points", risk_line).group(1),
    )  # type: ignore[union-attr]

    # ---- the preregistered periods (P911 03 section 2) ----
    for cid, needle in (
        ("disc_years", "| discovery | 2015-01-01 to 2019-12-31 |"),
        ("val_years", "| validation | 2020-01-01 to 2022-12-31 |"),
        ("ho_years", "| holdout | 2023-01-01 to 2026-09-30 |"),
    ):
        txt, ref = b.line("eager", P911_PREREG, needle)
        y0, y1 = re.findall(r"(\d{4})-\d{2}-\d{2}", txt)
        b.add(
            cid,
            f"{cid.split('_')[0]} period",
            f"{y0}–{y1}",
            [ref],
            display=f"{y0}–{y1}",
        )
    nds, ref = b.j("eager", TAIL, "/repaired_disc_val/n_dates")
    b.add(
        "dv_dates",
        "trading dates, 2015-2022 (repaired)",
        nds,
        [ref],
        display=f"{nds:,}",
    )
    nda, ref = b.j("eager", TAIL, "/repaired_all/n_dates")
    b.add(
        "all_dates",
        "trading dates, all periods (repaired)",
        nda,
        [ref],
        display=f"{nda:,}",
    )

    # ---- the trades: every repaired trade, for the equity curve and the distributions ----
    dv, ref_dv = b.j("eager", REPAIR, H1 + "/trades_dv")
    ho, ref_ho = b.j("eager", REPAIR, H1 + "/trades_holdout")
    keep = (
        "date",
        "inst",
        "d",
        "r_gross",
        "r_base",
        "r_conservative",
        "reason",
        "bars",
    )
    b.series["trades_dv"] = {
        "ref": ref_dv,
        "rows": [{k: t[k] for k in keep} for t in dv],
    }
    b.series["trades_holdout"] = {
        "ref": ref_ho,
        "rows": [{k: t[k] for k in keep} for t in ho],
    }

    # the random-direction null, recomputed exactly as p911/run.py random_direction_p does
    pairs = [
        (t["r_base"], t["r_flip_base"]) for t in dv if t["r_flip_base"] is not None
    ]
    rng = random.Random(911)
    null = []
    for _ in range(draws):
        null.append(sum(a if rng.random() < 0.5 else c for a, c in pairs) / len(pairs))
    obs = sum(t["r_base"] for t in dv) / len(dv)
    ge_re = sum(m >= obs for m in null)
    if ge_re != ge:
        raise SystemExit(
            f"random-direction null does not reproduce: {ge_re} vs committed {ge}"
        )
    b.series["random_null"] = {
        "ref": ref_dv,
        "method": "p911/run.py random_direction_p, seed 911, trades in committed order",
        "draws": null,
        "observed": obs,
        "reproduces_committed_p": True,
    }

    first = int(min(t["date"] for t in dv)[:4])
    b.add(
        "first_year",
        "first year traded",
        first,
        [ref_dv],
        display=str(first),
        speak=say_year(first),
    )
    b.add(
        "dv_last_year",
        "last pre-holdout year",
        int(max(t["date"] for t in dv)[:4]),
        [ref_dv],
        display=max(t["date"] for t in dv)[:4],
        speak=say_year(int(max(t["date"] for t in dv)[:4])),
    )
    b.add(
        "ho_first_year",
        "first holdout year",
        int(min(t["date"] for t in ho)[:4]),
        [ref_ho],
        display=min(t["date"] for t in ho)[:4],
        speak=say_year(int(min(t["date"] for t in ho)[:4])),
    )
    b.add(
        "ho_last_year",
        "last holdout year",
        int(max(t["date"] for t in ho)[:4]),
        [ref_ho],
        display=max(t["date"] for t in ho)[:4],
        speak=say_year(int(max(t["date"] for t in ho)[:4])),
    )

    plain_language(b)
    return {
        "pins": {
            "eager": {"branch": "claude/eager-tesla-90orqs", "commit": EAGER},
            "aree": {"branch": "claude/aurum-research-engine-yn3nnr", "commit": AREE},
        },
        "claims": b.claims,
        "series": b.series,
    }


def say_usd(v: float) -> str:
    dollars, cents = divmod(round(abs(v) * 100), 100)
    out = f"{words(dollars)} dollars" + (f" {words(cents)}" if cents else "")
    return ("minus " if v < 0 else "") + out


def fmt_usd(v: float) -> str:
    """$69, $46; below $10 to the cent ($2.50); a loss carries a minus sign."""
    s = f"${abs(v):,.0f}" if abs(v) >= 10 else f"${abs(v):.2f}"
    return (MINUS if v < 0 else "") + s


def plain_language(b: Book) -> None:
    """The same results in units a viewer already knows. Each is a unit
    conversion of a claim above, recorded as a derivation, never a new figure.

    R is the amount a trade risks: the loss if the stop is hit (P911 sim.py).
    The video gives that risk a size, $1,000, so a result in R reads as dollars
    on a $1,000 trade: +0.046R is $46. Any stake scales the same way.

    A basis point of $100 is one cent, so a move or a cost in basis points
    reads as cents per $100 traded: 3.29 bp is 3.3 cents per $100.
    """
    _, ref = b.line(
        "eager", P911_SIM, "R = initial monetary risk = |entry fill - stop| in price units."
    )
    stake = 1000
    b.add(
        "stake_usd",
        "illustrative risk per trade: 1R, the loss at the stop, as $1,000",
        stake,
        [ref],
        display=f"${stake:,}",
        speak="a thousand dollars",
        unit="dollars at risk per trade",
        note="a presentation unit chosen for the video, not a recommendation; results scale with it",
    )
    for cid, src in (
        ("usd_gross", "dv_gross"),
        ("usd_opt", "dv_opt"),
        ("usd_base", "dv_base"),
        ("usd_cons", "dv_cons"),
        ("usd_disc", "disc_base"),
        ("usd_val", "val_base"),
        ("usd_ho", "ho_base"),
        ("usd_ex_top1", "ex_top1"),
    ):
        v = b.claims[src]["value"] * stake
        b.add(
            cid,
            f"{b.claims[src]['label']}, per trade risking $1,000",
            v,
            [],
            display=fmt_usd(v),
            speak=say_usd(round(v) if abs(v) >= 10 else v),
            unit="dollars per trade, $1,000 risked",
            derivation=f"{src} × stake_usd",
            inputs=(src, "stake_usd"),
        )
    b.add(
        "usd_100",
        "the $100 that cents are quoted against",
        100,
        [],
        display="$100",
        speak="a hundred dollars",
        derivation="unit: a basis point is 1/100 of a percent, so 1 bp of $100 is 1 cent",
        inputs=("p808_close_bp", "breakeven_bp"),
    )
    bp = b.claims["p808_close_bp"]["value"]
    b.add(
        "drift_cents",
        "P808 mean move by the close, in cents per $100",
        bp,
        [],
        display=f"{round(bp)}¢",
        speak=f"{words(round(bp))} cents",
        unit="cents per $100",
        derivation="p808_close_bp, since 1 bp of $100 is 1 cent; rounded to a cent",
        inputs=("p808_close_bp",),
    )
    be = b.claims["breakeven_bp"]["value"]
    b.add(
        "be_cents",
        "break-even round-trip cost, in cents per $100 traded",
        round(be, 1),
        [],
        display=f"{be:.1f}¢",
        speak=say_decimal(be, 1) + " cents",
        unit="cents per $100",
        derivation="breakeven_bp, since 1 bp of $100 is 1 cent",
        inputs=("breakeven_bp",),
    )
    b.add(
        "rule_open_12h",
        "opening time, 12-hour clock",
        b.claims["rule_open"]["value"].lstrip("0"),
        [],
        display=b.claims["rule_open"]["value"].lstrip("0"),
        speak=b.claims["rule_open"]["speak"],
        derivation="rule_open without the leading zero",
        inputs=("rule_open",),
    )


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
        print(f"  {k:18s} {v['display']!s:22s} {v['label']}")


if __name__ == "__main__":
    main()
