from pydantic import BaseModel, ConfigDict


class PriceResponse(BaseModel):
    """Schema for a single price record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticker: str
    price: float
    timestamp: int
