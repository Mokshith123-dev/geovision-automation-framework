# Bank Fraud & Debit Card Validation Service

A Django REST Framework demo of bank fraud checking: transactions are
validated for **missing debit card details**, invalid formats and
duplicates, then scored for fraud risk with transparent rules plus an
optional scikit-learn anomaly model.

> Original portfolio demo with fictional sample data and masked card
> details (last 4 digits only). No company data, no real card numbers.

![Fraud report (sample data)](docs/images/fraud-report.png)

## What it checks

- **Missing debit card details** — `card_last4`, `card_expiry`,
  `cardholder_name`, `bank_name`
- Invalid formats — masked card digits, `MM/YY` expiry (and expired cards),
  amount, email, ISO-8601 timestamp
- Duplicate `transaction_id`
- **Fraud scoring (rules)** — high amount, velocity (transactions/hour),
  unusual hour, country mismatch, online-without-device; every point has a
  named reason; decision = approve / review / block
- **ML anomaly score** — scikit-learn IsolationForest trained on synthetic
  sample transactions, complementing the rules
- **Async pattern demo** — in-memory queue with retries, dead-letter queue
  (DLQ) and idempotency keys (production: Redis/SQS/Kafka)
- **Ledger integrity** — double-entry balance check, negative-balance
  detection, SHA-256 hash-chain tamper detection

## Run

```bash
pip install -r ../requirements.txt
python manage.py runserver 8003

curl -X POST http://localhost:8003/fraud-score \
  -H "Content-Type: application/json" \
  -d '{"transaction_id":"TXN-1","account_id":"ACC-1","amount":75000,
       "currency":"INR","timestamp":"2026-12-15T02:10:00+05:30","hour":2,
       "channel":"online","country":"AE","home_country":"IN",
       "recent_count_1h":8,"card_last4":"9876","card_expiry":"11/27",
       "cardholder_name":"ARJUN K","bank_name":"Example Bank"}'
```

Endpoints: `GET /health`, `POST /validate-transaction`,
`POST /fraud-score`, `POST /verify-ledger`, `POST /process-queue`.

Database: SQLite demo default in `config/settings.py`; point Django at
PostgreSQL/MySQL for a real deployment.

## Tests

```bash
python -m pytest -q tests
```
