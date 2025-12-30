from mcp.server.fastmcp import FastMCP
from app.db import AsyncSessionLocal
from app import banking


mcp = FastMCP("Armoriq MCP", json_response=True)


async def with_db(fn):
    async with AsyncSessionLocal() as db:
        return await fn(db)


@mcp.tool()
async def create_account(name: str, email: str):
    """Create a new bank account"""
    return await with_db(lambda db: banking.create_account(db, name, email))


@mcp.tool()
async def deposit(account_id: int, amount: int):
    """Deposit funds into an account"""
    return await with_db(lambda db: banking.deposit(db, account_id, amount))


@mcp.tool()
async def withdraw(account_id: int, amount: int):
    """Withdraw funds from an account"""
    return await with_db(lambda db: banking.withdraw(db, account_id, amount))


@mcp.tool()
async def get_balance(account_id: int):
    """Get current account balance"""
    return await with_db(lambda db: banking.get_balance(db, account_id))


@mcp.tool()
async def get_transactions(account_id: int, limit: int = 10):
    """Get recent transactions"""
    return await with_db(lambda db: banking.get_transactions(db, account_id, limit))
