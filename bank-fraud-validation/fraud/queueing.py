"""Async processing pattern demo: queue + retries + DLQ + idempotency.

This is an in-memory demonstration of the pattern (clearly labelled):
in production the same interfaces would sit on Redis/SQS/Kafka.
- Every message carries an idempotency key; re-delivery of a processed
  key is skipped, so a transaction is never charged/checked twice.
- Failed messages retry up to ``max_retries`` then move to the
  dead-letter queue (DLQ) for inspection instead of being lost.
"""

from __future__ import annotations

from collections import deque
from typing import Callable


class InMemoryQueue:
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self.pending: deque[dict] = deque()
        self.dead_letter: list[dict] = []
        self.processed_keys: set[str] = set()
        self.results: list[dict] = []

    def enqueue(self, payload: dict, idempotency_key: str) -> dict:
        message = {"payload": payload, "idempotency_key": idempotency_key, "attempts": 0}
        self.pending.append(message)
        return {"queued": True, "idempotency_key": idempotency_key}

    def process_all(self, handler: Callable[[dict], dict]) -> dict:
        processed = skipped = dead = 0
        while self.pending:
            message = self.pending.popleft()
            key = message["idempotency_key"]
            if key in self.processed_keys:
                skipped += 1
                continue
            try:
                result = handler(message["payload"])
            except Exception as exc:  # retry, then DLQ
                message["attempts"] += 1
                message["last_error"] = str(exc)
                if message["attempts"] >= self.max_retries:
                    self.dead_letter.append(message)
                    dead += 1
                else:
                    self.pending.append(message)
                continue
            self.processed_keys.add(key)
            self.results.append({"idempotency_key": key, "result": result})
            processed += 1
        return {
            "processed": processed,
            "skipped_duplicates": skipped,
            "dead_lettered": dead,
            "dlq_size": len(self.dead_letter),
        }
