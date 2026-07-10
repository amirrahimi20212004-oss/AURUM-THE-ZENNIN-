Dockerfiles (core, web). Phase 1.

## Status (Sprint 1 Milestone 1)

`core.Dockerfile` implemented: multi-stage (builder + runtime), non-root user, build context must be the repo root (spans `apps/core/` and `packages/contracts/` since aurum-contracts is a local path dependency) — see the file's own header comment for the exact `docker build` invocation. `application_commit_hash` is a build ARG (docs/04 §9: "build metadata baked into the deployable" — a container has no `.git` to inspect at runtime). `web.Dockerfile` not implemented — `apps/web` is a Phase 6 deliverable.
