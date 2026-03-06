from contextlib import asynccontextmanager

from app.middleware.gateway import APIGateway

from fastapi import FastAPI
from fastapi import status

api_gateway = APIGateway()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Execute heavy operations before the application start receiving requests
    
    The goal is to perform resource-intensive and/or
    time-intensive operations only once.
    """
    # -- START --
    # Get variables from Dockerfile
    exchanges = list(map(lambda x: x.lower(), ["bybit"]))
    topics = list(map(lambda x: x.lower(), ["book"]))
    symbols = ["BTC/USDT"]
    # -- END --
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

@app.get("/api/v1/exchanges/")
def get_exchanges():
    """Serves the exchanges currently supported by the application."""
    return {"code": status.HTTP_200_OK,
            "exchanges": list(api_gateway.exchanges)}
