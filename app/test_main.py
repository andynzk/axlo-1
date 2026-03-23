from fastapi.testclient import TestClient

from .main import app

client = TestClient(app)

def test_get_symbols():
    response = client.get("/api/v1/symbols/")
    assert response.status_code == 200
    assert isinstance(response.json()["symbols"], dict)

def test_get_symbols_exchange():
    response = client.get("/api/v1/symbols/", params={"exchange": "bybit"})
    assert response.status_code == 200
    assert isinstance(response.json()["symbols"], list)
