# ADR 3: Step Functions instead of Airflow

Date: 2026-12-27
Status: Accepted

## Context
The batch part runs bronze to silver, a quality gate, scoring and a
warehouse load, on a schedule.

## Decision
Use Step Functions, triggered by EventBridge.

## Why
- Native integration with AWS services.
- The pipeline is simple and mostly linear.
- Nothing to host or operate.

## Trade-offs accepted
- AWS lock-in.
- Workflows are defined in JSON, not Python.

## Consequences
Retries, failure handling and the quality-gate branch live in the
state machine definition. Revisit if dependencies or backfills become
complex.