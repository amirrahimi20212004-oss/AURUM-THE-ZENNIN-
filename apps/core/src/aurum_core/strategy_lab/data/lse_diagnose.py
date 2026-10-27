"""London Strategic Edge credential and endpoint diagnosis (directive §12).

**Superseded for the current API (2026-10-27):** this probes the retired
`/vault` generation on `api.londonstrategicedge.com`, which now answers 410.
LSE Data 3.0 lives at `https://download.londonstrategicedge.com/v3`; use
`apps/core/scripts/lse_v3_sync.py diagnose` (docs/86 §0). Kept because it
still answers the env-vs-config key-precedence question for `lse-data` 0.x.

Run on the machine that holds the key:

    python -m aurum_core.strategy_lab lse-diagnose

It answers, without ever printing, logging or writing the key:

1. **Which credential would be used, and from where.** The `lse-data`
   CLI (0.14.0) reads `LSE_API_KEY` from the environment *first* and
   only falls back to `~/.lse/config.json` (written by `lse auth`). A
   stale key exported in a shell profile therefore silently overrides a
   freshly saved one — a classic cause of "api key inactive" after a key
   was regenerated. This reports both sources, whether they differ, and
   which one wins.
2. **What the vendor says.** One request per endpoint, reporting the
   HTTP status, the vendor's own error text, and the `Deprecation` /
   `Link` headers. Observed from the P835 build session on 2026-10-25:
   every `/vault/*`, `/iso/*` and `/v1/*` path returns **410 Gone** with
   `Deprecation: true` and `Link: <https://londonstrategicedge.com/docs/
   api>; rel="successor-version"` — the API generation that both
   `lse-data` 0.14.0 and Aurum's `dataset_vendor_lse` call has been
   retired, independently of any key problem.

Nothing here retries, regenerates keys, or tries alternative auth
schemes against the vendor: it observes and reports.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

BASE = "https://api.londonstrategicedge.com"
PROBES = (
    "/vault/meta",
    "/vault/catalog",
    "/vault/candles?symbol=XAU/USD&timeframe=1d&limit=1&order=desc",
)
CONFIG_PATH = Path.home() / ".lse" / "config.json"


@dataclass(slots=True)
class KeySource:
    name: str
    present: bool
    looks_like_lse_key: bool
    length: int


@dataclass(slots=True)
class Diagnosis:
    sources: list[KeySource] = field(default_factory=list)
    winning_source: str | None = None
    sources_differ: bool | None = None
    probes: list[dict[str, object]] = field(default_factory=list)
    conclusions: list[str] = field(default_factory=list)


def _describe(name: str, key: str | None) -> KeySource:
    key = (key or "").strip()
    return KeySource(name, bool(key), key.startswith(("lse_live_", "lse_")), len(key))


def _config_key(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        value = json.loads(path.read_text()).get("api_key")
    except (OSError, ValueError):
        return None
    return str(value) if value else None


def probe(path: str, key: str, *, timeout: float = 20.0) -> dict[str, object]:
    request = urllib.request.Request(
        BASE + path, headers={"x-api-key": key, "User-Agent": "aurum-lse-diagnose/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status, headers, body = (
                response.status,
                response.headers,
                response.read(400),
            )
    except urllib.error.HTTPError as exc:
        status, headers, body = exc.code, exc.headers, exc.read(400)
    except OSError as exc:
        return {"path": path, "status": 0, "error": f"transport: {exc}"}
    text = body.decode("utf-8", "replace")
    if key and key in text:  # never echo a key back, even if a server did
        text = text.replace(key, "<redacted>")
    return {
        "path": path,
        "status": status,
        "body": text[:300],
        "deprecation": headers.get("Deprecation") if headers else None,
        "link": headers.get("Link") if headers else None,
    }


def diagnose(
    *,
    environ: dict[str, str] | None = None,
    config_path: Path = CONFIG_PATH,
    network: bool = True,
) -> Diagnosis:
    env = environ if environ is not None else dict(os.environ)
    env_key = env.get("LSE_API_KEY")
    aurum_key = env.get("AURUM_MARKETDATA_LSE_API_KEY")
    cfg_key = _config_key(config_path)
    d = Diagnosis(
        sources=[
            _describe("env:LSE_API_KEY", env_key),
            _describe(f"file:{config_path}", cfg_key),
            _describe("env:AURUM_MARKETDATA_LSE_API_KEY", aurum_key),
        ]
    )
    winner = env_key or cfg_key
    d.winning_source = (
        "env:LSE_API_KEY" if env_key else (f"file:{config_path}" if cfg_key else None)
    )
    if env_key and cfg_key:
        d.sources_differ = env_key.strip() != cfg_key.strip()
        if d.sources_differ:
            d.conclusions.append(
                "LSE_API_KEY in the environment differs from the key saved by `lse auth`, and the "
                "environment wins. If you regenerated the key and saved it with `lse auth`, the old "
                "exported key is still being sent. Remove the export (check ~/.zshrc, ~/.zprofile, "
                "~/.bash_profile) or update it."
            )
    if aurum_key and winner and aurum_key.strip() != winner.strip():
        d.conclusions.append(
            "AURUM_MARKETDATA_LSE_API_KEY (Aurum's own adapter) differs from the lse-data key."
        )
    if winner is None:
        d.conclusions.append("No LSE key found in LSE_API_KEY or ~/.lse/config.json.")
        return d
    if not network:
        return d
    for path in PROBES:
        d.probes.append(probe(path, winner))
    statuses = {p["status"] for p in d.probes}
    bodies = " ".join(str(p.get("body", "")) for p in d.probes).lower()
    if 410 in statuses:
        link = next((p.get("link") for p in d.probes if p.get("link")), None)
        d.conclusions.append(
            "The /vault API used by lse-data 0.14.0 and by Aurum's adapters is retired (HTTP 410"
            f"{', successor documented at ' + str(link) if link else ''}). No key can fix this; the "
            "adapters must be ported to the new API once its documentation is available."
        )
    if "inactive" in bodies:
        d.conclusions.append(
            "The vendor reports the key as inactive: activation is a provider-side state (account "
            "verification, plan, or a revoked key). Check the key's status in the provider dashboard; "
            "regenerating repeatedly will not help if the account itself is inactive."
        )
    if 401 in statuses or 403 in statuses:
        d.conclusions.append(
            "The vendor rejected the credential on at least one live endpoint."
        )
    if statuses == {200}:
        d.conclusions.append("All probes succeeded.")
    return d


def render(d: Diagnosis) -> str:
    lines = ["London Strategic Edge diagnosis (the key itself is never shown)", ""]
    for s in d.sources:
        lines.append(
            f"  {s.name:<42} present={s.present} lse-format={s.looks_like_lse_key} length={s.length}"
        )
    lines.append(f"  winning source (lse-data CLI precedence): {d.winning_source}")
    if d.sources_differ is not None:
        lines.append(f"  env key and saved key differ: {d.sources_differ}")
    lines.append("")
    for p in d.probes:
        lines.append(f"  {p['status']}  {p['path']}")
        if p.get("body"):
            lines.append(f"       body: {p['body']}")
        if p.get("deprecation") or p.get("link"):
            lines.append(
                f"       deprecation={p.get('deprecation')} link={p.get('link')}"
            )
    lines.append("")
    lines += [f"  - {c}" for c in d.conclusions] or ["  - no conclusion"]
    return "\n".join(lines)
