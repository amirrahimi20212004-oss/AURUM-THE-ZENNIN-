"""MBIL-1: derive a structured findings map from the append-only experiment registry (read-only).
Classification = explicit keyword rules + documented manual overrides. The registry itself is not modified.
Output: FINDINGS_MAP.csv (write-once)."""
import csv, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REG = HERE.parent / "two_model/EXPERIMENT_REGISTRY.csv"
OUT = HERE / "FINDINGS_MAP.csv"
if OUT.exists():
    sys.exit("REFUSED: exists (write-once)")
# classes
INFRA, POS, SIG_NOT_ECON, REJ, INC, BLOCK, CTRL, DESIGN, DQ = ("INFRASTRUCTURE_OR_METHOD_VALIDATED", "POSITIVE_STATISTICAL_DEV_ONLY",
    "SIGNIFICANT_BUT_NOT_ECONOMIC", "REJECTED_TESTED_SPECIFICATION", "INCONCLUSIVE_OR_UNDERPOWERED", "BLOCKED_OR_NOT_TESTED",
    "CONTROL", "DESIGN_ONLY_OR_FROZEN_NOT_RUN", "DATA_QUALITY_FINDING")
OVERRIDE = {  # id -> (class, reason)
    "P1": (REJ, "prop-firm lifecycle economics: no account recommended (rules unverified)"),
    "P2": (REJ, "claimed ~4/10 pass rate and 40-50% ROI not distinguishable from zero edge"),
    "OF-F1": (BLOCK, "not tested under v1.2 (pilot stop); v1.3 candidate later superseded by E1"),
    "MD-F1": (BLOCK, "closed untested via the E-ECON-0 economic STOP"),
    "MD-F2": (BLOCK, "closed untested via the E-ECON-0 economic STOP"),
    "VE-R2-XS": (BLOCK, "deferred: low prior, economic power 0.12-0.39"),
    "VE-SEL": (BLOCK, "not proposed: no component edge"),
    "H-REB-1": (BLOCK, "not independently testable now (inside publication sample; underpowered)"),
    "C2": (INFRA, "implementation-defect stop; superseded by C2-RUN after approved fix"),
    "AP-H23": (POS, "QLIKE beats GARCH OOS 2020-21; development data, not validated"),
    "MMF-2010-16": (POS, "magnitude forecasting improvement T2/T3; direction not; economic value unproven"),
    "AP-H04": (POS, "statistically positive but identical to buy-and-hold: no timing evidence"),
    "H-XI-1-RUN": (SIG_NOT_ECON, "primary COST_EXCLUDED; S2 SMT-alone +0.71bp Holm 0.032, upper bound below cost"),
    "C2-RUN": (SIG_NOT_ECON, "C2-b plausible mechanism +2.51 pts, not economic (+0.50 net, stress -0.08)"),
    "S1-TAIL": (SIG_NOT_ECON, "move-size clustering plausible (rho .15-.31); winners not recognisable"),
    "E1-S1": (INC, "interim look 1: no edge shown; large effect not excluded (underpowered)"),
    "SDZ-PRIMARY": (INC, "power-limited n=7-10; overnight multi-day variant never tested"),
    "SDZ-LOOSE-POSTHOC": (REJ, "post-hoc looser variant; not distinguishable from matched random"),
    "AP-H08b": (CTRL, "control null as expected"),
    "X1": (INFRA, "execution-assumption robustness of FA/FB (no bid/ask)"),
    "L1": (INFRA, "random-entry payoff ladder matches driftless theory (method validation)"),
    "P8-F1": (INFRA, "1m volume-profile approximation adequate (uses DEV+VAL tick sessions)"),
    "P8-F2": (INFRA, "1s resolution unnecessary"),
    "MR1-DEMO": (INFRA, "point-in-time replay mechanics demonstrated; no predictive claim"),
    "OF-F0": (DQ, "free LSE tape not usable for signed flow (<90% agreement)"),
    "E1-D0": (DQ, "LSE vs CME tape mismatch (~70% of CME volume); CME bars required"),
    "E1-P0": (DQ, "pilot stop rule (LSE/CME 1m close mismatch 9.5%); uint32 bug fixed"),
    "E1-R1": (INFRA, "CME DEV rebuild verified"),
    "E1-IE": (INFRA, "information-efficiency audit"),
    "XI-PSP-SMT-S0": (INFRA, "structural Stage 0 PASS; DST defect later found in Stage 1 v1"),
    "TPI-STAGE-I": (INFRA, "causal, reproducible trap catalogue; low specificity, 76% overlap"),
    "TPI-STAGE-I5": (INFRA, "episodes, vol-scaled placebo (7.9% contamination), VA reconciliation"),
    "TPI-STAGE-II-DESIGN": (DESIGN, "design complete; execution NO-GO (controls/coverage)"),
    "TPI-R1-S0": (REJ, "R1 under fixed 100-pt spec: placebo contaminated; closed without outcome test"),
    "AMEV-1-JUNE-D": (DQ, "log-only classifier invalid (native ETH invisible); observed builder payments reliable"),
    "AMEV-1-P0": (INFRA, "infrastructure audit"),
    "VE-R1-S0-RUN": (REJ, "options feasibility screen NO-GO (gates fail); route closed"),
    "H-FOMC-IND-v1.1-RUN": (REJ, "pre-FOMC drift NEGATIVE on 2010-16"),
    "E-ECON-0": (REJ, "60-s OFI economically non-viable (upper bound 0.0067 << 0.104)"),
    "TPI-A-D-F": (REJ, "not proposed: repackaging of rejected families"),
    "VE-R3-S1G": (REJ, "NO-GO at design (power 0.12; contrary DEV evidence)"),
}
def rule(r):
    v, s = (r["verdict"] or "").upper(), (r["status"] or "").upper()
    if "BLOCKED" in s or "BLOCKED" in v or "DEFERRED" in s or "NOT PROPOSED" in s:
        return BLOCK, "blocked, deferred or not proposed"
    if "REJECTED" in v or "NOT_SUPPORTED" in v or "NEGATIVE" in v or v.startswith("STOP") or "NO INCREMENTAL EDGE" in v or "NO POSITIVE EXPECTANCY" in v:
        return REJ, "rejected under the tested specification"
    if "INCONCLUSIVE" in v:
        return INC, "inconclusive"
    if any(x in s for x in ("DESIGN", "FROZEN", "PREREGISTERED", "PROPOSED")):
        return DESIGN, "designed or frozen; not run"
    return INFRA, "completed audit / method / infrastructure step"
rows = list(csv.DictReader(open(REG)))
out = []
for r in rows:
    c, why = OVERRIDE.get(r["experiment_id"], rule(r))
    exposure = ("2017-2021 DEV (outcome-exposed)" if "2017" in (r["splits"] or "") or r["family"] in ("FA", "FB", "N1", "V2", "REGIME", "COND-EX1", "COND-FB-CME", "PA-SEQ", "ONZ", "MECH-OF", "MECH-INFO")
                else "2010-2016 (partly exposed)" if "2010" in (r["splits"] or "") else "")
    out.append(dict(experiment_id=r["experiment_id"], family=r["family"], finding_class=c, basis=("override: " if r["experiment_id"] in OVERRIDE else "rule: ") + why,
                    tested_specification=r["hypothesis"][:300], data_exposure=exposure, status=r["status"], verdict=r["verdict"][:300],
                    mechanism_adequately_tested=("NO (specification-level result only)" if c in (REJ,) else "NO" if c in (INC, BLOCK, DESIGN) else "n/a")))
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
from collections import Counter
print(len(out), Counter(o["finding_class"] for o in out).most_common())
