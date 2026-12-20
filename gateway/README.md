# Portfolio API Gateway (Node.js / Express)

A small Express service demonstrating the Node.js side of the stack: one
entry point in front of the Python microservices, plus a notification
queue endpoint.

- `GET /health` — health check
- `GET /services` — configured upstream service URLs (env vars)
- `POST /notify` — validate and queue a notification (202 Accepted)
- `GET /notifications` — queued notifications (in-memory demo;
  production: real queue + email/SMS provider)

## Run

```bash
npm install
npm start          # PORT=8080 by default
npm test           # node:test suite
```
