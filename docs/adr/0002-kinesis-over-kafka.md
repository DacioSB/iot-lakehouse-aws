# ADR 2: Kinesis Data Streams instead of MSK/Kafka

Date: 2026-12-27
Status: Accepted

## Context
Sensor events need a streaming buffer that delivers to S3 bronze.
This is an AWS portfolio project with a $10 monthly budget.

## Decision
Use Kinesis Data Streams in on-demand mode, with Firehose to S3.

## Why
- Native integration with Firehose and IAM.
- The portfolio is focused on AWS.
- MSK Serverless costs about $540 a month even when idle.

## Trade-offs accepted
- AWS lock-in.
- Smaller connector ecosystem than Kafka.

## Consequences
The stream bills per hour even when idle (about $29 a month if left
on), so it must be destroyed between sessions.