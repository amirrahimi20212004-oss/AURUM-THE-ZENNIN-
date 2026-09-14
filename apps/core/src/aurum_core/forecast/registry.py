"""The registry port, and an in-memory reference implementation.

**Why the port is abstract.** Persisting to Postgres would mean importing
SQLAlchemy and defining ORM rows, and every module that does so in this
repository has ended up with its own `Base`, `get_engine` and
`session_scope` — thirty copies of each across the codebase. A leaf that
imports nothing cannot acquire that problem. The storage-backed
implementation belongs in whichever module owns the schema; this file
defines the contract it must satisfy and the invariants it must enforce.

**Three invariants that cannot be enforced by the record types alone**,
because each needs to see more than one record at once:

* A resolution may not be recorded before the forecast's `resolves_at`.
  Resolving early means the outcome was read before the forecast was due,
  which is look-ahead wearing a resolution's shape.
* A score may not be written by the forecast's own producer.
* A forecast id is immutable: re-recording the same id is a no-op, and
  recording a *different* forecast under an existing id is refused.

**Unresolvable is counted, never dropped.** `unresolved_after` exists so
that the population of forecasts that never resolved is queryable. A
registry that cannot report its own dead forecasts is the survivorship
bias of KF-009 rebuilt in the platform's own storage.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from aurum_core.forecast.models import (
    Forecast,
    ForecastInvariantError,
    Resolution,
    Score,
)


class RegistryError(ValueError):
    """A write was refused because it would break a lifecycle invariant."""


class ForecastRegistry(Protocol):
    """The contract any storage-backed registry must satisfy."""

    def record_forecast(self, forecast: Forecast) -> None: ...

    def record_resolution(self, resolution: Resolution, *, now: datetime) -> None: ...

    def record_score(self, score: Score) -> None: ...

    def get_forecast(self, forecast_id: str) -> Forecast | None: ...

    def get_resolution(self, forecast_id: str) -> Resolution | None: ...

    def scores_for(self, forecast_id: str) -> tuple[Score, ...]: ...

    def all_forecasts(self) -> tuple[Forecast, ...]: ...

    def due_for_resolution(self, *, now: datetime) -> tuple[Forecast, ...]: ...

    def dead_forecasts(self, *, now: datetime) -> tuple[Forecast, ...]: ...


class InMemoryForecastRegistry:
    """Reference implementation. Enforces every invariant the port names.

    Intended for tests and for the loop proof that establishes the
    forecast → resolution → score path runs end to end before any
    storage-backed version is written. Not durable, deliberately.
    """

    def __init__(self) -> None:
        self._forecasts: dict[str, Forecast] = {}
        self._resolutions: dict[str, Resolution] = {}
        self._scores: dict[str, list[Score]] = {}

    def record_forecast(self, forecast: Forecast) -> None:
        existing = self._forecasts.get(forecast.forecast_id)
        if existing is not None:
            if existing != forecast:
                raise RegistryError(
                    f"forecast id {forecast.forecast_id} already holds a different "
                    "forecast; ids are content hashes, so this means the hash inputs "
                    "and the record have diverged"
                )
            return  # idempotent re-emission
        self._forecasts[forecast.forecast_id] = forecast

    def record_resolution(self, resolution: Resolution, *, now: datetime) -> None:
        forecast = self._forecasts.get(resolution.forecast_id)
        if forecast is None:
            raise RegistryError(
                f"no forecast {resolution.forecast_id}; a resolution cannot precede "
                "the claim it resolves"
            )
        if now < forecast.resolves_at:
            raise RegistryError(
                f"resolution recorded at {now.isoformat()} but the forecast is not due "
                f"until {forecast.resolves_at.isoformat()}; resolving early reads the "
                "outcome before the forecast was checkable"
            )
        if resolution.forecast_id in self._resolutions:
            raise RegistryError(
                f"forecast {resolution.forecast_id} is already resolved; resolutions "
                "are append-only and a second one would silently replace the first"
            )
        if resolution.outcome == "resolved":
            observed = resolution.observed_outcome or ""
            if observed not in forecast.probabilities:
                raise ForecastInvariantError(
                    f"observed outcome {observed!r} is not one the forecast covered "
                    f"({sorted(forecast.probabilities)})"
                )
        self._resolutions[resolution.forecast_id] = resolution

    def record_score(self, score: Score) -> None:
        forecast = self._forecasts.get(score.forecast_id)
        if forecast is None:
            raise RegistryError(f"no forecast {score.forecast_id} to score")
        if score.forecast_id not in self._resolutions:
            raise RegistryError(
                f"forecast {score.forecast_id} is unresolved; scoring it would grade "
                "a claim whose outcome is not yet known"
            )
        if score.scorer == forecast.producer:
            raise RegistryError(
                f"scorer {score.scorer!r} is the forecast's own producer; a forecaster "
                "that writes its own score is not being measured"
            )
        self._scores.setdefault(score.forecast_id, []).append(score)

    def get_forecast(self, forecast_id: str) -> Forecast | None:
        return self._forecasts.get(forecast_id)

    def get_resolution(self, forecast_id: str) -> Resolution | None:
        return self._resolutions.get(forecast_id)

    def scores_for(self, forecast_id: str) -> tuple[Score, ...]:
        return tuple(self._scores.get(forecast_id, ()))

    def all_forecasts(self) -> tuple[Forecast, ...]:
        """Every recorded forecast. Exists so callers never reach into private
        state to count what they produced — a script that does is a script that
        breaks when storage moves behind the port."""
        return tuple(self._forecasts.values())

    def due_for_resolution(self, *, now: datetime) -> tuple[Forecast, ...]:
        """Forecasts past `resolves_at` with no resolution yet — the resolver's work queue."""
        return tuple(
            f
            for f in self._forecasts.values()
            if f.resolves_at <= now and f.forecast_id not in self._resolutions
        )

    def dead_forecasts(self, *, now: datetime) -> tuple[Forecast, ...]:
        """Forecasts that resolved but were never scored, plus unresolvable ones.

        **This is the query M97 existed to make possible.** A dead forecast
        is one produced but never carried through to calibration; before
        this module there was no record type that could even represent the
        question.
        """
        dead: list[Forecast] = []
        for forecast_id, forecast in self._forecasts.items():
            resolution = self._resolutions.get(forecast_id)
            if resolution is None:
                continue
            if resolution.outcome == "unresolvable" or not self._scores.get(
                forecast_id
            ):
                dead.append(forecast)
        return tuple(dead)
