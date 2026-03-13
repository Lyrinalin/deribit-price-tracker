import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


class TestGetAllPrices:
    """Tests for GET /prices."""

    async def test_returns_all_records_for_ticker(
        self, client: AsyncClient, seed_prices
    ):
        response = await client.get("/prices", params={"ticker": "btc_usd"})
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert all(item["ticker"] == "btc_usd" for item in data)

    async def test_returns_404_for_unknown_ticker(self, client: AsyncClient):
        response = await client.get(
            "/prices", params={"ticker": "unknown_usd"}
        )
        assert response.status_code == 404

    async def test_requires_ticker_parameter(self, client: AsyncClient):
        response = await client.get("/prices")
        assert response.status_code == 422


class TestGetLatestPrice:
    """Tests for GET /prices/latest."""

    async def test_returns_latest_record(
        self, client: AsyncClient, seed_prices
    ):
        response = await client.get(
            "/prices/latest", params={"ticker": "btc_usd"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["ticker"] == "btc_usd"
        assert data["price"] == 52000.0
        assert data["timestamp"] == 1700000120

    async def test_returns_404_for_unknown_ticker(self, client: AsyncClient):
        response = await client.get(
            "/prices/latest", params={"ticker": "unknown_usd"}
        )
        assert response.status_code == 404


class TestGetPricesByDate:
    """Tests for GET /prices/filter."""

    async def test_filters_by_date_range(
        self, client: AsyncClient, seed_prices
    ):
        response = await client.get(
            "/prices/filter",
            params={
                "ticker": "btc_usd",
                "start_date": 1700000000,
                "end_date": 1700000060,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    async def test_filters_with_start_date_only(
        self, client: AsyncClient, seed_prices
    ):
        response = await client.get(
            "/prices/filter",
            params={"ticker": "btc_usd", "start_date": 1700000100},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["price"] == 52000.0

    async def test_returns_404_for_empty_range(
        self, client: AsyncClient, seed_prices
    ):
        response = await client.get(
            "/prices/filter",
            params={
                "ticker": "btc_usd",
                "start_date": 9999999999,
                "end_date": 9999999999,
            },
        )
        assert response.status_code == 404
