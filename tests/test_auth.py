from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def test_register_login_and_me():
    email = f"{uuid4().hex}@example.com"
    password = "a-strong-password"
    with TestClient(app) as client:
        body = {"email": email, "password": password}
        assert client.post("/auth/register", json=body).status_code == 201
        assert client.post("/auth/register", json=body).status_code == 409
        bad = client.post("/auth/login", data={"username": email, "password": "wrong"})
        assert bad.status_code == 401
        good = client.post("/auth/login", data={"username": email, "password": password})
        headers = {"Authorization": f"Bearer {good.json()['access_token']}"}
        assert client.get("/auth/me", headers=headers).json()["role"] == "user"
        assert client.get("/auth/me").status_code == 401
