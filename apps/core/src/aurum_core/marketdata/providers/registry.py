"""In-memory provider registry (Milestone 7 Part B).

Deliberately not database-backed: this is runtime orchestration state
(which providers are wired into this process and their static
metadata/capabilities), not a persisted decision — the *decisions* this
package makes (health transitions, failover events, stream-state
transitions) are what enters the audit trail (`providers.health`/
`.selection`/`.streaming`), not the registry membership itself. Mirrors
`pipeline.strategy_bootstrap.build_strategy_registry`'s own "a plain
mapping the coordinator is constructed with" pattern.
"""

from aurum_core.marketdata.providers.base import RegisteredProvider


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, RegisteredProvider] = {}

    def register(self, provider: RegisteredProvider) -> None:
        provider_id = provider.metadata.provider_id
        existing = self._providers.get(provider_id)
        if existing is not None and existing is not provider:
            raise ValueError(
                f"provider_id {provider_id!r} is already registered with a "
                "different RegisteredProvider instance — re-registering the "
                "same id is only a no-op if it's the identical object"
            )
        self._providers[provider_id] = provider

    def get(self, provider_id: str) -> RegisteredProvider:
        try:
            return self._providers[provider_id]
        except KeyError:
            raise LookupError(f"no provider registered under {provider_id!r}") from None

    def list_providers(self) -> tuple[RegisteredProvider, ...]:
        return tuple(self._providers[key] for key in sorted(self._providers))
