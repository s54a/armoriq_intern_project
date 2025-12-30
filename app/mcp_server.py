from typing import Callable, Awaitable, Any
from typing import Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from mcp.server.fastmcp import FastMCP

from app.db import AsyncSessionLocal
from app import banking
from app.serializers import account_to_dict, transaction_to_dict


# Create an MCP server
mcp = FastMCP("Armoriq MCP", json_response=True)


DbFn = Callable[[AsyncSession], Awaitable[Any]]


async def with_db(fn: DbFn) -> Any:
    async with AsyncSessionLocal() as db:
        return await fn(db)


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


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
