from contextlib import asynccontextmanager

from app.middleware.gateway import APIGateway

from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Execute heavy operations before the application start receiving requests
    
    The goal is to perform resource-intensive and/or
    time-intensive operations only once.
    """
    gateway = APIGateway()
    await gateway.startup()
    yield
    await gateway.shutdown()

# TODO
# Clean because we're using two different object
# for the same purpose
# check whether other endpoints need it or not
api_gateway = APIGateway()
app = FastAPI(lifespan=lifespan, version="0.0.1")

@app.get("/api/v1/exchanges/")
def get_exchanges():
    """Serves the exchanges currently supported by the application."""
    return {"exchanges": list(api_gateway.supported_exchanges)}

@app.get("/api/v1/topics/")
async def get_topics():
    """Serves the topics currently being listened to by the application."""
    response = await api_gateway.forward_request("/topics", exchange="bybit")
    return {"topics": response}
