"""P401 - Counterparty Reality & Capital Acquisition Verification.

Run: .venv/bin/python scripts/research/p401/reality.py

Computational phases only; the registries, business-model analysis and
roadmap live in the evidence document because they are not computations.

  2  Rule verification: what fraction of each firm's parameters is sourced
  3  Payout evidence ranking
  6  Verified ELCE, priced only from verified rules
  6B Model against Topstep's own disclosed outcomes - the one external check
  7  Edge compatibility matrix
  9  Reality stress test
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from verified import ALL_REPORTS  # noqa: E402

from aurum_core.capital import (  # noqa: E402
    AccountRules,
    TradeProfile,
    simulate_challenge,
)
from aurum_core.geometry import (  # noqa: E402
    CounterpartyScore,
    FeeSchedule,
    FirmRecord,
    GeometryError,
    PayoutPolicy,
    Sourced,
    compare_to_disclosure,
    price_firm,
    require_verified,
)

OUT = ROOT.parent.parent / "docs" / "evidence" / "p401"
PATHS = 20000
REWARD = Decimal(2)

# Sizing grid. The disclosure aggregates a population trading many sizes,
# so the model must answer with a range over that population rather than a
# point that assumes one trader.
SIZINGS: tuple[tuple[str, int], ...] = (
    ("0.0025", 3),
    ("0.005", 3),
    ("0.0075", 3),
    ("0.01", 3),
    ("0.015", 3),
    ("0.02", 3),
    ("0.005", 1),
    ("0.005", 6),
    ("0.005", 12),
    ("0.01", 6),
)


def log(message: str) -> None:
    print(message, flush=True)


def profile(net: str, risk: str = "0.005", tpd: int = 3) -> TradeProfile:
    return TradeProfile(
        win_rate=(Decimal(1) + Decimal(net)) / (Decimal(1) + REWARD),
        reward_risk=REWARD,
        risk_pct=Decimal(risk),
        trades_per_day=tpd,
    )


def topstep_verified() -> FirmRecord:
    """Topstep priced from verified rules only, including the two P400 got
    wrong: end-of-day trailing and the lock at the starting balance."""
    combine = AccountRules(
        name="Topstep 100K Combine",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.06"),
        max_drawdown_pct=Decimal("0.03"),
        daily_drawdown_pct=None,
        trailing_drawdown=True,
        trailing_end_of_day=True,
        trailing_locks_at_start=True,
        consistency_cap=Decimal("0.55"),
        min_trading_days=2,
        max_days=None,
        profit_split=Decimal("0.90"),
        evidence="VENDOR_PUBLISHED",
    )
    funded = replace(
        combine,
        name="Topstep 100K XFA",
        profit_target_pct=Decimal("0.03"),
        consistency_cap=Decimal("0.40"),
        min_trading_days=5,
    )
    return FirmRecord(
        name="Topstep 100K",
        instrument="CME futures",
        account_size=Decimal(100000),
        phases=(combine,),
        funded=funded,
        fees=FeeSchedule(kind="MONTHLY", amount=Decimal(99), activation=Decimal(149)),
        payouts=PayoutPolicy(
            split=Decimal("0.90"),
            per_payout_cap=Decimal(4000),
            balance_fraction_cap=Decimal("0.50"),
            min_winning_days=5,
            min_winning_day=Decimal(150),
        ),
        counterparty=CounterpartyScore(
            firm="Topstep",
            annual_survival=Sourced(Decimal("0.93"), "ASSUMED"),
            payout_denial_rate=Sourced(Decimal("0.10"), "ASSUMED"),
            years_operating=Sourced(13, "ASSUMED"),
        ),
        evidence="VENDOR_PUBLISHED",
        unmodelled=(
            "5 winning days of $150+ per payout (time cost, not modelled)",
            "scaling plan constrains contracts as balance grows",
            "fee and activation price are UNVERIFIED",
        ),
    )


def ftmo_verified() -> FirmRecord:
    """FTMO priced from verified rules, now with the 4-day minimum P400
    omitted and the static drawdown confirmed rather than assumed."""
    phase1 = AccountRules(
        name="FTMO 100K Challenge",
        account_size=Decimal(100000),
        fee=Decimal(0),
        profit_target_pct=Decimal("0.10"),
        max_drawdown_pct=Decimal("0.10"),
        daily_drawdown_pct=Decimal("0.05"),
        trailing_drawdown=False,
        min_trading_days=4,
        max_days=None,
        profit_split=Decimal("0.80"),
        evidence="VENDOR_PUBLISHED",
    )
    phase2 = replace(
        phase1, name="FTMO 100K Verification", profit_target_pct=Decimal("0.05")
    )
    funded = replace(
        phase1, name="FTMO 100K Account", profit_target_pct=Decimal("0.05")
    )
    return FirmRecord(
        name="FTMO 100K",
        instrument="forex / CFD",
        account_size=Decimal(100000),
        phases=(phase1, phase2),
        funded=funded,
        fees=FeeSchedule(kind="ONE_TIME", amount=Decimal(540), refunded_on_pass=True),
        payouts=PayoutPolicy(split=Decimal("0.80")),
        counterparty=CounterpartyScore(
            firm="FTMO",
            annual_survival=Sourced(Decimal("0.94"), "ASSUMED"),
            payout_denial_rate=Sourced(Decimal("0.10"), "ASSUMED"),
            years_operating=Sourced(11, "ASSUMED"),
        ),
        evidence="VENDOR_PUBLISHED",
        unmodelled=(
            "fee is UNVERIFIED (price page not retrieved)",
            "whether the 2-Step funded account carries a best-day rule is UNKNOWN",
            "CFD spreads and swaps are execution costs, not modelled",
        ),
    )


EDGES: tuple[tuple[str, bool, str, str], ...] = (
    # name, needs_overnight, instrument_class_required, note
    ("Time-series momentum / trend", True, "MACRO", "multi-day to multi-month holds"),
    ("Carry", True, "MACRO", "held for weeks; funding accrues overnight"),
    ("Cross-sectional momentum", True, "EQUITIES", "needs hundreds of single names"),
    ("Volatility risk premium", True, "OPTIONS", "option positions held to decay"),
    ("Systematic futures", True, "FUTURES", "portfolio of futures, overnight"),
    ("Options-based carry", True, "OPTIONS", "defined-risk spreads held overnight"),
    ("Opening range breakout", False, "ANY", "intraday by construction"),
    ("Short-term momentum", False, "ANY", "minutes to hours"),
    ("Intraday mean reversion", False, "ANY", "minutes to hours"),
    ("Intraday volatility strategies", False, "ANY", "session-bounded"),
)

# What each programme actually offers, from the verified record. Topstep's
# instrument set and flat-by-close rule are both VENDOR_PUBLISHED; FTMO's
# 2-Step product is forex and CFDs, which covers macro breadth but neither
# a single-name equity cross-section nor listed options.
VENUES: dict[str, tuple[bool, frozenset[str]]] = {
    # name -> (overnight_allowed, instrument classes available)
    "Topstep": (False, frozenset({"FUTURES", "MACRO", "ANY"})),
    "FTMO": (True, frozenset({"MACRO", "ANY"})),
}


def permits(venue: str, needs_overnight: bool, instrument: str) -> bool:
    """Whether a venue can host an edge at all.

    Two independent gates, and both are real: a rule about WHEN you may
    hold, and a fact about WHAT you may hold. P400 checked only the first,
    which made every edge look available at FTMO.
    """
    overnight_ok, classes = VENUES[venue]
    if needs_overnight and not overnight_ok:
        return False
    return instrument in classes


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}
    reports = [build() for build in ALL_REPORTS]

    # ------------------------------------- PHASE 2: rule verification ---
    log("PHASE 2 - RULE VERIFICATION: how much is actually sourced?\n")
    log(f"{'firm':<14}{'verified':>10}{'total':>7}{'fraction':>10}  priceable")
    verification: list[dict[str, object]] = []
    for report in reports:
        verification.append(
            {
                "firm": report.firm,
                "verified": len(report.verified_claims),
                "total": len(report.claims),
                "verified_fraction": str(round(report.verified_fraction, 3)),
                "priceable": report.priceable,
                "unverified": [c.name for c in report.unverified_claims],
            }
        )
        log(
            f"  {report.firm:<12}{len(report.verified_claims):>10}"
            f"{len(report.claims):>7}{float(report.verified_fraction):>10.1%}"
            f"  {'yes' if report.priceable else 'NO'}"
        )
        if report.unverified_claims:
            log(
                "      unverified: "
                + ", ".join(c.name for c in report.unverified_claims)
            )
    result["phase2_verification"] = verification

    # --------------------------------------- PHASE 3: payout evidence ---
    log("\nPHASE 3 - PAYOUT EVIDENCE: what proof exists that payouts happen?\n")
    evidence: list[dict[str, object]] = []
    for report in sorted(
        reports,
        key=lambda r: ["NONE", "WEAK", "MODERATE", "STRONG"].index(r.payout_evidence),
        reverse=True,
    ):
        evidence.append(
            {
                "firm": report.firm,
                "grade": report.payout_evidence,
                "basis": report.payout_evidence_basis,
                "has_outcome_disclosure": report.disclosure is not None,
            }
        )
        log(
            f"  {report.firm:<14}{report.payout_evidence:<10}{report.payout_evidence_basis[:64]}"
        )
    result["phase3_payout_evidence"] = evidence

    # ------------------------------------------ PHASE 6: verified ELCE ---
    log("\nPHASE 6 - VERIFIED ELCE: priced from published rules only\n")
    # The gate from `verification` applied to this milestone's own output.
    # Not one firm passes it, and saying so before the table is the whole
    # point of having built it.
    for report in reports:
        try:
            require_verified(report)
            log(f"  {report.firm}: fully verified")
        except GeometryError as refusal:
            log(f"  REFUSED  {refusal}")
    log(
        "\n  Every figure below is therefore an ILLUSTRATION, not a "
        "valuation. The unverified inputs are prices, not barriers, so the "
        "pass probabilities stand and the ELCE column does not."
    )
    records = [topstep_verified(), ftmo_verified()]
    zero = profile("0.00")
    log(f"{'firm':<14}{'pass':>9}{'attempts':>10}{'fee':>9}{'cycles':>8}{'ELCE':>11}")
    priced_rows: list[dict[str, object]] = []
    for record in records:
        priced = price_firm(record, zero, paths=PATHS)
        priced_rows.append(
            {
                "firm": priced.firm,
                "combined_pass": str(round(priced.combined_pass, 4)),
                "expected_attempts": str(round(priced.expected_attempts, 2)),
                "expected_fee": str(round(priced.expected_fee, 0)),
                "expected_cycles": str(round(priced.expected_payouts, 3)),
                "elce": str(round(priced.elce, 0)),
                "unmodelled": list(priced.unmodelled),
            }
        )
        log(
            f"  {priced.firm:<12}{float(priced.combined_pass):>9.4f}"
            f"{float(priced.expected_attempts):>10.2f}"
            f"{float(priced.expected_fee):>9,.0f}"
            f"{float(priced.expected_payouts):>8.3f}{float(priced.elce):>11,.0f}"
        )
    result["phase6_verified_elce"] = priced_rows

    # ------------------------- PHASE 6B: the model against disclosed reality ---
    log("\nPHASE 6B - EXTERNAL CHECK: model against Topstep's own disclosure\n")
    combine = topstep_verified().phases[0]
    assert isinstance(combine, AccountRules)
    log(f"{'risk/trade':>11}{'trades/day':>12}{'daily risk':>12}{'pass':>9}")
    modelled: list[Decimal] = []
    grid: list[dict[str, object]] = []
    for risk, tpd in SIZINGS:
        run = simulate_challenge(combine, profile("0.00", risk, tpd), paths=PATHS)
        modelled.append(run.pass_probability)
        grid.append(
            {
                "risk_per_trade": risk,
                "trades_per_day": tpd,
                "daily_risk": str(Decimal(risk) * tpd),
                "pass": str(round(run.pass_probability, 4)),
            }
        )
        log(
            f"{risk:>11}{tpd:>12}{float(risk) * tpd * 100:>11.2f}%"
            f"{float(run.pass_probability):>9.4f}"
        )
    disclosure = reports[0].disclosure
    assert disclosure is not None and disclosure.evaluations_passed is not None
    check = compare_to_disclosure("Topstep", disclosure.evaluations_passed, modelled)
    log(
        f"\n  disclosed: {check.disclosed}   modelled range: "
        f"[{round(check.modelled_low, 4)}, {round(check.modelled_high, 4)}]"
    )
    log(f"  {check.reading}")
    result["phase6b_grid"] = grid
    result["phase6b_check"] = {
        "disclosed": str(check.disclosed),
        "modelled_low": str(round(check.modelled_low, 4)),
        "modelled_high": str(round(check.modelled_high, 4)),
        "consistent": check.consistent,
        "reading": check.reading,
    }

    # What the OLD (wrong) rules predicted, for the size of the correction.
    log("\n  what each rule correction is worth, at 0.5% risk / 3 per day:")
    wrong = replace(combine, trailing_end_of_day=False, trailing_locks_at_start=False)
    eod_only = replace(combine, trailing_locks_at_start=False)
    corrections: list[dict[str, object]] = []
    for label, rules_variant in (
        ("P400: intraday trail, no lock", wrong),
        ("+ end-of-day trail (verified)", eod_only),
        ("+ lock at start (verified)", combine),
    ):
        run = simulate_challenge(rules_variant, zero, paths=PATHS)
        corrections.append(
            {"variant": label, "pass": str(round(run.pass_probability, 4))}
        )
        log(f"    {label:<34}{float(run.pass_probability):.4f}")
    result["phase6b_corrections"] = corrections

    # ------------------------------------ PHASE 7: edge compatibility ---
    log("\nPHASE 7 - EDGE COMPATIBILITY: which firms permit which edges?\n")
    log(f"{'edge':<34}{'Topstep':>10}{'FTMO':>8}  constraint")
    matrix: list[dict[str, object]] = []
    for name, overnight, instrument, note in EDGES:
        topstep_ok = permits("Topstep", overnight, instrument)
        ftmo_ok = permits("FTMO", overnight, instrument)
        matrix.append(
            {
                "edge": name,
                "instrument_class": instrument,
                "needs_overnight": overnight,
                "topstep": topstep_ok,
                "ftmo": ftmo_ok,
                "constraint": note,
            }
        )
        log(
            f"  {name:<32}{'yes' if topstep_ok else 'NO':>10}"
            f"{'yes' if ftmo_ok else 'NO':>8}  {note}"
        )
    blocked = sum(1 for row in matrix if not row["topstep"])
    neither = sum(1 for row in matrix if not row["topstep"] and not row["ftmo"])
    log(f"\n  edges Topstep forbids: {blocked} of {len(EDGES)}")
    log(f"  edges NEITHER venue can host: {neither} of {len(EDGES)}")
    log("  the two best-surviving effects (trend, carry) are available on " "FTMO only")
    result["phase7_compatibility"] = matrix
    result["phase7_blocked_by_topstep"] = blocked
    result["phase7_blocked_by_both"] = neither

    # ----------------------------------------- PHASE 9: stress test ---
    log("\nPHASE 9 - STRESS TEST: what breaks the verified conclusion?\n")
    log(f"{'perturbation':<46}{'firm':<14}{'ELCE':>11}")
    stress: list[dict[str, object]] = []
    ftmo = ftmo_verified()
    topstep = topstep_verified()
    for label, record, prof in (
        ("FTMO base (verified rules)", ftmo, zero),
        (
            "FTMO fee refund is not honoured",
            replace(ftmo, fees=replace(ftmo.fees, refunded_on_pass=False)),
            zero,
        ),
        (
            "FTMO fee is 2x the aggregator figure",
            replace(ftmo, fees=replace(ftmo.fees, amount=Decimal(1080))),
            zero,
        ),
        ("FTMO funded carries a 50% best-day rule", replace(ftmo, funded=replace(ftmo.funded, consistency_cap=Decimal("0.50"))), zero),  # type: ignore[arg-type]
        ("Topstep base (verified rules)", topstep, zero),
        ("Topstep at -0.03 R net edge", topstep, profile("-0.03")),
        (
            "Topstep fee is 2x the aggregator figure",
            replace(topstep, fees=replace(topstep.fees, amount=Decimal(198))),
            zero,
        ),
    ):
        priced = price_firm(record, prof, paths=PATHS)
        stress.append(
            {
                "perturbation": label,
                "firm": priced.firm,
                "elce": str(round(priced.elce, 0)),
            }
        )
        log(f"  {label:<44}{priced.firm:<14}{float(priced.elce):>11,.0f}")
    result["phase9_stress"] = stress

    result["provenance"] = [
        "Every VERIFIED parameter carries a URL on the firm's own domain, a "
        "retrieval date of 2026-09-21, and the quoted rule text. See "
        "scripts/research/p401/verified.py.",
        "Apex could not be verified at all: apextraderfunding.com and "
        "support.apextraderfunding.com returned HTTP 403 to every request. "
        "This is an absence of evidence, not evidence of absence.",
        "No parameter is graded MEASURED. Aurum holds no account anywhere.",
        "Topstep's disclosure is self-reported and unaudited. It is used as "
        "an external check because it is specific enough to contradict the "
        "model, not because it is independently attested.",
        "FTMO's STRONG payout grade rests on secondary reporting that a "
        "named auditor attests its totals; the attestation itself was not "
        "retrieved here.",
    ]
    result["seconds"] = round(time.time() - started, 1)
    target = OUT / "reality.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
