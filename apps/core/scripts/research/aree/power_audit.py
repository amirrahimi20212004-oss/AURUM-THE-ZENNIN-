"""AREE power audit: does any adequacy number AREE reports get easier as
assumed cost rises?

    python3 power_audit.py     # reads the committed S01 ledger only

Context: PEI-Q1 reported (2026-10-22) a suspected defect in a research-
intake power rule ("P910-X"): higher execution costs can make an otherwise
underpowered design look acceptable. That rule is not in any ref AREE can
see, so it is NOT inspected or reproduced here. This script audits AREE's
own designs for the same class of failure, using committed data only (no
network, no vendor prices).

Invariant tested: for a fixed design (same trades, same dependence
structure), every quantity AREE uses to call a design "adequate" must be
weakly monotone in the conservative direction as cost rises:
  * the net effect to be confirmed falls,
  * the sample needed to confirm it rises (or becomes unattainable),
  * the MDE in R does not change (cost shifts the mean, not the spread).
A target effect that is DEFINED by cost (e.g. "detect break-even") would
violate this. AREE's targets are fixed in R (+0.02 R) or in gross terms.
"""

from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path

import stats

EV = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "aree"
LEDGER = EV / "pilot_s01_opportunity_ledger.csv.gz"
COSTS = ("gross", "optimistic", "base", "conservative")
MEE = 0.02  # fixed minimum economically meaningful effect, R (P907/P911)


def audit(rows: list[dict[str, str]]) -> dict[str, dict[str, dict[str, float | None]]]:
    out: dict[str, dict[str, dict[str, float | None]]] = {}
    for part in ("explore", "check"):
        sub = [r for r in rows if r["part"] == part]
        dates = [r["date"] for r in sub]
        per_year = len(sub) / len({d[:4] for d in dates})
        out[part] = {}
        for c in COSTS:
            cl = stats.clustered([float(r[f"r_{c}"]) for r in sub], dates)
            mean, se, n = float(cl["mean"]), float(cl["se"]), int(cl["n"])  # type: ignore[arg-type]
            sd = se * n**0.5
            mde = stats.mde(se)
            need = None if mean <= 0 else (stats.mde(1.0) * sd / mean) ** 2
            need_mee = (stats.mde(1.0) * sd / MEE) ** 2
            out[part][c] = {
                "mean_R": mean,
                "se_R": se,
                "mde_R": mde,
                "trades_to_confirm_observed": need,
                "years_to_confirm_observed": None if need is None else need / per_year,
                "trades_to_detect_mee_0.02R": need_mee,
                "powered_for_observed": None if need is None else float(n >= need),
            }
    return out


def violations(res: dict[str, dict[str, dict[str, float | None]]]) -> list[str]:
    bad = []
    for part, by in res.items():
        prev = None
        for c in COSTS:
            cur = by[c]
            if prev is not None:
                if float(cur["mean_R"]) > float(prev["mean_R"]) + 1e-12:  # type: ignore[arg-type]
                    bad.append(f"{part} {c}: net effect rose with cost")
                pn, cn = (
                    prev["trades_to_confirm_observed"],
                    cur["trades_to_confirm_observed"],
                )
                if pn is not None and cn is not None and cn < pn - 1e-9:
                    bad.append(f"{part} {c}: required sample fell with cost")
                if pn is None and cn is not None:
                    bad.append(f"{part} {c}: became confirmable only at higher cost")
                if (prev["powered_for_observed"] or 0) < (
                    cur["powered_for_observed"] or 0
                ):
                    bad.append(f"{part} {c}: became 'powered' at higher cost")
            prev = cur
    return bad


def load() -> list[dict[str, str]]:
    with gzip.open(LEDGER, "rt") as fh:
        return list(csv.DictReader(fh))


if __name__ == "__main__":
    res = audit(load())
    v = violations(res)
    (EV / "power_audit_s01.json").write_text(
        json.dumps({"results": res, "violations": v}, indent=1)
    )
    for part, by in res.items():
        for c, x in by.items():
            yrs = x["years_to_confirm_observed"]
            print(
                f"{part:8s} {c:12s} mean {x['mean_R']:+.4f} mde {x['mde_R']:.4f} "
                f"years_to_confirm {'unattainable (mean<=0)' if yrs is None else f'{yrs:.1f}'}"
            )
    print("violations:", v or "none")
