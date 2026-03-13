from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.database import engine
from app.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
    """Create database tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Deribit Price Tracker",
    description="API for querying BTC/ETH index prices fetched from Deribit",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}
