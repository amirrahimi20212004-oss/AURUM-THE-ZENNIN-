# Build context must be the repository root (docker build -f
# infra/docker/core.Dockerfile .), not apps/core/: aurum_core depends on
# aurum-contracts via a relative local path
# (apps/core/pyproject.toml [tool.uv.sources]: "../../packages/contracts"),
# so both apps/core/ and packages/contracts/ must be present, in the same
# relative layout as the repo, for that dependency to resolve.

FROM python:3.12-slim AS builder

RUN pip install --no-cache-dir uv==0.11.*

WORKDIR /repo
COPY packages/contracts /repo/packages/contracts
COPY apps/core /repo/apps/core

WORKDIR /repo/apps/core
RUN uv venv /opt/venv
ENV PATH="/opt/venv/bin:${PATH}"
# Production image: main dependencies only, never the dev/test extra.
RUN uv pip install --python /opt/venv/bin/python .

FROM python:3.12-slim AS runtime

RUN useradd --create-home --uid 1000 aurum
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /repo /repo

# docs/04 §9: application_commit_hash must be "build metadata baked into
# the deployable" — a container has no .git to inspect at runtime, so
# this must be supplied at build time (docker build --build-arg
# AURUM_APPLICATION_COMMIT_HASH=$(git rev-parse HEAD) ...).
ARG AURUM_APPLICATION_COMMIT_HASH=""
ENV AURUM_APPLICATION_COMMIT_HASH=${AURUM_APPLICATION_COMMIT_HASH} \
    PATH="/opt/venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1

WORKDIR /repo/apps/core
USER aurum

EXPOSE 8000
CMD ["aurum-core"]
