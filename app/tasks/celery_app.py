import asyncio
import logging

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

celery_app = Celery("deribit_worker", broker=settings.celery_broker_url)

celery_app.conf.beat_schedule = {
    "fetch-prices-every-minute": {
        "task": "app.tasks.celery_app.fetch_prices",
        "schedule": 60.0,
    },
}
celery_app.conf.timezone = "UTC"

# Synchronous engine for Celery workers (Celery workers are sync by default).
_sync_database_url = settings.database_url.replace(
    "postgresql+asyncpg", "postgresql"
)
_sync_engine = create_engine(_sync_database_url)
_SyncSession = sessionmaker(bind=_sync_engine)


def _save_price(ticker: str, price: float, timestamp: int) -> None:
    """Persist a single price record using a synchronous session."""
    from app.models import Price

    with _SyncSession() as session:
        record = Price(ticker=ticker, price=price, timestamp=timestamp)
        session.add(record)
        session.commit()
        logger.info("Saved %s: %.2f at %d", ticker, price, timestamp)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def fetch_prices(self) -> None:  # type: ignore[no-untyped-def]
    """Fetch current BTC and ETH index prices from Deribit and save to DB.

    Runs inside Celery worker. Uses ``asyncio.run`` to call the async
    Deribit client, then persists results via a synchronous DB session.
    """
    from app.services.deribit_client import DeribitClient

    client = DeribitClient()

    async def _fetch_all() -> list[dict]:
        results = []
        for currency in ("btc_usd", "eth_usd"):
            try:
                data = await client.get_index_price(currency)
                results.append(data)
            except Exception as exc:
                logger.error("Failed to fetch %s: %s", currency, exc)
                raise
        return results

    try:
        prices = asyncio.run(_fetch_all())
        for item in prices:
            _save_price(
                ticker=item["ticker"],
                price=item["price"],
                timestamp=item["timestamp"],
            )
    except Exception as exc:
        logger.error("fetch_prices failed: %s", exc)
        raise self.retry(exc=exc)
