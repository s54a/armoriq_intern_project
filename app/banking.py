from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Account, Transaction


async def create_account(db: AsyncSession, name: str, email: str) -> Account:
    acc = Account(name=name, email=email)
    db.add(acc)
    await db.commit()
    await db.refresh(acc)
    return acc


async def deposit(db: AsyncSession, account_id: int, amount: int) -> Account:
    if amount <= 0:
        raise ValueError("Amount must be positive")

    acc = await db.get(Account, account_id)
    if not acc:
        raise ValueError("Account not found")

    acc.balance += amount
    db.add(Transaction(account_id=account_id, type="deposit", amount=amount))
    await db.commit()
    await db.refresh(acc)
    return acc


async def withdraw(db: AsyncSession, account_id: int, amount: int) -> Account:
    if amount <= 0:
        raise ValueError("Amount must be positive")

    acc = await db.get(Account, account_id)
    if not acc:
        raise ValueError("Account not found")

    if acc.balance < amount:
        raise ValueError("Insufficient funds")

    acc.balance -= amount
    db.add(Transaction(account_id=account_id, type="withdrawal", amount=amount))
    await db.commit()
    await db.refresh(acc)
    return acc
