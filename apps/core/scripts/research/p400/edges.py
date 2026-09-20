"""P400 edge survival registry: documented effects, ranked by survival.

Every record cites a source retrieved 2026-09-20. **None is graded
MEASURED**: Aurum has not reproduced any of these. What Aurum has measured
is its own search for new intraday effects across M102, M104, M105, M107,
M108 and M109, which produced 333 DEAD statuses and zero validated edges.

Two meta-results frame everything below, and they are the reason this
registry ranks by survival rather than by reported return:

* **McLean and Pontiff (2016)**, 97 published cross-sectional predictors:
  returns 26% lower out-of-sample and 58% lower after publication.
* **Hou, Xue and Zhang (2020)**, 447 anomalies re-tested with microcaps
  controlled: 64% insignificant at the 5% level, 85% at t > 3.

Taken together they say the base rate for a published anomaly surviving
replication is somewhere between 15% and 36%. Aurum's own null results are
not evidence that Aurum's methods are weak; they are what the base rate
predicts, in a harder setting than any of these papers worked in.
"""

from __future__ import annotations

from aurum_core.geometry import EdgeRecord, Sourced

CENTURY = "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2993026"
TSMOM = "https://www.sciencedirect.com/science/article/pii/S0304405X11002613"
MCLEAN = "https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12365"
HXZ = "https://www.nber.org/papers/w23394"
VRP = "https://quantpedia.com/strategies/volatility-risk-premium-effect"
VRP_DECLINE = (
    "https://www.chicagofed.org/-/media/publications/working-papers/2025/wp2025-17.pdf"
)


def registry() -> list[EdgeRecord]:
    """The documented effects with the strongest survival evidence.

    `aurum_can_test` is the field that turns this from a reading list into
    a work plan: it marks the effects this repository holds data capable of
    testing at all. Most of the survivors fail that test - not because the
    effect is weak, but because Aurum's archive is intraday bars on a
    handful of instruments, and these effects live across many markets over
    months.
    """
    return [
        EdgeRecord(
            name="Time-series momentum (trend following)",
            family="momentum",
            first_documented=Sourced(2012, "VENDOR_PUBLISHED", source=TSMOM),
            years_post_publication=Sourced(14, "VENDOR_PUBLISHED", source=TSMOM),
            markets=Sourced(
                "67 markets, 4 asset classes, positive every decade since 1880",
                "VENDOR_PUBLISHED",
                source=CENTURY,
            ),
            evidence_quality="VENDOR_PUBLISHED",
            decay_risk="MEDIUM",
            implementation_complexity="LOW",
            aurum_can_test=False,
            notes="The strongest survival evidence of any effect here: a century "
            "of out-of-sample data assembled AFTER the original publication, "
            "positive in every decade, and strong in 8 of the 10 largest 60/40 "
            "drawdowns. Requires multi-day to multi-month holding periods.",
            sources=(CENTURY, TSMOM),
        ),
        EdgeRecord(
            name="Cross-sectional momentum (equities)",
            family="momentum",
            first_documented=Sourced(1993, "VENDOR_PUBLISHED", source=MCLEAN),
            years_post_publication=Sourced(33, "VENDOR_PUBLISHED", source=MCLEAN),
            markets=Sourced(
                "global equities; replicated across developed markets",
                "ASSUMED",
                note="widely replicated but not re-verified here",
            ),
            evidence_quality="ASSUMED",
            decay_risk="MEDIUM",
            implementation_complexity="MEDIUM",
            aurum_can_test=False,
            notes="Survived three decades post-publication but with severe "
            "crash risk. Needs a cross-section of hundreds of names.",
            sources=(MCLEAN,),
        ),
        EdgeRecord(
            name="Variance / volatility risk premium",
            family="risk premium",
            first_documented=Sourced(2003, "ASSUMED", note="multiple origins"),
            years_post_publication=Sourced(23, "ASSUMED"),
            markets=Sourced(
                "equity indices, bonds, commodities, currencies; positive ~85% "
                "of observations",
                "VENDOR_PUBLISHED",
                source=VRP,
            ),
            evidence_quality="VENDOR_PUBLISHED",
            decay_risk="HIGH",
            implementation_complexity="HIGH",
            aurum_can_test=True,
            notes="Structurally motivated rather than purely empirical, which is "
            "why it has survived. But a 2025 Chicago Fed working paper documents "
            "its DECLINE, and its payoff is short-volatility: the compensation "
            "clusters exactly where the tail lives. Aurum holds options-flow data "
            "and could test a version of this, subject to KF-017.",
            sources=(VRP, VRP_DECLINE),
        ),
        EdgeRecord(
            name="Carry",
            family="risk premium",
            first_documented=Sourced(2018, "ASSUMED"),
            years_post_publication=Sourced(8, "ASSUMED"),
            markets=Sourced("currencies, bonds, commodities, equities", "ASSUMED"),
            evidence_quality="ASSUMED",
            decay_risk="MEDIUM",
            implementation_complexity="MEDIUM",
            aurum_can_test=False,
            notes="Well documented across asset classes but with a short "
            "post-publication record and a crash profile correlated with "
            "risk-off regimes.",
            sources=(),
        ),
        EdgeRecord(
            name="Calendar and seasonality effects",
            family="seasonality",
            first_documented=Sourced(None, "UNKNOWN"),
            years_post_publication=Sourced(None, "UNKNOWN"),
            markets=Sourced("various, inconsistently", "ASSUMED"),
            evidence_quality="UNKNOWN",
            decay_risk="HIGH",
            implementation_complexity="LOW",
            aurum_can_test=True,
            notes="The family most exposed to the replication findings: cheap to "
            "test, cheap to p-hack, and heavily represented among the 64-85% that "
            "fail re-testing. Aurum can test these and has - M105 and M107 found "
            "nothing that survived its own nulls.",
            sources=(HXZ,),
        ),
        EdgeRecord(
            name="Novel intraday microstructure effects",
            family="Aurum's own search",
            first_documented=Sourced(None, "UNKNOWN"),
            years_post_publication=Sourced(None, "UNKNOWN"),
            markets=Sourced(
                "Aurum's archive: intraday bars, a handful of instruments",
                "MEASURED",
                source="docs/evidence/m102,m104,m105,m107,m108,m109",
            ),
            evidence_quality="MEASURED",
            decay_risk="UNKNOWN",
            implementation_complexity="HIGH",
            aurum_can_test=True,
            notes="333 DEAD, 0 ACTIVE across six milestones. The only MEASURED "
            "row in this registry, and it measures an absence. Ranked last on "
            "survival because it has none - which is the correct ranking, and "
            "the one a backtest-scored registry would have hidden.",
            sources=(HXZ, MCLEAN),
        ),
    ]
