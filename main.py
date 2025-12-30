from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, Callable, Awaitable

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    ForeignKey,
    select,
    desc,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

from mcp.server.fastmcp import FastMCP

# --------------------------------------------------
# DATABASE (HARDCODED STRING — NO ENVS)
# --------------------------------------------------
DATABASE_URL = "postgresql+asyncpg://armoriq_user:armoriq123@localhost:5432/armoriq_mcp"

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


# --------------------------------------------------
# MODELS
# --------------------------------------------------
class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    balance: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    type: Mapped[str] = mapped_column(String, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


# --------------------------------------------------
# SERIALIZERS
# --------------------------------------------------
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


# --------------------------------------------------
# BANKING LOGIC
# --------------------------------------------------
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


async def get_balance(db: AsyncSession, account_id: int) -> int:
    acc = await db.get(Account, account_id)
    if not acc:
        raise ValueError("Account not found")
    return acc.balance


async def get_transactions(db: AsyncSession, account_id: int, limit: int = 10):
    stmt = (
        select(Transaction)
        .where(Transaction.account_id == account_id)
        .order_by(desc(Transaction.created_at))
        .limit(limit)
    )
    res = await db.execute(stmt)
    return res.scalars().all()


# --------------------------------------------------
# MCP SERVER
# --------------------------------------------------
mcp = FastMCP("Armoriq MCP", json_response=True)

DbFn = Callable[[AsyncSession], Awaitable[Any]]


async def with_db(fn: DbFn) -> Any:
    async with AsyncSessionLocal() as db:
        return await fn(db)


@mcp.tool()
async def create_account_tool(name: str, email: str) -> Dict[str, Any]:
    async def op(db: AsyncSession) -> Dict[str, Any]:
        acc = await create_account(db, name, email)
        return account_to_dict(acc)

    return await with_db(op)


@mcp.tool()
async def deposit_tool(account_id: int, amount: int) -> Dict[str, Any]:
    async def op(db: AsyncSession) -> Dict[str, Any]:
        acc = await deposit(db, account_id, amount)
        return account_to_dict(acc)

    return await with_db(op)


@mcp.tool()
async def withdraw_tool(account_id: int, amount: int) -> Dict[str, Any]:
    async def op(db: AsyncSession) -> Dict[str, Any]:
        acc = await withdraw(db, account_id, amount)
        return account_to_dict(acc)

    return await with_db(op)


@mcp.tool()
async def get_balance_tool(account_id: int) -> int:
    async def op(db: AsyncSession) -> int:
        return await get_balance(db, account_id)

    return await with_db(op)


@mcp.tool()
async def get_transactions_tool(
    account_id: int, limit: int = 10
) -> list[Dict[str, Any]]:
    async def op(db: AsyncSession) -> list[Dict[str, Any]]:
        txs = await get_transactions(db, account_id, limit)
        return [transaction_to_dict(tx) for tx in txs]

    return await with_db(op)


# --------------------------------------------------
# INIT + ENTRYPOINT
# --------------------------------------------------
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


if __name__ == "__main__":
    asyncio.run(init_db())
    # mcp.run(transport="stdio")
    mcp.run(transport="streamable-http")
