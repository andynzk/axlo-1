from app.exchanges import binance, bybit

class APIGateway():

    endpoints = {"kline", "book"}
    _exchanges = {"binance": binance.Binance(),
                         "bybit": bybit.Bybit()}

    def __init__(self):
        self.version = "v1"

    @property
    def exchanges(self) -> dict:
        """Return supported exchanges"""
        return self._exchanges

    @property
    def events(self) -> set:
        results = set()
        for _, exch in self.exchanges.items():
            results |= exch.subscriptions
        return results

    def configure(self, exchanges: list[str], topics: list[str]) -> None:
        for unwanted in set(self.exchanges).difference(exchanges):
            del self.exchanges[unwanted]
        self.endpoints = set(self.endpoints).intersection(topics)

    async def prepare_exchanges(self, topics: list[str], symbols: list[str]) -> None:
        for _, exch in self.exchanges.items():
            try:
                await exch.startup(topics, symbols)
            except Exception as e:
                #TODO
                # handle it
                print(e)

    async def shutdown(self) -> None:
        for _, exch in self.exchanges.items():
            await exch.shutdown()
