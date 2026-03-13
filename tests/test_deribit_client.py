from unittest.mock import AsyncMock, patch

import pytest

from app.services.deribit_client import DeribitClient

pytestmark = pytest.mark.asyncio


class TestDeribitClient:
    """Tests for DeribitClient.get_index_price."""

    async def test_get_index_price_success(self):
        """Verify that get_index_price parses a valid API response."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.raise_for_status = lambda: None
        mock_response.json = AsyncMock(
            return_value={
                "jsonrpc": "2.0",
                "result": {
                    "index_price": 50000.0,
                    "estimated_delivery_price": 50000.0,
                },
            }
        )
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=False)

        mock_session = AsyncMock()
        mock_session.get = lambda *args, **kwargs: mock_response
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            client = DeribitClient(base_url="https://test.deribit.com/api/v2")
            result = await client.get_index_price("btc_usd")

        assert result["ticker"] == "btc_usd"
        assert result["price"] == 50000.0
        assert isinstance(result["timestamp"], int)

    async def test_get_index_price_invalid_response(self):
        """Verify ValueError when the API returns no 'result'."""
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.raise_for_status = lambda: None
        mock_response.json = AsyncMock(
            return_value={"jsonrpc": "2.0", "error": {"message": "not found"}}
        )
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=False)

        mock_session = AsyncMock()
        mock_session.get = lambda *args, **kwargs: mock_response
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        with patch("aiohttp.ClientSession", return_value=mock_session):
            client = DeribitClient(base_url="https://test.deribit.com/api/v2")
            with pytest.raises(ValueError, match="Unexpected API response"):
                await client.get_index_price("invalid_currency")
