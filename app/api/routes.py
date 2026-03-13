from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Price
from app.schemas import PriceResponse

router = APIRouter(prefix="/prices", tags=["prices"])


@router.get("", response_model=list[PriceResponse])
async def get_all_prices(
    ticker: str = Query(..., description="Currency ticker, e.g. btc_usd"),
    session: AsyncSession = Depends(get_session),
) -> list[Price]:
    """Return all saved price records for the specified ticker."""
    query = (
        select(Price)
        .where(Price.ticker == ticker)
        .order_by(Price.timestamp.desc())
    )
    result = await session.execute(query)
    prices = result.scalars().all()

    if not prices:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for ticker '{ticker}'",
        )
    return list(prices)


@router.get("/latest", response_model=PriceResponse)
async def get_latest_price(
    ticker: str = Query(..., description="Currency ticker, e.g. btc_usd"),
    session: AsyncSession = Depends(get_session),
) -> Price:
    """Return the latest price record for the specified ticker."""
    query = (
        select(Price)
        .where(Price.ticker == ticker)
        .order_by(Price.timestamp.desc())
        .limit(1)
    )
    result = await session.execute(query)
    price = result.scalar_one_or_none()

    if price is None:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for ticker '{ticker}'",
        )
    return price


@router.get("/filter", response_model=list[PriceResponse])
async def get_prices_by_date(
    ticker: str = Query(..., description="Currency ticker, e.g. btc_usd"),
    start_date: Optional[int] = Query(
        None, description="Start UNIX timestamp"
    ),
    end_date: Optional[int] = Query(None, description="End UNIX timestamp"),
    session: AsyncSession = Depends(get_session),
) -> list[Price]:
    """Return price records for the specified ticker filtered by date range.

    Both ``start_date`` and ``end_date`` are optional UNIX timestamps.
    """
    query = select(Price).where(Price.ticker == ticker)

    if start_date is not None:
        query = query.where(Price.timestamp >= start_date)
    if end_date is not None:
        query = query.where(Price.timestamp <= end_date)

    query = query.order_by(Price.timestamp.desc())

    result = await session.execute(query)
    prices = result.scalars().all()

    if not prices:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for ticker '{ticker}' in the given range",
        )
    return list(prices)
