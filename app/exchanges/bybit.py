import json

from app.exchanges import exchange

from pybit.unified_trading import WebSocket

KLINE_INTERVAL = 1 # min
ORDER_BOOK_DEPTH = 50 # levels


class Bybit(exchange.Exchange):
    def __init__(self):
        super().__init__()
        # public endpoints don't require authentication
        self.ws = WebSocket(testnet=False, channel_type="linear")
        # variable for state management
        self.subscribed_topics: list[str] = []

    @property
    def subscriptions(self) -> list[str]:
        return self.subscribed_topics
    
    def format_market(self, value: str) -> str:
        return value.upper().replace("/", "")

    async def startup(self) -> None:
        symbols = list(map(self.format_market, self.markets))
        # 1 minute update
        self.ws.kline_stream(KLINE_INTERVAL, symbols, self.handle_ohlcv)
        # 50 levels of depth
        self.ws.orderbook_stream(ORDER_BOOK_DEPTH, symbols, self.handle_order_book)
        # updte list of subscriptions
        self.subscribed_topics.append("kline")
        self.subscribed_topics.append("orderbook")
        return None

    async def shutdown(self) -> None:
        for topic in self.subscribed_topics:
            self.ws.unsubscribe(topic)
        return None
    
    async def get_topics(self) -> list[str]:
        return self.subscribed_topics

    def handle_order_book(self, message: dict):
        # Forward to C++
        pass

    def handle_ohlcv(self, message: dict):
        # Forward to C++
        pass

    def ping_server(self, retry=0) -> int:
        """Send every 10 seconds to maintain websocket connection."""
        if retry > 2:
            return 1
        response = self.ws.send(json.dumps({"op": "ping"}))
        if not response["success"]:
            self.ping_server(retry + 1)
        return 0
