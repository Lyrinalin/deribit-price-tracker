import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.models import Base, Price
from app.database import get_session
from app.main import app


# In-memory SQLite for tests (use aiosqlite driver).
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSession = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest_asyncio.fixture()
async def session() -> AsyncGenerator[AsyncSession, None]:
    """Create tables and yield a test database session."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestSession() as s:
        yield s

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture()
async def client(session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an httpx AsyncClient bound to the FastAPI app.

    Overrides the ``get_session`` dependency to use the test DB session.
    """

    async def _override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield session

    app.dependency_overrides[get_session] = _override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture()
async def seed_prices(session: AsyncSession) -> list[Price]:
    """Insert sample price records into the test database."""
    records = [
        Price(ticker="btc_usd", price=50000.0, timestamp=1700000000),
        Price(ticker="btc_usd", price=51000.0, timestamp=1700000060),
        Price(ticker="btc_usd", price=52000.0, timestamp=1700000120),
        Price(ticker="eth_usd", price=3000.0, timestamp=1700000000),
        Price(ticker="eth_usd", price=3100.0, timestamp=1700000060),
    ]
    session.add_all(records)
    await session.commit()

    for r in records:
        await session.refresh(r)

    return records
