import pytest

from app.middleware.gateway import APIGateway

@pytest.fixture
def bybit_gateway_two():
    gateway = APIGateway()
    gateway.configure(["bybit"], ["book", "kline"])
    return gateway

class TestGateway:
    def test_bybit_two_endpoints(self, bybit_gateway_two):
        # exchange object is initialized with two events
        assert "book" in bybit_gateway_two.endpoints and "kline" in bybit_gateway_two.endpoints
        # exchange object only stores the exchange of interest
        assert len(bybit_gateway_two.exchanges) == 1 and "bybit" in bybit_gateway_two.exchanges
        # exchange object does not store the other default exchange
        assert "binance" not in bybit_gateway_two.exchanges
