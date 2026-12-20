"""Django REST Framework endpoints over the pure-Python fraud checks."""

from rest_framework.decorators import api_view
from rest_framework.response import Response

from .checks import fraud_score, validate_transaction
from .ledger import verify_ledger
from .ml_scoring import anomaly_score
from .queueing import InMemoryQueue


@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "app": "Bank Fraud & Debit Card Validation Service"})


@api_view(["POST"])
def validate_transaction_view(request):
    txn = request.data if isinstance(request.data, dict) else {}
    problems = validate_transaction(txn)
    return Response({"valid": not problems, "problems": problems})


@api_view(["POST"])
def fraud_score_view(request):
    txn = request.data if isinstance(request.data, dict) else {}
    problems = validate_transaction(txn)
    rules = fraud_score(txn, recent_count_1h=int(txn.get("recent_count_1h") or 0))
    return Response({
        "valid": not problems,
        "problems": problems,
        "rules": rules,
        "ml": anomaly_score(txn),
    })


@api_view(["POST"])
def verify_ledger_view(request):
    entries = request.data.get("entries", []) if isinstance(request.data, dict) else []
    return Response(verify_ledger(entries))


@api_view(["POST"])
def process_queue_view(request):
    """Demo async pattern: enqueue transactions, process with idempotency + DLQ."""
    transactions = request.data.get("transactions", []) if isinstance(request.data, dict) else []
    queue = InMemoryQueue(max_retries=3)
    for txn in transactions:
        queue.enqueue(txn, idempotency_key=str(txn.get("transaction_id", "")))

    def handler(txn):
        problems = validate_transaction(txn)
        if problems:
            raise ValueError("; ".join(problems))
        return fraud_score(txn)

    summary = queue.process_all(handler)
    return Response({
        **summary,
        "results": queue.results,
        "dead_letter": [
            {"idempotency_key": m["idempotency_key"], "attempts": m["attempts"],
             "last_error": m.get("last_error", "")}
            for m in queue.dead_letter
        ],
        "note": "In-memory queue demo; production would use Redis/SQS/Kafka.",
    })
