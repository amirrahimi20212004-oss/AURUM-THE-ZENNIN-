# OIMSI-E0: Reading Guide and Result Preservation Record

> **PROXY LIMITATION.** E0 applies **QQQ** same-day options-implied ranges to **NQ futures** log returns, because QQQ
> underlying bars are not held. It is **not** an NQ-options or ES result. It shows **no NQ-specific or ES-specific
> predictive value**. The sample is **107 Friday and quarter-end dates, 2013–2016: a small descriptive sample**
> (proportion SE ≈ 3–5 points).

| Field | Value |
|---|---|
| Purpose | Owner review item 2: preserve E0 and make its terms unambiguous. This guide **adds** clarification. It changes no E0 file |
| Preserved files (SHA-256, verified 2026-11-20) | `OIMSI_E0_SPEC.md` `04354db5…daf8a` (frozen, `3ddf58b`)<br>`oimsi_e0.py` `a5809ffd…8165f` (frozen, `3ddf58b`)<br>`out/oimsi_e0_results.json` `98f4f4ba…35615` (write-once, `e635c1d`)<br>`OIMSI_E0_REPORT.md` `def9b6cd…d10` (`e635c1d`) |
| Authorisation scope | AR-6 covered a descriptive calibration probe only. **No reversal experiment is run or authorised under E0** |

## The four concepts (E0 measures only the first three)

| Concept | Definition | Measured in E0? | E0 figure (V1 straddle; k = 1 / 1.645 / 1.96) |
|---|---|---|---|
| **Terminal (end-of-window) containment** | Share of days on which the 16:00 price lies inside the walls set at 10:01 | **Yes** | 0.738 / 0.897 / 0.944 (Gaussian 0.683 / 0.900 / 0.950) |
| **Never-touch containment** | Share of days on which no 1-minute high / low reaches either wall during 10:01–16:00 | **Yes** | 0.533 / 0.850 / 0.907 (Gaussian 0.371 / 0.800 / 0.900) |
| **Expected-move calibration** | Whether the implied scale matches realised movement: realised / implied variance, and coverage versus nominal across the predeclared k | **Yes** | RV / v median 0.75 (V1); the variants V2–V4 lie within sampling error |
| **Reversal prediction** | Whether first contact with a wall predicts a move back toward the centre more often than a matched control | **No** | Not measured. The report's "closed inside after a touch" is a containment statistic with no control, horizon or cost. **It is not a reversal result** |

**The creator's "≈ 90%" claim** cannot be checked against the creator's own tool (formula and expiry unknown).
Under Aurum's definitions, about 90% corresponds to:
* about ±1.645σ for terminal containment;
* about ±1.96σ for never-touch containment;
* **not** to ±1σ walls.

**Reversal claims** are the subject of the separate design-only proposal `research/oimsi/e1/OIMSI_E1_DESIGN_PROPOSAL.md`.
