import json
from pathlib import Path

from django.test import Client

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
TXNS = json.loads((SAMPLES / "transactions_sample.json").read_text())
client = Client()


def post(path, payload):
    return client.post(path, data=json.dumps(payload), content_type="application/json")


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_validate_and_score_endpoints():
    response = post("/validate-transaction", TXNS[2])
    assert response.json()["valid"] is False

    response = post("/fraud-score", {**TXNS[1], "recent_count_1h": 8})
    body = response.json()
    assert body["rules"]["decision"] == "block"
    assert body["ml"]["available"] is True


def test_ledger_and_queue_endpoints():
    response = post("/verify-ledger", {"entries": [
        {"account_id": "A", "type": "credit", "amount": 500},
        {"account_id": "A", "type": "debit", "amount": 500},
    ]})
    assert response.json()["valid"] is True

    response = post("/process-queue", {"transactions": [TXNS[0], TXNS[0], TXNS[2]]})
    body = response.json()
    assert body["processed"] == 1
    assert body["skipped_duplicates"] == 1
    assert body["dead_lettered"] == 1
