from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_leagues():
    response = client.get("/api/leagues")
    assert response.status_code == 200
    assert set(response.json()) == {"ENG", "ESP", "GER", "ITA", "FRA"}
