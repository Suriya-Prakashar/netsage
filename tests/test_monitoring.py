from fastapi.testclient import TestClient

from app.main import app


def test_request_id_and_protected_metrics():
    client = TestClient(app)
    assert client.get("/health").headers["X-Request-ID"]
    assert client.get("/metrics").status_code == 401
