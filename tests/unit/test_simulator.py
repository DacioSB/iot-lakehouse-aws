from datetime import UTC, datetime

import numpy as np
import pytest

from simulator import METRICS, simulate

START = datetime(2026, 1, 1, tzinfo=UTC)


def run(**kwargs):
    return list(simulate(**{"n_units": 2, "seconds": 300, "start": START} | kwargs))


def test_same_seed_same_output():
    assert run(seed=7) == run(seed=7)
    assert run(seed=7) != run(seed=8)


def test_event_matches_contract():
    event, label = run()[0]
    assert set(event) == {"schema_version", "sensor_id", "event_ts", *METRICS}
    assert event["sensor_id"] == "sim-000"
    assert event["event_ts"] == "2026-01-01T00:00:00.000Z"
    assert "is_anomaly" not in event and label["is_anomaly"] in (0, 1)


def test_dedupe_key_is_unique():
    keys = [(e["sensor_id"], e["event_ts"]) for e, _ in run()]
    assert len(keys) == len(set(keys)) == 600


def test_no_faults_when_rate_is_zero():
    assert not any(label["is_anomaly"] for _, label in run(fault_rate=0))


def test_blockage_moves_pressure_and_flow_together():
    rows = run(n_units=10, seconds=1200, fault_rate=0.005)

    def mean(metric, fault):
        return np.mean([e[metric] for e, lab in rows if lab["fault_type"] == fault])

    assert mean("pressure_bar", "blockage") > mean("pressure_bar", None) + 0.3
    assert mean("flow_lpm", "blockage") < mean("flow_lpm", None) - 5


def test_naive_start_is_rejected():
    with pytest.raises(ValueError):
        run(start=datetime(2026, 1, 1))
