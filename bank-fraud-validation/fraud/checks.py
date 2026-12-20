"""Transaction / debit-card validation and rules-based fraud scoring.

Sample-data demo inspired by bank fraud-checking work (e.g. records with
missing debit card details). Card data here is masked/sample only
(last 4 digits); never put real card numbers in a demo or logs.
"""

from __future__ import annotations

import re
from datetime import datetime

REQUIRED_CARD_FIELDS = ["card_last4", "card_expiry", "cardholder_name", "bank_name"]
REQUIRED_TXN_FIELDS = ["transaction_id", "account_id", "amount", "currency", "timestamp"]
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_transaction(txn: dict, seen_ids: set[str] | None = None) -> list[str]:
    """Return a list of validation problems (empty = valid)."""
    problems: list[str] = []
    seen_ids = seen_ids or set()

    for field in REQUIRED_TXN_FIELDS + REQUIRED_CARD_FIELDS:
        if txn.get(field) in (None, ""):
            problems.append(f"missing required field: {field}")

    txn_id = str(txn.get("transaction_id", ""))
    if txn_id and txn_id in seen_ids:
        problems.append(f"duplicate transaction_id: {txn_id}")

    last4 = str(txn.get("card_last4", ""))
    if last4 and not re.fullmatch(r"\d{4}", last4):
        problems.append("card_last4 must be exactly 4 digits (masked card only)")

    expiry = str(txn.get("card_expiry", ""))
    if expiry:
        try:
            exp = datetime.strptime(expiry, "%m/%y")
            if exp < datetime.now().replace(day=1):
                problems.append(f"card expired: {expiry}")
        except ValueError:
            problems.append(f"card_expiry must be MM/YY: {expiry}")

    amount = txn.get("amount")
    if amount not in (None, ""):
        try:
            if float(amount) <= 0:
                problems.append("amount must be greater than zero")
        except (TypeError, ValueError):
            problems.append(f"amount is not a number: {amount}")

    email = str(txn.get("customer_email", ""))
    if email and not _EMAIL_RE.match(email):
        problems.append(f"invalid customer_email: {email}")

    timestamp = str(txn.get("timestamp", ""))
    if timestamp:
        try:
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            problems.append(f"timestamp must be ISO-8601: {timestamp}")

    return problems


def fraud_score(txn: dict, recent_count_1h: int = 0) -> dict:
    """Transparent rules-based fraud score 0..100 with reasons.

    Rules are deliberately explainable — each point is traceable to a
    named signal, which is how a reviewer would want to see it.
    """
    score = 0
    reasons: list[str] = []

    missing_card = [f for f in REQUIRED_CARD_FIELDS if txn.get(f) in (None, "")]
    if missing_card:
        score += 15 * len(missing_card)
        reasons.append(f"missing debit card details: {', '.join(missing_card)}")

    try:
        amount = float(txn.get("amount") or 0)
    except (TypeError, ValueError):
        amount = 0
    if amount >= 100000:
        score += 30
        reasons.append("very high amount (>= 100000)")
    elif amount >= 50000:
        score += 20
        reasons.append("high amount (>= 50000)")
    elif amount >= 20000:
        score += 10
        reasons.append("elevated amount (>= 20000)")

    if recent_count_1h >= 10:
        score += 25
        reasons.append(f"velocity: {recent_count_1h} transactions in last hour")
    elif recent_count_1h >= 5:
        score += 15
        reasons.append(f"velocity: {recent_count_1h} transactions in last hour")

    hour = txn.get("hour")
    if isinstance(hour, int) and (hour < 5 or hour >= 23):
        score += 10
        reasons.append(f"unusual transaction hour: {hour}:00")

    if txn.get("country") and txn.get("home_country") and txn["country"] != txn["home_country"]:
        score += 15
        reasons.append("transaction country differs from home country")

    if txn.get("channel") == "online" and not txn.get("device_id"):
        score += 10
        reasons.append("online transaction without device id")

    score = min(score, 100)
    decision = "block" if score >= 70 else "review" if score >= 35 else "approve"
    return {"score": score, "decision": decision, "reasons": reasons}
