docker-compose.dev.yml: Postgres+TimescaleDB, Redis, MLflow, Prometheus, Grafana, core, web. Phase 1 ('make up').

## Status (Sprint 1 Milestone 1)

Implemented: `db` (timescale/timescaledb, port 5432), `redis` (port 6379), `core` (built from `infra/docker/core.Dockerfile`, port 8000). `make up` brings up `db`+`redis` and runs migrations, then leaves `core` to be run locally for hot-reload (`docker compose ... up core` runs it containerized instead). MLflow/Prometheus/Grafana and `web` are deliberately not included yet — nothing in this milestone's scope produces experiments, metrics, dashboards, or a frontend for them to serve (research/observability/frontend are later-phase concerns; see the Milestone 1 report for this scope decision).
