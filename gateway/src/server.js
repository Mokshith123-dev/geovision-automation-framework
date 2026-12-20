// Node.js / Express API gateway + notification service (demo).
//
// In the monorepo architecture this sits in front of the Python services:
// it exposes one entry point, validates notification requests, and queues
// them in memory (production: a real queue + email/SMS provider).
// Upstream service URLs are configured by environment variables; the
// gateway reports them on /services instead of faking proxy success.

const express = require("express");

const app = express();
app.use(express.json());

const notifications = [];
const services = {
  geovision: process.env.GEOVISION_URL || "http://localhost:8000",
  excelValidation: process.env.EXCEL_VALIDATION_URL || "http://localhost:8001",
  aiAssistant: process.env.AI_ASSISTANT_URL || "http://localhost:8002",
  fraudService: process.env.FRAUD_SERVICE_URL || "http://localhost:8003",
};

app.get("/health", (req, res) => {
  res.json({ status: "ok", app: "Portfolio API Gateway (Express demo)" });
});

app.get("/services", (req, res) => {
  res.json({ services, note: "Configured upstream URLs; start each service to use them." });
});

app.post("/notify", (req, res) => {
  const { to, subject, message } = req.body || {};
  if (!to || !subject || !message) {
    return res.status(422).json({ error: "to, subject and message are required" });
  }
  const notification = {
    id: notifications.length + 1,
    to,
    subject,
    message,
    status: "queued",
    queuedAt: new Date().toISOString(),
  };
  notifications.push(notification);
  return res.status(202).json(notification);
});

app.get("/notifications", (req, res) => {
  res.json({ count: notifications.length, notifications });
});

if (require.main === module) {
  const port = process.env.PORT || 8080;
  app.listen(port, () => console.log(`Gateway listening on ${port}`));
}

module.exports = app;
