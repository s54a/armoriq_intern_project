from fastapi import FastAPI, Depends, HTTPException
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict, Any, AsyncGenerator


from app.db import engine, Base, AsyncSessionLocal
from app import banking
from app.mcp_server import mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root():
    return {
        "status": "ok",
        "service": "armoriq-intern-project",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


@app.post("/account/create")
async def create_account_api(
    name: str,
    email: str,
    db: AsyncSession = Depends(get_db),
):
    return await banking.create_account(db, name, email)


@app.post("/account/deposit")
async def deposit_api(
    account_id: int,
    amount: int,
    db: AsyncSession = Depends(get_db),
):
    try:
        return await banking.deposit(db, account_id, amount)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/account/withdraw")
async def withdraw_api(
    account_id: int,
    amount: int,
    db: AsyncSession = Depends(get_db),
):
    try:
        return await banking.withdraw(db, account_id, amount)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/account/balance")
async def balance_api(
    account_id: int,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, int]:
    try:
        balance = await banking.get_balance(db, account_id)
        return {"account_id": account_id, "balance": balance}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/account/transactions")
async def transactions_api(
    account_id: int,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    try:
        txns = await banking.get_transactions(db, account_id, limit)
        return {
            "account_id": account_id,
            "count": len(txns),
            "transactions": txns,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


app.mount("/mcp", mcp.app)
