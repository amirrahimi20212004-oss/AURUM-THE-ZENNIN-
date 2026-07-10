"""Application commit hash for the reproducibility fingerprint (docs/04
§9: "build metadata baked into the deployable").

A real Docker build should bake this in via `AURUM_APPLICATION_COMMIT_HASH`
(set from a build ARG) — a container has no `.git` directory to inspect.
For local dev/test, running `git rev-parse HEAD` reflects the actual
current commit exactly, with no fabrication. If neither source is
available, this raises rather than returning a fake placeholder like
"unknown" — `application_commit_hash` is a mandatory fingerprint field
(docs/04 §9); silently supplying a fake value would violate docs/02 P-11
(no fabricated data) in spirit.
"""

import os
import subprocess

_ENV_VAR = "AURUM_APPLICATION_COMMIT_HASH"


def get_application_commit_hash() -> str:
    from_env = os.environ.get(_ENV_VAR)
    if from_env:
        return from_env
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(
            f"cannot determine application_commit_hash: neither {_ENV_VAR} is set "
            "nor is `git rev-parse HEAD` available"
        ) from exc
    return result.stdout.strip()
