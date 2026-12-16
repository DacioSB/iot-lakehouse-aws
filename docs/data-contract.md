
# Data contract — sensor telemetry, schema v1

**Status:** agreed 2026-12-16 · **Owner:** Dacio
**Enforced by:** producer (shape and key), Phase 3 Glue job + DQDL (values)
**Supersedes:** the five-metric draft (`temperature_c`, `pressure_bar`, `vibration_rms`, `current_a`, `flow_lpm`). Nothing was written under the old shape, so there is no migration.

## 1. Scope

One record = one timestamped reading from one unit. Records travel as JSON over Kinesis, are buffered by Firehose into bronze, and are promoted into the Iceberg silver table by the Phase 3 Glue job.

Two producers emit this identical shape:

| Source | `sensor_id` example | What it is |
|---|---|---|
| Simulator | `sim-017` | seeded numpy generator, 1 Hz, injected faults |
| SKAB adapter | `skab-valve1-01` | one SKAB experiment file per `sensor_id`, timestamps shifted to "now" |

Downstream code (silver, DQ, features, scoring, marts) never branches on the source. Only the `sensor_id` prefix distinguishes them, and only reporting reads it.

## 2. Event

```json
{
  "schema_version": 1,
  "sensor_id": "skab-valve1-01",
  "event_ts": "2026-12-16T09:14:33.000Z",
  "accel1_rms_g": 0.0270797,
  "accel2_rms_g": 0.039615,
  "current_a": 0.871339,
  "pressure_bar": 0.054711,
  "motor_temp_c": 75.4955,
  "fluid_temp_c": 25.8338,
  "voltage_v": 244.091,
  "flow_lpm": 32.0
}
```

These values are the first row of SKAB `data/valve1/1.csv`, with the timestamp shifted. They are real readings — use them as a test fixture.

## 3. Fields

| Field | Type | Unit | Null | SKAB column | Notes |
|---|---|---|---|---|---|
| `schema_version` | int | — | no | — | `1` today |
| `sensor_id` | string | — | no | derived from path | Kinesis partition key; prefix is the source |
| `event_ts` | timestamp | UTC | no | `datetime` | measurement time, not arrival time. ISO-8601, milliseconds, `Z` |
| `accel1_rms_g` | double | g (RMS) | yes | `Accelerometer1RMS` | vibration acceleration |
| `accel2_rms_g` | double | g (RMS) | yes | `Accelerometer2RMS` | second accelerometer; channel orientation is undocumented |
| `current_a` | double | A | yes | `Current` | motor amperage |
| `pressure_bar` | double | bar | yes | `Pressure` | loop pressure after the pump |
| `motor_temp_c` | double | °C | yes | `Temperature` | engine body temperature |
| `fluid_temp_c` | double | °C | yes | `Thermocouple` | circulating fluid temperature |
| `voltage_v` | double | V | yes | `Voltage` | motor voltage; note it oscillates over a wide band |
| `flow_lpm` | double | L/min | yes | `Volume Flow RateRMS` | circulation flow rate |

No unit conversion is required in either emitter: SKAB's units are already these.

## 4. Semantics

- **Dedupe key:** `(sensor_id, event_ts)`. Not a surrogate ID — the pair is the identity of a reading.
- **Delivery is at-least-once.** Kinesis and Firehose both retry. Duplicates are normal production traffic, not only injected ones.
- **Ordering is not guaranteed** and events can arrive late. Bronze is partitioned by *arrival* time; silver is partitioned by *event* time. Bronze partitions therefore never contradict a late arrival; silver does, which is why the silver write must be an Iceberg merge/upsert on the key rather than an append.
- **Metric columns are nullable** — a dropped reading is legal data. Null `sensor_id` or `event_ts` is not data; those records are quarantined.
- **Timestamps are always UTC.** A naive source timestamp (SKAB's `datetime` has no zone) is interpreted as UTC by the adapter, then shifted. The contract never carries a naive timestamp.

## 5. Who validates what

| Concern | Enforced at | Consequence |
|---|---|---|
| Field presence, types, key not null | producer + Glue job | quarantine |
| Per-metric value ranges | DQDL (Phase 3) | quarantine |
| Uniqueness of `(sensor_id, event_ts)` | silver merge | duplicate dropped |
| Freshness | DQDL (Phase 3) | alert, not quarantine |
| Row-count sanity | DQDL (Phase 3) | stop or warn, per rule |

Ranges are **deliberately not fixed here.** They are derived in Phase 3 from `anomaly-free.csv` (9,405 rows) plus simulator output, then committed to the DQDL ruleset. Two guidelines for that step:

1. Range rules must pass nulls through — a null metric is legal, a null key is not.
2. Never put a completeness rule on a column that only one source can emit (see §6, v2), or every SKAB row fails the gate.

## 6. Versioning

- **Additive only.** A new metric column must be nullable and bumps `schema_version`.
- **Renames and type changes are breaking** and require a new contract plus a migration plan.
- **v2 (planned):** adds one simulator-only metric (candidate: `motor_rpm`). SKAB rows carry `null` for it. This is the point of the exercise — it demonstrates Iceberg schema evolution on a table that already has history, which only works because the column arrives nullable.

## 7. Labels (evaluation only)

Ground truth is **not** in the event stream. It lives in a sidecar file, one per emission run:

| Column | Type | Source |
|---|---|---|
| `sensor_id` | string | — |
| `event_ts` | timestamp | after the same shift applied to events |
| `is_anomaly` | int (0/1) | SKAB `anomaly`; simulator fault interval |
| `fault_type` | string | SKAB folder name (`valve1`, `valve2`, `other`); simulator fault kind |
| `changepoint` | int (0/1) | SKAB `changepoint`. Optional but nearly free |

Only the Phase 4 evaluation job reads this file. The feature pipeline must never see it — a join on `(sensor_id, event_ts)` before scoring is label leakage and invalidates every metric in the write-up.

`changepoint` is worth keeping: it lets the report say *how many seconds* after the fault onset detection fired, which is a more useful result than point-wise F1 alone.

## 8. Source quirks (verified 2026-12-16)

- SKAB v0.9 = 35 files: `anomaly-free/anomaly-free.csv`, `valve1/1..16`, `valve2/1..4`, `other/1..14`. One anomaly per file.
- Delimiter is `;`. Datetime is `YYYY-MM-DD hh:mm:ss`, naive, 1 Hz.
- The SKAB README calls the flow channel `RateRMS`; the actual CSV header is `Volume Flow RateRMS`. Map the header, not the README.
- License GPL v3.0 — fetch at run time, never commit the data.
- Published baseline for reference: Isolation Forest scores F1 0.29 / MAR 82.89% on the SKAB outlier leaderboard, and second place on the changepoint board. A weak point-wise score is expected, not a bug in this project.
