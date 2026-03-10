from app.exchanges import exchange
from app.models.data import MarketState

from websocket import WebSocketException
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

    def format_symbols(self, symbols: str | list[str]) -> str | list[str]:
        """Converts to a format supported by Bybit"""
        if isinstance(symbols, list):
            symbols = list(map(lambda x: x.replace("/", "")))
        else:
            symbols = symbols.replace("/", "")
        return symbols

    def subscribe_topic(self, topic, symbols):
        """Subscribe to events of a topic of interest"""
        exch_method = getattr(self.ws, TOPICS_TO_METHODS[topic])
        try:
            if topic == "kline":
                exch_method(KLINE_INTERVAL, symbols, self.handle_ohlcv)
            elif topic == "book":
                exch_method(ORDER_BOOK_DEPTH, symbols, self.handle_order_book)
        except Exception as e:
            if "You have already subscribed to this topic" not in e.args[0]:
                raise e

    async def unsubscribe_topic(self, symbol: str) -> MarketState:
        """Unsubscribe to events of a topic of interest"""
        symbol = self.format_symbols(symbol)
        if symbol not in self.symbols:
            return MarketState.NOT_FOUND
        _filter = ""
        for sub in self.subscriptions:
            _topic = TOPICS_TO_METHODS[sub].split("_")[0]
            if _topic == "orderbook":
                _filter = ORDER_BOOK_DEPTH
            elif _topic == "kline":
                _filter = KLINE_INTERVAL
            ex_topic = ".".join([_topic, str(_filter), symbol])
            try:
                self.ws.unsubscribe(ex_topic)
            except WebSocketException:
                return MarketState.NOT_REMOVED

        self._symbols.remove(symbol)
        return MarketState.REMOVED

    async def startup(self, topics, symbols) -> None:
        self.ws = WebSocket(testnet=False, channel_type="linear")
        symbols = set(map(lambda x: x.upper().replace("/", ""), symbols))
        for topic in topics:
            # do not handle on purpose
            # make sure application is in valid state
            self.subscribe_topic(topic, symbols)
            self.subscriptions.add(topic)

        self._symbols = symbols
        return None

    async def shutdown(self) -> None:
        for topic in self.subscriptions:
            try:
                self.ws.unsubscribe(topic)
            except WebSocketException:
                pass
        self.symbols.clear()
        self.subscriptions.clear()
        self.ws.exit()
        assert self.ws.is_connected() is False
        return None

    async def add_market_streams(self, market: str) -> MarketState:
        market = market.upper().replace("/", "")
        if market in self.symbols:
            return MarketState.EXISTING
        for topic in self.subscriptions:
            try:
                self.subscribe_topic(topic, market)
            except Exception:
                return MarketState.NOT_ADDED

        self._symbols.add(market)
        return MarketState.ADDED

    def handle_order_book(self, message):
        pass

    def handle_ohlcv(self, message):
        pass

    async def get_topics(self) -> list[str]:
        return self.subscriptions
