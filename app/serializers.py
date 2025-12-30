from typing import Dict, Any
from app.models import Account, Transaction


def account_to_dict(acc: Account) -> Dict[str, Any]:
    return {
        "id": acc.id,
        "name": acc.name,
        "email": acc.email,
        "balance": acc.balance,
        "created_at": acc.created_at.isoformat(),
    }


def transaction_to_dict(tx: Transaction) -> Dict[str, Any]:
    return {
        "id": tx.id,
        "account_id": tx.account_id,
        "type": tx.type,
        "amount": tx.amount,
        "created_at": tx.created_at.isoformat(),
    }
