"""Seeded sensor simulator. Baselines are rounded from SKAB's anomaly-free file."""

from collections.abc import Iterator
from datetime import datetime, timedelta

import numpy as np

# metric: (baseline, noise std, sensitivity to load)
METRICS = {
    "accel1_rms_g": (0.213, 0.004, 0.010),
    "accel2_rms_g": (0.268, 0.004, 0.010),
    "current_a": (2.40, 0.15, 0.60),
    "pressure_bar": (0.11, 0.15, 0.20),
    "motor_temp_c": (89.5, 0.20, 1.00),
    "fluid_temp_c": (28.5, 0.15, 0.50),
    "voltage_v": (228.6, 5.0, 0.0),
    "flow_lpm": (125.2, 0.8, 3.0),
}

# Offsets at full severity. Each fault moves several related metrics.
FAULTS = {
    "blockage": {"pressure_bar": 0.8, "flow_lpm": -15, "current_a": 0.6, "motor_temp_c": 3},
    "bearing_wear": {"accel1_rms_g": 0.05, "accel2_rms_g": 0.04, "motor_temp_c": 4},
    "cooling_loss": {"fluid_temp_c": 5, "motor_temp_c": 6},
}

CYCLE_S = 600  # one operating (load) cycle


def simulate(
    n_units: int,
    seconds: int,
    start: datetime,
    seed: int = 42,
    fault_rate: float = 0.001,
    fault_len: int = 120,
) -> Iterator[tuple[dict, dict]]:
    """Yield (event, label) pairs at 1 Hz. `start` must be timezone-aware UTC.

    `fault_rate` is the chance per second that a healthy unit starts a fault.
    """
    if start.utcoffset() != timedelta(0):
        raise ValueError("start must be timezone-aware UTC")
    rng = np.random.default_rng(seed)
    phases = rng.uniform(0, 2 * np.pi, n_units)
    active: list[tuple[str, int] | None] = [None] * n_units

    for t in range(seconds):
        ts = (start + timedelta(seconds=t)).isoformat(timespec="milliseconds")
        ts = ts.replace("+00:00", "Z")
        for u in range(n_units):
            if active[u] is None and rng.random() < fault_rate:
                active[u] = (str(rng.choice(list(FAULTS))), t)

            fault, severity = None, 0.0
            if active[u] is not None:
                fault, began = active[u]
                severity = min(1.0, (t - began + 1) / (fault_len / 2))  # gradual onset
                if t - began + 1 >= fault_len:
                    active[u] = None

            load = np.sin(2 * np.pi * t / CYCLE_S + phases[u])
            event = {"schema_version": 1, "sensor_id": f"sim-{u:03d}", "event_ts": ts}
            for name, (base, noise, gain) in METRICS.items():
                value = base + gain * load + rng.normal(0, noise)
                value += severity * FAULTS.get(fault, {}).get(name, 0.0)
                event[name] = round(float(value), 4)

            label = {
                "sensor_id": event["sensor_id"],
                "event_ts": ts,
                "is_anomaly": int(fault is not None),
                "fault_type": fault,
            }
            yield event, label
