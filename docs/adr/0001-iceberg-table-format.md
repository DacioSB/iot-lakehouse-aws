# ADR 1: Apache Iceberg for silver and gold tables

Date: 2026-12-27
Status: Accepted

## Context
Delivery is at-least-once and events can arrive late, so the pipeline
must write into partitions that already hold data, without duplicating
rows or exposing partial results. The schema is also expected to
evolve (v2 adds a metric column).

## Decision
Use Apache Iceberg, with the Glue Data Catalog, for silver and gold.
Bronze stays as raw files.

## Alternatives considered
- Plain Parquet with Glue tables: simpler, but late and duplicate data
  require custom partition rewrites with no atomic commit.
- Delta Lake, Hudi: both also offer transactional tables. Iceberg was
  chosen for its engine-neutral design; no benchmark was run.

## Consequences
Positive:
- Atomic upserts, snapshots, time travel and schema evolution.

Negative:
- Extra metadata to store and understand.
- Frequent small writes accumulate small files.
- Requires maintenance: compaction, snapshot expiry and orphan file
  cleanup.

## Open
How and when maintenance runs (to be decided in Phase 3).