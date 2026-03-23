from enum import Enum

from pydantic import BaseModel, Field

class NewMarket(BaseModel):
    name: str = Field(description="The name of a market, eg BTC/USDT",
                      min_length=3,
                      max_length=30)
    exchange: str = Field(description="The exchange where the market is listed",
                          min_length=3,
                          max_length=30)

class MarketState(Enum):
    ADDED = "success"
    NOT_ADDED = "failed"
    EXISTING = "success"
    NOT_FOUND = "not found"
    REMOVED = "success"
    NOT_REMOVED = "failed"

class DataResponse(BaseModel):
    status: str
    code: int
    data: dict | list = None
    detail: str = None
    error: dict = None
