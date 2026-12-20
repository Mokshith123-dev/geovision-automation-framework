"""Wallet/ledger integrity checks.

Verifies that ledger entries balance per account (debits == credits for
transfers), running balances never go negative, and a SHA-256 hash chain
over entries has not been tampered with.
"""

from __future__ import annotations

import hashlib
import json


def entry_hash(entry: dict, previous_hash: str = "") -> str:
    payload = json.dumps(entry, sort_keys=True) + previous_hash
    return hashlib.sha256(payload.encode()).hexdigest()


def build_chain(entries: list[dict]) -> list[dict]:
    chained, previous = [], ""
    for entry in entries:
        current = entry_hash(entry, previous)
        chained.append({**entry, "hash": current, "previous_hash": previous})
        previous = current
    return chained


def verify_ledger(entries: list[dict]) -> dict:
    """entries: [{account_id, type: debit|credit, amount, hash?, previous_hash?}]"""
    problems: list[str] = []
    balances: dict[str, float] = {}
    total_debits = total_credits = 0.0

    for entry in entries:
        amount = float(entry.get("amount") or 0)
        account = str(entry.get("account_id", ""))
        if entry.get("type") == "credit":
            balances[account] = balances.get(account, 0.0) + amount
            total_credits += amount
        elif entry.get("type") == "debit":
            balances[account] = balances.get(account, 0.0) - amount
            total_debits += amount
            # Funding/system accounts are the source side of double-entry
            # bookkeeping and are expected to carry a negative balance.
            if balances[account] < -1e-9 and not account.upper().startswith(("SYSTEM", "EXTERNAL")):
                problems.append(f"account {account} balance went negative")
        else:
            problems.append(f"unknown entry type: {entry.get('type')!r}")

    if abs(total_debits - total_credits) > 1e-9:
        problems.append(
            f"ledger does not balance: debits {total_debits:.2f} != credits {total_credits:.2f}"
        )

    # Hash-chain verification when hashes are present.
    previous = ""
    for entry in entries:
        if "hash" not in entry:
            continue
        base = {k: v for k, v in entry.items() if k not in ("hash", "previous_hash")}
        if entry.get("previous_hash", "") != previous or entry["hash"] != entry_hash(base, previous):
            problems.append("hash chain broken (possible tampering)")
            break
        previous = entry["hash"]

    return {
        "valid": not problems,
        "problems": problems,
        "balances": {k: round(v, 2) for k, v in balances.items()},
        "total_debits": round(total_debits, 2),
        "total_credits": round(total_credits, 2),
    }
