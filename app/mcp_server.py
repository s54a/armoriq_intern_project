from typing import Callable, Awaitable, Any, List, Sequence

from sqlalchemy.ext.asyncio import AsyncSession
from mcp.server.fastmcp import FastMCP

from app.db import AsyncSessionLocal
from app import banking
from app.models import Account, Transaction


mcp = FastMCP("Armoriq Banking MCP", json_response=True)


# ---------- helpers ----------

DbFn = Callable[[AsyncSession], Awaitable[Any]]


async def with_db(fn: DbFn) -> Any:
    async with AsyncSessionLocal() as db:
        return await fn(db)


# ---------- MCP tools ----------


@mcp.tool()
async def create_account(name: str, email: str) -> Account:
    """Create a new bank account"""

    async def op(db: AsyncSession) -> Account:
        return await banking.create_account(db, name, email)

    return await with_db(op)


@mcp.tool()
async def deposit(account_id: int, amount: int) -> Account:
    """Deposit funds"""

    async def op(db: AsyncSession) -> Account:
        return await banking.deposit(db, account_id, amount)

    return await with_db(op)


@mcp.tool()
async def withdraw(account_id: int, amount: int) -> Account:
    """Withdraw funds"""

    async def op(db: AsyncSession) -> Account:
        return await banking.withdraw(db, account_id, amount)

    return await with_db(op)


@mcp.tool()
async def get_balance(account_id: int) -> int:
    """Get account balance"""

    async def op(db: AsyncSession) -> int:
        return await banking.get_balance(db, account_id)

    return await with_db(op)


@mcp.tool()
async def get_transactions(
    account_id: int,
    limit: int = 10,
) -> List[Transaction]:
    """Get recent transactions"""

    async def op(db: AsyncSession) -> Sequence[Transaction]:
        return await banking.get_transactions(db, account_id, limit)

    return await with_db(op)


# ---------- entrypoint ----------

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
