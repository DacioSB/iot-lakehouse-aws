# Data contract: sensor telemetry, schema v1

## Event (JSON, one record per Kinesis record)

```json
{
  "schema_version": 1,
  "sensor_id": "skab-valve1-0",
  "event_ts": "2026-12-27T10:30:00.000Z",
  "accel1_rms_g": 0.0266,
  "accel2_rms_g": 0.0401,
  "current_a": 1.33,
  "pressure_bar": 0.055,
  "motor_temp_c": 79.34,
  "fluid_temp_c": 26.02,
  "voltage_v": 233.06,
  "flow_lpm": 32.0
}
```

| Field | Type | Nullable | SKAB column |
|---|---|---|---|
| schema_version | int | no | |
| sensor_id | string | no | from file path |
| event_ts | timestamp, UTC | no | datetime (shifted) |
| accel1_rms_g | double | yes | Accelerometer1RMS |
| accel2_rms_g | double | yes | Accelerometer2RMS |
| current_a | double | yes | Current |
| pressure_bar | double | yes | Pressure |
| motor_temp_c | double | yes | Temperature |
| fluid_temp_c | double | yes | Thermocouple |
| voltage_v | double | yes | Voltage |
| flow_lpm | double | yes | Volume Flow RateRMS |

## Sources
- `sensor_id` prefix gives the source: `sim-*` or `skab-*`.
- Both sources emit this same schema.
- SKAB timestamps are shifted to the present, keeping the spacing
  between rows.

## Semantics
- Dedupe key: `(sensor_id, event_ts)`.
- Delivery is at-least-once, so duplicates are expected.
- Ordering is not guaranteed and events can arrive late. Bronze is
  partitioned by arrival time, silver by event time.
- Null metrics are legal. Null `sensor_id` or `event_ts` are quarantined.
- Metric ranges are enforced in the DQDL ruleset (Phase 3).

## Versioning
- A new nullable metric column bumps `schema_version`. v2 (planned)
  adds one, to exercise Iceberg schema evolution.
- Renames and type changes are breaking and need a new contract.

## Labels (evaluation only)
Not part of the event. A sidecar keyed by `(sensor_id, event_ts)` holds
`is_anomaly` and `fault_type`. Only the evaluation job reads it.