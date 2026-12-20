const { test, before, after } = require("node:test");
const assert = require("node:assert");
const app = require("../src/server");

let server;
let base;

before(async () => {
  await new Promise((resolve) => {
    server = app.listen(0, resolve);
  });
  base = `http://127.0.0.1:${server.address().port}`;
});

after(() => server.close());

test("health endpoint", async () => {
  const res = await fetch(`${base}/health`);
  assert.strictEqual(res.status, 200);
  assert.strictEqual((await res.json()).status, "ok");
});

test("notify validates and queues", async () => {
  const bad = await fetch(`${base}/notify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ to: "a@example.com" }),
  });
  assert.strictEqual(bad.status, 422);

  const good = await fetch(`${base}/notify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      to: "recruiter@example.com",
      subject: "Test run finished",
      message: "Sample suite passed 22/22 checks.",
    }),
  });
  assert.strictEqual(good.status, 202);
  assert.strictEqual((await good.json()).status, "queued");

  const list = await (await fetch(`${base}/notifications`)).json();
  assert.strictEqual(list.count, 1);
});
