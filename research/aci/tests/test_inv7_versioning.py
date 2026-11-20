"""INV-7 versioning: every record carries its version; a consumer refuses mixed-version inputs."""
import pytest

from aci.coordinator import Coordinator, VersionMismatch, assert_single_version
from aci.store import FactStore
from aci.stream import SessionStatsStream
from fixtures import bars, end_time


def test_mixed_versions_refused(tmp_path):
    facts = bars()
    st = FactStore()
    st.extend(facts)
    a = Coordinator(st, SessionStatsStream(alpha=0.2), tmp_path)
    b = Coordinator(st, SessionStatsStream(alpha=0.3), tmp_path)
    a.advance(end_time(facts))
    b.advance(end_time(facts))
    assert assert_single_version(a.records()) == a.stream.version
    assert all(r["version"] == a.stream.version for r in a.records())
    with pytest.raises(VersionMismatch):
        assert_single_version(a.records()[:5] + b.records()[:5])
