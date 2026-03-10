import pytest

from app.exchanges.bybit import Bybit

pytest_plugins = ('pytest_asyncio',)

from app.middleware.gateway import APIGateway
from app.models.data import MarketState

@pytest.fixture
def gateway_btc():
    gateway = APIGateway()
    gateway.configure(["bybit"], ["book"])
    return gateway


class TestBybit:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("test_input, expected",
                             [("ADA/USDT", MarketState.ADDED),
                              ["BTC/USDT", MarketState.EXISTING]])
    async def test_add_new_market_to_streams(self, gateway_btc, test_input, expected):
        exchange = gateway_btc.exchanges["bybit"]
        await gateway_btc.prepare_exchanges(["book"], ["ETH/USDT"])
        assert await exchange.add_market_streams(test_input) == expected
        assert await exchange.add_market_streams(test_input) == expected

    @pytest.mark.parametrize("test_input, expected",
                             [("BTC/USDT", "BTCUSDT"),
                              ("BTCUSDT", "BTCUSDT"),
                              ("btc/usdt", "BTCUSDT"),
                              ("btc/USDT", "BTCUSDT"),
                              pytest.param("BTC-USDT", "BTCUSDT",
                                           marks=pytest.mark.xfail(reason="'-' not supported"))])
    def test_format_symbols(self, test_input, expected):
        assert Bybit().format_symbols(test_input) == expected

    @pytest.mark.asyncio
    @pytest.mark.parametrize("test_input, expected",
                             [("BTC/USDT", MarketState.REMOVED),
                              ("ETH/USDT", MarketState.REMOVED),
                              # market already removed
                              ("ETH/USDT", MarketState.NOT_FOUND),
                              # market never tracked
                              ("SOL/USDT", MarketState.NOT_FOUND)])
    async def test_unsubscribe_topic(self, gateway_btc, test_input, expected):
        exchange = gateway_btc.exchanges["bybit"]
        assert await exchange.unsubscribe_topic(test_input) == expected
