# AWS deployment notes (documented, not deployed)

This portfolio is **not deployed on AWS** — this file documents how it
would map onto AWS services, based on production AWS experience
(ECS, S3, RDS, CloudWatch). Nothing here claims a live deployment.

| Piece | AWS mapping |
|---|---|
| FastAPI / Django / Express services | ECS Fargate services behind an Application Load Balancer, images in ECR |
| PostgreSQL / MySQL | RDS (PostgreSQL/MySQL), credentials in Secrets Manager |
| Sample datasets / tile images / reports | S3 buckets with lifecycle rules |
| Async queue + DLQ | SQS queue with a dead-letter queue; idempotency keys as message deduplication ids |
| Logs / metrics / alarms | CloudWatch Logs, metrics and alarms per service |
| CI/CD | GitHub Actions build/test, then deploy to ECS |
| Analytics | ClickHouse on EC2/ECS, or Athena over S3 exports |

Environment variables already used by the code (`DATABASE_URL`,
`OPENAI_API_KEY`, service URLs in the gateway) map directly onto ECS task
definitions and Secrets Manager entries.
