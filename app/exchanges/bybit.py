import logging

from app.exchanges import exchange
from app.middleware.cache import redis
from app.models.data import MarketState
import market_pb2
import metrics

from websocket import WebSocketException
from pybit.unified_trading import WebSocket

logger = logging.getLogger("app.bybit.metrics")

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

    @property
    def subscriptions(self) -> set:
        """Return live subscriptions"""
        return set(self.ws.get_subscription_topics())

    def format_symbols(self, symbols: str | list[str]) -> str | list[str]:
        """Converts to a format supported by Bybit"""
        if isinstance(symbols, list):
            symbols = list(map(lambda x: x.upper().replace("/", "")))
        else:
            symbols = symbols.upper().replace("/", "")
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

        all_subscriptions = list(filter(lambda x: symbol in x, self.subscriptions))
        for sub in all_subscriptions:
            try:
                self.ws.unsubscribe(sub)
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
        for topic in list(TOPICS_TO_METHODS):
            try:
                self.subscribe_topic(topic, market)
            except Exception:
                return MarketState.NOT_ADDED

        self._symbols.add(market)
        return MarketState.ADDED

    def handle_order_book(self, message):
        """Manages updates to an order book"""
        symbol = message["data"]['s']
        ob_message = market_pb2.OrderBook(
            asks=[market_pb2.OrderEntry(values=row) for row in message["data"]['a']],
            bids=[market_pb2.OrderEntry(values=row) for row in message["data"]['b']],
            symbol=symbol,
            timestamp=message["cts"],
        )
        try:
            ob_metrics = metrics.get_metrics(ob_message.SerializeToString())
        except metrics.MetricsValueError as e:
            logger.error("Metrics error: %s", e)
        else:
            redis.push_to_stream(f"bybit:book:{symbol.upper().replace("/", "")}",
                                 ob_metrics)

    def handle_ohlcv(self, message):
        pass
