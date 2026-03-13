from sqlalchemy import BigInteger, Column, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models."""


class Price(Base):
    """Stores a single price data point fetched from Deribit."""

    __tablename__ = "prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    price = Column(Float, nullable=False)
    timestamp = Column(BigInteger, nullable=False)

    def __repr__(self) -> str:
        return (
            f"<Price(ticker={self.ticker!r}, "
            f"price={self.price}, "
            f"timestamp={self.timestamp})>"
        )
