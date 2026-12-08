import sys
from pathlib import Path

import pytest

RESEARCH = Path(__file__).resolve().parents[2]
for p in (RESEARCH, RESEARCH / "mbil"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from sui1 import guards as G  # noqa: E402  (frozen GMI-1 data-isolation hook, reused)


@pytest.fixture(autouse=True)
def no_market_data():
    """Every ACI test runs with the GMI-1 isolation hook: any open() under /home/user/aurum_data is refused."""
    G.start_isolation()
    yield
    assert G.stop_isolation() == []
