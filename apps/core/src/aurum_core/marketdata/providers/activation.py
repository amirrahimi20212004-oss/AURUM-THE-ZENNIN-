"""Real-data activation readiness (Milestone 15 Part F — post-Milestone-14
audit finding: every researched vendor beyond London Strategic Edge has a
boundary-only adapter and a fully-researched `ProviderCapabilities`
record, but no credential-presence surface, no activation-state concept,
and no gate proving a captured real response is safe for this platform's
exact-decimal/UTC-timestamp discipline before anyone trusts it).

This module adds exactly that missing activation *workflow* — it does
not touch, duplicate, or loosen the adapter boundary itself
(`marketdata.adapters.base`, `marketdata.adapters.oanda` et al. remain
unchanged, boundary-only, fail-closed).

**What this module deliberately does not, and structurally cannot, do:**
mark any adapter "active"/"live" from credential presence alone
(`ActivationState` has no such value — see its own docstring); fetch,
fabricate, or assume any real vendor response; invent an endpoint,
credential, or wire format this project has not independently confirmed
(`docs/28`). Moving a provider beyond `"credential_present_unverified"`
requires a human to actually obtain a credential, run
`marketdata.providers.raw_response_capture` (or the operator script that
wraps it) against a real endpoint they have independently confirmed, and
check the captured response against `assert_wire_value_is_exact_decimal_string`/
`assert_wire_timestamp_is_unambiguous_utc` below — this module has no
automatic path past that point, by design.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal

from aurum_core.common.config import Settings
from aurum_core.marketdata.adapters.base import VendorAdapterUnavailableError
from aurum_core.marketdata.providers.base import RegisteredProvider

ActivationState = Literal[
    "no_credential_required", "not_configured", "credential_present_unverified"
]
"""Deliberately has no `"active"`/`"live"`/`"verified"` value at all.
Credential presence can only ever reach `"credential_present_unverified"`
— the vocabulary itself makes "mark an adapter active without a real
connection" structurally unrepresentable here, not merely disallowed by
convention."""

_CREDENTIAL_ENV_VAR_NAMES: dict[str, str] = {
    "london_strategic_edge": "AURUM_MARKETDATA_LSE_API_KEY",
    "oanda": "AURUM_MARKETDATA_OANDA_ACCOUNT_TOKEN",
    "twelve_data": "AURUM_MARKETDATA_TWELVE_DATA_API_KEY",
    "massive": "AURUM_MARKETDATA_MASSIVE_API_KEY",
    "finnhub": "AURUM_MARKETDATA_FINNHUB_API_KEY",
}
"""Every provider `marketdata.providers.bootstrap` registers that is not
the synthetic fixture. `fixture` is intentionally absent — it needs no
credential (`bootstrap._fixture_provider`'s own `authentication_method=None`)."""


def credential_env_var_name(provider_id: str) -> str | None:
    """`None` for the synthetic fixture (no credential concept applies)
    or an unrecognised `provider_id` — never a guessed/fabricated name."""
    return _CREDENTIAL_ENV_VAR_NAMES.get(provider_id)


def _credential_value(provider_id: str, *, settings: Settings) -> str | None:
    if provider_id == "london_strategic_edge":
        return settings.marketdata_lse_api_key
    if provider_id == "oanda":
        return settings.marketdata_oanda_account_token
    if provider_id == "twelve_data":
        return settings.marketdata_twelve_data_api_key
    if provider_id == "massive":
        return settings.marketdata_massive_api_key
    if provider_id == "finnhub":
        return settings.marketdata_finnhub_api_key
    return None


def has_credential_configured(provider_id: str, *, settings: Settings) -> bool:
    """Presence only — this function, and every caller of it, must never
    return, log, or otherwise expose the credential's actual value."""
    value = _credential_value(provider_id, settings=settings)
    return bool(value)


def compute_activation_state(
    provider_id: str, *, settings: Settings
) -> ActivationState:
    """Fail-closed by construction (module docstring): the richest state
    credential presence alone can ever produce is
    `"credential_present_unverified"`."""
    if credential_env_var_name(provider_id) is None:
        return "no_credential_required"
    if has_credential_configured(provider_id, settings=settings):
        return "credential_present_unverified"
    return "not_configured"


class WirePrecisionError(ValueError):
    """Raised by `assert_wire_value_is_exact_decimal_string` — a real
    captured wire value failed ADR-0003's exact-decimal requirement."""


class WireTimestampError(ValueError):
    """Raised by `assert_wire_timestamp_is_unambiguous_utc` — a real
    captured wire timestamp did not unambiguously declare its own UTC
    offset."""


def assert_wire_value_is_exact_decimal_string(value: object) -> str:
    """Exact-precision validation gate (Milestone 15 Part F). A vendor's
    price/size field is safe for this platform's exact-decimal pipeline
    (ADR-0003/ADR-0010) only if it arrived as a decimal *string* — never
    a bare JSON number, which `json.loads` would already have turned
    into a Python `float` (silently lossy) or `int` before this gate
    ever saw it. Raises `WirePrecisionError` on anything else —
    never coerces, never rounds, never guesses."""
    if isinstance(value, bool) or not isinstance(value, str):
        raise WirePrecisionError(
            f"expected a decimal string, got {type(value).__name__}: {value!r} "
            "-- if this came from json.loads, the vendor's response encodes "
            "prices as bare JSON numbers, which this platform's exact-decimal "
            "discipline (ADR-0003) cannot accept"
        )
    try:
        Decimal(value)
    except InvalidOperation as exc:
        raise WirePrecisionError(f"{value!r} is not a valid decimal string") from exc
    return value


def assert_wire_timestamp_is_unambiguous_utc(raw_value: str) -> datetime:
    """Timestamp/timezone validation gate (Milestone 15 Part F). A
    vendor's timestamp is safe to treat as this platform's canonical UTC
    instant only if it unambiguously declares its own offset — a naive
    (offset-less) string is never assumed to already be UTC, exactly the
    kind of unverified assumption this milestone prohibits. Raises
    `WireTimestampError` on a naive or unparseable value."""
    try:
        parsed = datetime.fromisoformat(raw_value)
    except ValueError as exc:
        raise WireTimestampError(
            f"{raw_value!r} is not a valid ISO-8601 timestamp"
        ) from exc
    if parsed.tzinfo is None:
        raise WireTimestampError(
            f"{raw_value!r} has no timezone/offset information -- a naive "
            "timestamp is never assumed to be UTC"
        )
    return parsed.astimezone(UTC)


@dataclass(frozen=True, slots=True, kw_only=True)
class PreflightResult:
    """Symbol/capability preflight result (Milestone 15 Part F) — never
    fabricated: reports exactly what the adapter's own connection
    attempt did, nothing more."""

    provider_id: str
    instrument: str
    attempted_at: datetime
    connection_succeeded: bool
    raw_error: str | None


def run_preflight_check(
    provider: RegisteredProvider,
    *,
    instrument: str,
    resolution: str,
    at: datetime,
) -> PreflightResult:
    """Attempts the smallest possible real call — `fetch_historical_bars`
    for a single-instant `[at, at)` window — and reports whether the
    adapter's own connection attempt succeeded. For every current
    boundary-only adapter (`oanda`, `twelve_data`, `massive`, `finnhub`,
    `london_strategic_edge`) this always, correctly, reports failure —
    proving the fail-closed contract holds, not a limitation of this
    function. Never raises for the expected `VendorAdapterUnavailableError`
    case; any other exception propagates (an unexpected bug, not a
    normal "not available yet" outcome)."""
    try:
        list(
            provider.adapter.fetch_historical_bars(
                instrument=instrument, resolution=resolution, start=at, end=at
            )
        )
    except VendorAdapterUnavailableError as exc:
        return PreflightResult(
            provider_id=provider.metadata.provider_id,
            instrument=instrument,
            attempted_at=at,
            connection_succeeded=False,
            raw_error=str(exc),
        )
    return PreflightResult(
        provider_id=provider.metadata.provider_id,
        instrument=instrument,
        attempted_at=at,
        connection_succeeded=True,
        raw_error=None,
    )


def generate_activation_checklist(
    provider: RegisteredProvider, *, settings: Settings
) -> str:
    """Human-readable checklist (Milestone 15 Part F) — exactly what
    remains before `provider` could ever be considered for real
    ingestion. Never claims a step is complete beyond what `settings`/
    `provider.metadata` themselves already state."""
    provider_id = provider.metadata.provider_id
    env_var = credential_env_var_name(provider_id)
    state = compute_activation_state(provider_id, settings=settings)
    configured = (
        "n/a (no credential required)"
        if env_var is None
        else str(has_credential_configured(provider_id, settings=settings))
    )
    lines = [
        f"Activation readiness checklist -- {provider.metadata.display_name} "
        f"({provider_id})",
        f"  Activation state: {state}",
        f"  Credential env var: {env_var or 'none required (synthetic fixture)'}",
        f"  Credential configured: {configured}",
        f"  Documentation last verified: {provider.metadata.verified_at or 'never'}",
        f"  Verification notes: {provider.metadata.verification_notes}",
        "  Remaining steps before real ingestion may ever be considered:",
        "    1. Confirm this provider against docs/23's broker/vendor selection "
        "criteria, if this provider is also a candidate broker.",
        "    2. Obtain a real credential from the vendor directly -- never "
        "fabricated, never assumed, never signed up for on the operator's "
        "behalf by this platform's own tooling.",
        f"    3. Set {env_var or '(n/a)'} in a real, untracked .env file or the "
        "process environment (never committed -- see .gitignore).",
        "    4. Run scripts/inspect_provider_raw_response.py with the vendor's "
        "own current, independently-confirmed URL/headers to capture one "
        "real raw response, saved outside this repository.",
        "    5. Check every captured price/size field with "
        "assert_wire_value_is_exact_decimal_string.",
        "    6. Check the captured timestamp field with "
        "assert_wire_timestamp_is_unambiguous_utc.",
        "    7. Only once 1-6 all pass: record a human-authored live-connection "
        "verification note. This project has no automatic mechanism for "
        "step 7, by design -- no code path may treat this provider as more "
        "than 'credential_present_unverified' otherwise.",
    ]
    return "\n".join(lines)
