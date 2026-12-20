import json
from pathlib import Path

from fraud.checks import fraud_score, validate_transaction
from fraud.ledger import build_chain, verify_ledger
from fraud.ml_scoring import anomaly_score
from fraud.queueing import InMemoryQueue

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
TXNS = json.loads((SAMPLES / "transactions_sample.json").read_text())


def test_normal_transaction_is_valid_and_approved():
    assert validate_transaction(TXNS[0]) == []
    result = fraud_score(TXNS[0])
    assert result["decision"] == "approve"
    assert result["score"] < 35


def test_suspicious_transaction_scores_high():
    result = fraud_score(TXNS[1], recent_count_1h=8)
    assert result["score"] >= 70
    assert result["decision"] == "block"
    assert any("high amount" in r for r in result["reasons"])


def test_missing_debit_card_details_are_flagged():
    problems = validate_transaction(TXNS[2])
    assert any("card_last4" in p for p in problems)
    assert any("bank_name" in p for p in problems)
    result = fraud_score(TXNS[2])
    assert any("missing debit card details" in r for r in result["reasons"])


def test_duplicate_and_bad_formats():
    txn = dict(TXNS[0], card_last4="12", card_expiry="13/99", amount=-5)
    problems = validate_transaction(txn, seen_ids={"TXN-9001"})
    joined = " ".join(problems)
    assert "duplicate" in joined
    assert "4 digits" in joined
    assert "greater than zero" in joined


def test_ml_anomaly_score_runs():
    result = anomaly_score(TXNS[1])
    assert result["available"] is True
    assert 0 <= result["anomaly_score"] <= 100


def test_queue_idempotency_and_dlq():
    queue = InMemoryQueue(max_retries=2)
    queue.enqueue({"transaction_id": "A"}, "A")
    queue.enqueue({"transaction_id": "A"}, "A")          # duplicate delivery
    queue.enqueue({"transaction_id": "B", "bad": True}, "B")

    def handler(txn):
        if txn.get("bad"):
            raise ValueError("invalid transaction")
        return {"ok": True}

    summary = queue.process_all(handler)
    assert summary["processed"] == 1
    assert summary["skipped_duplicates"] == 1
    assert summary["dead_lettered"] == 1
    assert queue.dead_letter[0]["attempts"] == 2


def test_ledger_balances_and_hash_chain():
    entries = build_chain([
        {"account_id": "SYSTEM-FUNDING", "type": "debit", "amount": 1000},
        {"account_id": "ACC-1", "type": "credit", "amount": 1000},
        {"account_id": "ACC-1", "type": "debit", "amount": 400},
        {"account_id": "ACC-2", "type": "credit", "amount": 400},
    ])
    # debits 1400, credits 1400 -> balanced overall
    report = verify_ledger(entries)
    assert report["valid"] is True

    tampered = [dict(e) for e in entries]
    tampered[1]["amount"] = 999
    assert verify_ledger(tampered)["valid"] is False
