from contextlib import asynccontextmanager
import os
from typing import Annotated

from app.middleware.cache import redis, to_stream_topic
from app.middleware.gateway import APIGateway
from app.models.data import DataResponse, MarketState, NewMarket

from dotenv import load_dotenv 

load_dotenv()

from fastapi import FastAPI, Path, status

api_gateway = APIGateway()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Execute heavy operations before the application start receiving requests
    
    The goal is to perform resource-intensive and/or
    time-intensive operations only once.
    """
    exchanges = list(map(lambda x: x.lower(), os.getenv("EXCHANGES").split(',')))
    topics = list(map(lambda x: x.lower(), os.getenv("TOPICS").split(',')))
    symbols = os.getenv("SYMBOLS").split(",")
    redis.connect()
    api_gateway.configure(exchanges, topics)
    await api_gateway.prepare_exchanges(topics, symbols)
    yield
    await api_gateway.shutdown()

app = FastAPI(lifespan=lifespan, version="0.0.1")

@app.get("/api/v1/topics/")
async def get_topics():
    """Serves the topics currently being listened to by the application."""
    return {"code": status.HTTP_200_OK,
            "topics": list(api_gateway.events)}

@app.get("/api/v1/symbols/")
async def get_symbols(exchange:str|None=None):
    if exchange:
        ex_obj = api_gateway.exchanges.get(exchange, None)
        response = list(ex_obj.symbols) if ex_obj else []
    else:
        response = {name: exch.symbols for name, exch in api_gateway.exchanges.items()}

    return {"code": status.HTTP_200_OK,
            "symbols": response}

@app.post("/api/v1/symbols")
async def add_market(market: NewMarket):
    exchange = api_gateway.exchanges.get(market.exchange, None)
    if exchange is None:
        return {
            "status": MarketState.NOT_ADDED.value,
            "code": status.HTTP_400_BAD_REQUEST,
            "msg": f"Unsupported exchange: {market.exchange}"}

    try:
        market_state = await exchange.add_market_streams(market.name)
    except Exception:
        market_state = MarketState.NOT_ADDED
        code = status.HTTP_500_INTERNAL_SERVER_ERROR
    else:
        # 200: exchange already tracks the market
        # 201: exchange starts tracking the market
        code = status.HTTP_201_CREATED if market_state.ADDED else status.HTTP_200_OK

    market_data = market.model_dump()
    market_data.update({"status": market_state.value,
                        "code": code})
    return market_data

@app.delete("/api/v1/symbols/{symbol}")
async def remove_symbol(symbol: str, exchange:str|None=None):
    exchanges = api_gateway.exchanges
    if exchange:
        exchanges &= {exchange}
    if not exchanges:
        return {"result": "ok",
                "status": "failed",
                "code": status.HTTP_400_BAD_REQUEST,
                "msg": "Unsupported exchange or no exchange"}

    data = {}
    for name in exchanges:
        market_state = await api_gateway.exchanges[name].unsubscribe_topic(symbol)
        if market_state == MarketState.REMOVED:
            code = status.HTTP_204_NO_CONTENT
        # market is not tracked or already removed
        elif market_state == MarketState.NOT_FOUND:
            code = status.HTTP_404_NOT_FOUND
        elif market_state == MarketState.NOT_REMOVED:
            code = status.HTTP_500_INTERNAL_SERVER_ERROR
        # unexpected error
        data[name] = {"status": market_state.value, "code": code}

    return {"result": "ok",
            "data": [data]}

@app.get("/api/v1/exchanges/")
def get_exchanges():
    """Serves the exchanges currently supported by the application."""
    return {"code": status.HTTP_200_OK,
            "exchanges": list(api_gateway.exchanges)}

@app.get("/api/v1/metrics/{exchange}/{event}/{market}",
         response_model=DataResponse,
         response_model_exclude_unset=True)
async def get_metrics(exchange: Annotated[str, Path(title="The name of the exchange, eg bybit")],
                      event: Annotated[str, Path(title="The event type on the exchange, eg book")],
                      market: Annotated[str,Path(title="The market of interest, eg BTC-USDT")],
                      start_ts:str|None="-",
                      end_ts:str|None="+"):
    response = DataResponse(status="succes", code=status.HTTP_200_OK)
    if not (exchange in list(api_gateway.exchanges) and
            market in api_gateway.exchanges[exchange].symbols):
        response.status = "failed"
        response.code = status.HTTP_404_NOT_FOUND
        response.detail = "The exchange and/or the market is not supported"
        return response

    stream_events = to_stream_topic(exchange, event, market)
    try:
        stats = redis.get_descriptive_stats(stream_events, start_ts, end_ts)
    except (ConnectionError, TimeoutError):
        response.status = "failed"
        response.code = status.HTTP_503_SERVICE_UNAVAILABLE
        response.detail = "Could not connect to cache. Try again later."
    except Exception:
        response.status = "failed"
        response.code = status.HTTP_503_SERVICE_UNAVAILABLE
        response.detail = "An error occured. Try again later."
    else:
        # Enrich response with input
        stats.update(exchange=exchange, event=event, market=market)
        response.data = stats
    return response
