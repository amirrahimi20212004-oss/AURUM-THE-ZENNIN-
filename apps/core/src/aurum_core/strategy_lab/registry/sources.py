"""Every source the P835 directive names, with what was actually
verified. A source is `VERIFIED` only if its content was read in a
session; this module records the attempts, including the failures."""

from __future__ import annotations

from aurum_core.strategy_lab.registry.models import Source

TSG_ACCESS_ATTEMPT = (
    "2026-10-25: https://tradingstrategyguides.com/robots.txt and site pages "
    "requested from the P835 build session. Shell egress: CONNECT refused by the "
    "session's network policy (host not on the allowlist). Web-fetch tool: DNS "
    "resolution failure (ENOTFOUND). Web search returned no page from the domain. "
    "No page content was read; every TSG candidate below is UNREAD, not verified."
)

SOURCES: tuple[Source, ...] = (
    Source(
        source_id="SRC-TSG",
        name="Trading Strategy Guides",
        url="https://tradingstrategyguides.com/",
        kind="website",
        verification="INACCESSIBLE",
        verification_note=TSG_ACCESS_ATTEMPT,
    ),
    Source(
        source_id="SRC-RASCHKE",
        name="Linda Raschke (trader; directive §5 research families)",
        url=None,
        kind="trader",
        verification="UNVERIFIED",
        verification_note=(
            "No original publication was read. Indicator definitions come from the "
            "directive's own candidate specification (ROC(2); SMA(3)-SMA(10); "
            "16-period smoothing). Exact replication cannot be claimed."
        ),
    ),
    Source(
        source_id="SRC-NASDAQ-INFLUENCER",
        name="Unnamed influencer: NQ five-minute opening breakout (directive §6)",
        url=None,
        kind="influencer",
        verification="UNVERIFIED",
        verification_note=(
            "The directive states the reference-level construction is not fully "
            "specified. No source material was supplied or read."
        ),
    ),
    Source(
        source_id="SRC-FTSE-INFLUENCER",
        name="Unnamed influencer: FTSE Monday reversal (directive §7)",
        url=None,
        kind="influencer",
        verification="UNVERIFIED",
        verification_note=(
            "Indicator periods and the entry-offset rule are unverified. The "
            "influencer's performance claims are not evidence."
        ),
    ),
    Source(
        source_id="SRC-FLOW-VWAP",
        name="Unnamed trader: proprietary 'Flow VWAP' (directive §8)",
        url=None,
        kind="trader",
        verification="UNVERIFIED",
        verification_note=(
            "The proprietary formula is not available. It is never reconstructed "
            "under the trader's name; FLOW-B is an independently defined experiment."
        ),
    ),
    Source(
        source_id="SRC-QUANT",
        name="General quantitative-strategy literature (directive §9)",
        url=None,
        kind="general",
        verification="UNVERIFIED",
        verification_note="Strategy classes, not specific rule sets.",
    ),
    Source(
        source_id="SRC-GAO2018",
        name=(
            "Gao, Han, Li & Zhou (2018), 'Market intraday momentum', "
            "Journal of Financial Economics 129(2)"
        ),
        url=None,
        kind="academic",
        verification="UNVERIFIED",
        verification_note=(
            "Cited from memory; the paper was not read in this session. The rule "
            "implemented (first half-hour return predicts last half-hour return) "
            "must be checked against the paper before any replication claim."
        ),
    ),
    Source(
        source_id="SRC-INTRADAY-FIVE",
        name="Five additional intraday strategies (directive §10)",
        url=None,
        kind="directive",
        verification="UNVERIFIED",
        verification_note="Generic strategy classes named by the directive.",
    ),
    Source(
        source_id="SRC-AURUM",
        name="Project Aurum repository (existing specifications and modules)",
        url=None,
        kind="repository",
        verification="VERIFIED",
        verification_note=(
            "Read directly from this repository: docs/14, docs/24, docs/25, "
            "edge/observations.py SMC label fields, docs/evidence/*."
        ),
    ),
    Source(
        source_id="SRC-OWNER-REPORTED",
        name="Owner-reported prior research not present in either repository",
        url=None,
        kind="directive",
        verification="UNVERIFIED",
        verification_note=(
            "The directive refers to '10R strategy research', 'prop-firm "
            "capital-acquisition strategies' and execution-model findings. A search "
            "of AURUM-THE-ZENNIN- and BARAR-ZENIN found no such records. Registered "
            "so they are not lost, never treated as evidence."
        ),
    ),
    Source(
        source_id="SRC-AURUM-LAB",
        name="Aurum Strategy Lab (original hypotheses and controls)",
        url=None,
        kind="repository",
        verification="VERIFIED",
        verification_note="Defined in this module; rules are Aurum's own.",
    ),
)

SOURCES_BY_ID: dict[str, Source] = {s.source_id: s for s in SOURCES}
