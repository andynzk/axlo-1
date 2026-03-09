import pytest

from app.exchanges.bybit import Bybit

pytest_plugins = ('pytest_asyncio',)

from app.middleware.gateway import APIGateway
from app.models.data import MarketState

@pytest.fixture
def gateway_btc():
    gateway = APIGateway()
    gateway.configure(["bybit"], ["book"])
    symbols = gateway.exchanges["bybit"].symbols
    symbols.add("BTC/USDT")
    return gateway


class TestBybit:
    @pytest.mark.asyncio
    async def test_add_new_market_to_streams(self, gateway_btc):
        res = await gateway_btc.exchanges["bybit"].add_market_streams("ETH/USDT")
        assert res == MarketState.ADDED

    @pytest.mark.asyncio
    async def test_add_existing_market_to_streams(self, gateway_btc):
        res = await gateway_btc.exchanges["bybit"].add_market_streams("BTC/USDT")
        assert res == MarketState.EXISTING

    @pytest.mark.parametrize("test_input, expected",
                             [("BTC/USDT", "BTCUSDT"),
                              ("BTCUSDT", "BTCUSDT"),
                              pytest.param("BTC-USDT", "BTCUSDT",
                                           marks=pytest.mark.xfail(reason="'-' not supported"))])
    def test_format_symbols(self, test_input, expected):
        assert Bybit().format_symbols(test_input) == expected
