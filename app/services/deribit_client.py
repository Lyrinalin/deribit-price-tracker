import time
from typing import Any

import aiohttp

from app.config import settings


class DeribitClient:
    """Async client for the Deribit public API.

    Uses aiohttp to fetch index prices for cryptocurrency pairs.
    """

    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = base_url or settings.deribit_base_url

    async def get_index_price(self, currency: str) -> dict[str, Any]:
        """Fetch the current index price for the given currency.

        Args:
            currency: Currency pair identifier, e.g. ``"btc_usd"``.

        Returns:
            A dict with keys ``ticker``, ``price``, and ``timestamp``.

        Raises:
            aiohttp.ClientError: On network-level failures.
            ValueError: If the API returns an unexpected response.
        """
        url = f"{self._base_url}/public/get_index_price"
        params = {"index_name": currency}

        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                response.raise_for_status()
                data = await response.json()

        result = data.get("result")
        if result is None:
            raise ValueError(f"Unexpected API response: {data}")

        index_price: float = result["index_price"]

        return {
            "ticker": currency,
            "price": index_price,
            "timestamp": int(time.time()),
        }
