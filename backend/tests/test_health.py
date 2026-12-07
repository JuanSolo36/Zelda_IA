from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "Zelda"
    assert data["status"] == "online"


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "database" in data
    assert "version" in data
    assert "timestamp" in data


def test_personality_defaults_endpoint():
    response = client.get("/personality/defaults")
    assert response.status_code == 200
    data = response.json()
    assert "friendly" in data
    assert data["friendly"] == 0.85
    assert data["curiosity"] == 0.90
