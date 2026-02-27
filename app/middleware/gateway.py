from app.exchanges import binance, bybit

class APIGateway():
    exchanges = {
        "binance": binance.Binance(),
        "bybit": bybit.Bybit(),}

    endpoints = {
        "markets": "get_kline",
        "book": "get_order_book",
        "topics": "get_topics",
    }

    def __init__(self):
        self.version = "v1"

    @property
    def supported_exchanges(self) -> dict:
        """Return supported exchanges"""
        return self.exchanges
    
    async def startup(self):
        for _, exch in self.exchanges.items():
            await exch.startup()

    async def shutdown(self):
        for _, exch in self.exchanges.items():
            await exch.shutdown()

    def is_request_valid(self, exch: str, endpoint: str) -> bool:
        return self.endpoints.get(endpoint) and self.exchanges.get(exch)

    async def forward_request(self, endpoint: str, exchange="", **kwargs):
        endpoint = endpoint.lower().removeprefix('/')
        exchange = exchange.lower()
        if not self.is_request_valid(exchange, endpoint):
            return None
        method: callable = getattr(self.exchanges[exchange], self.endpoints[endpoint])
        response = await method(**kwargs)
        return response
