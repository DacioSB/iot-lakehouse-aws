# Architecture

```mermaid
flowchart LR
  SIM[Simulator] --> P[Producer]
  SKAB[SKAB adapter] --> P
  P --> K[Kinesis] --> F[Firehose] --> B[(S3 bronze)]
  B --> J1[Glue: clean + dedupe] --> S[(Silver, Iceberg)]
  S --> DQ{DQDL gate}
  DQ -- fail --> Q[(Quarantine)]
  DQ -- pass --> J2[Features + Isolation Forest] --> G[(Gold, Iceberg)]
  G --> R[Redshift Serverless] --> GF[Grafana]
```

Step Functions and EventBridge orchestrate the batch steps.
CloudWatch and SNS monitor. Terraform and GitHub Actions deploy.