import json

from app.exchanges import exchange

from websocket import WebSocketConnectionClosedException
from pybit.unified_trading import WebSocket

KLINE_INTERVAL = 1 # min
ORDER_BOOK_DEPTH = 50 # levels

TOPICS_TO_METHODS = {
    "book": "orderbook_stream",
    "kline": "kline_stream"
}

class Bybit(exchange.Exchange):
    def __init__(self):
        super().__init__()
        self.ws = None

    async def startup(self, topics, symbols) -> None:
        self.ws = WebSocket(testnet=False, channel_type="linear")
        symbols = set(map(lambda x: x.upper().replace("/", ""), symbols))
        for topic in topics:
            exch_method = getattr(self.ws, TOPICS_TO_METHODS[topic])
            if topic == "kline":
                exch_method(KLINE_INTERVAL, symbols, self.handle_ohlcv)
            elif topic == "book":
                exch_method(ORDER_BOOK_DEPTH, symbols, self.handle_order_book)

            self.subscriptions.add(topic)

        self._symbols = symbols
        return None

    async def shutdown(self) -> None:
        for topic in self.subscriptions:
            try:
                self.ws.unsubscribe(topic)
            except WebSocketConnectionClosedException:
                pass
        self.symbols.clear()
        self.subscriptions.clear()
        self.ws.exit()
        assert self.ws.is_connected()is False
        return None
    
    def handle_order_book(self, message):
        pass

    def handle_ohlcv(self, message):
        pass

    async def get_topics(self) -> list[str]:
        return self.subscriptions

    def ping_server(self, retry=0) -> int:
        """Send every 10 seconds to maintain websocket connection."""
        if retry > 2:
            return 1
        response = self.ws.send(json.dumps({"op": "ping"}))
        if not response["success"]:
            self.ping_server(retry + 1)
        return 0
