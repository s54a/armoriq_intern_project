from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.db import engine, Base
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


app.mount("/mcp", mcp)
