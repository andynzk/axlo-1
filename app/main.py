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

@app.get("/api/v1/topics/",
        response_model=DataResponse,
        response_model_exclude_unset=True)
async def get_topics():
    """Serves the topics currently being listened to by the application."""
    response = DataResponse(status="success", code=status.HTTP_200_OK, data=api_gateway.events)
    return response

@app.get("/api/v1/symbols/",
        response_model=DataResponse,
        response_model_exclude_unset=True)
async def get_symbols(exchange:str|None=None):
    response = DataResponse(status="success", code=status.HTTP_200_OK)
    if not exchange:
        # return symbols on all exchanges
        symbols = {name: exch.symbols for name, exch in api_gateway.exchanges.items()}
    else:
        # filter symbols per exchange
        symbols = list(api_gateway.exchanges[exchange].symbols)
    response.data = symbols
    return response

@app.post("/api/v1/symbols/",
        response_model=DataResponse,
        response_model_exclude_unset=True)
async def add_market(market: NewMarket):
    response = DataResponse(status="success", code=status.HTTP_200_OK)
    exchange = api_gateway.exchanges.get(market.exchange, None)
    if exchange is None:
        response.status = MarketState.NOT_ADDED.value
        response.code = status.HTTP_400_BAD_REQUEST
        response.detail = f"Unsupported exchange: {market.exchange}"
        return response
    try:
        market_state = await exchange.add_market_streams(market.name)
    except Exception:
        response.status = MarketState.NOT_ADDED.value
        response.code = status.HTTP_503_SERVICE_UNAVAILABLE
        response.detail = "An error occured. Try again later"
    else:
        # 200: exchange already tracks the market
        # 201: exchange starts tracking the market
        response.code = status.HTTP_201_CREATED if market_state.ADDED else status.HTTP_200_OK
    return response

@app.delete("/api/v1/symbols/{symbol}",
            response_model=DataResponse,
            response_model_exclude_unset=True)
async def remove_symbol(symbol: str, exchange:str|None=None):
    response = DataResponse(status="success", code=status.HTTP_200_OK)
    exchanges = api_gateway.exchanges
    if exchange:
        exchanges &= {exchange}
    if not exchanges:
        response.status = "failed"
        response.code = status.HTTP_400_BAD_REQUEST
        response.detail = "Unsupported exchange or no exchange"
        return response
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
    response.data = [data]
    return response

@app.get("/api/v1/exchanges/",
        response_model=DataResponse,
        response_model_exclude_unset=True)
def get_exchanges():
    """Serves the exchanges currently supported by the application."""
    response = DataResponse(status="success",
                            code=status.HTTP_200_OK,
                            data=list(api_gateway.exchanges))
    return response

@app.get("/api/v1/metrics/{exchange}/{event}/{market}",
         response_model=DataResponse,
         response_model_exclude_unset=True)
async def get_metrics(exchange: Annotated[str, Path(title="The name of the exchange, eg bybit")],
                      event: Annotated[str, Path(title="The event type on the exchange, eg book")],
                      market: Annotated[str,Path(title="The market of interest, eg BTC-USDT")]):
    response = DataResponse(status="success", code=status.HTTP_200_OK)
    if not (exchange in list(api_gateway.exchanges) and
            market in api_gateway.exchanges[exchange].symbols):
        response.status = "failed"
        response.code = status.HTTP_404_NOT_FOUND
        response.detail = "The exchange and/or the market is not supported"
        return response

    stream_events = to_stream_topic(exchange, event, market)
    try:
        stats = redis.get_descriptive_stats(stream_events)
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
