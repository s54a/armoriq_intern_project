from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable, Awaitable, Any, Dict

# ------------------------------------------------------------------
# Ensure project root is on PYTHONPATH (required for `mcp run`)
# ------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# ------------------------------------------------------------------
# Imports (absolute, stable)
# ------------------------------------------------------------------
from sqlalchemy.ext.asyncio import AsyncSession
from mcp.server.fastmcp import FastMCP

from app.models import Account, Transaction
from app.db import AsyncSessionLocal, engine, Base
from app import banking
from app.serializers import account_to_dict, transaction_to_dict

# Explicitly reference models so SQLAlchemy registers them
_ = (Account, Transaction)

# ------------------------------------------------------------------
# MCP server
# ------------------------------------------------------------------
mcp = FastMCP("Armoriq MCP", json_response=True)

DbFn = Callable[[AsyncSession], Awaitable[Any]]


async def with_db(fn: DbFn) -> Any:
    async with AsyncSessionLocal() as db:
        return await fn(db)


# ------------------------------------------------------------------
# Tools
# ------------------------------------------------------------------
@mcp.tool()
async def create_account(name: str, email: str) -> Dict[str, Any]:
    async def op(db: AsyncSession):
        acc = await banking.create_account(db, name, email)
        return account_to_dict(acc)

    return await with_db(op)


@mcp.tool()
async def deposit(account_id: int, amount: int) -> Dict[str, Any]:
    async def op(db: AsyncSession):
        acc = await banking.deposit(db, account_id, amount)
        return account_to_dict(acc)

    return await with_db(op)


@mcp.tool()
async def withdraw(account_id: int, amount: int) -> Dict[str, Any]:
    async def op(db: AsyncSession):
        acc = await banking.withdraw(db, account_id, amount)
        return account_to_dict(acc)

    return await with_db(op)


@mcp.tool()
async def get_balance(account_id: int) -> int:
    async def op(db: AsyncSession):
        return await banking.get_balance(db, account_id)

    return await with_db(op)


@mcp.tool()
async def get_transactions(account_id: int, limit: int = 10) -> list[Dict[str, Any]]:
    async def op(db: AsyncSession):
        txs = await banking.get_transactions(db, account_id, limit)
        return [transaction_to_dict(tx) for tx in txs]

    return await with_db(op)


# ------------------------------------------------------------------
# DB init (safe to call once)
# ------------------------------------------------------------------
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ------------------------------------------------------------------
# MCP entrypoint
# ------------------------------------------------------------------
server = mcp

if __name__ == "__main__":
    import asyncio

    asyncio.run(init_db())
    mcp.run(transport="stdio")
