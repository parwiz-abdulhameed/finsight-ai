"""DB gerektirmeyen API duman testleri."""
from fastapi.testclient import TestClient

from app.main import app


def test_health():
    with TestClient(app) as c:  # lifespan MinIO hatasini loglar, yutar
        assert c.get("/health").json() == {"status": "ok"}


def test_protected_routes_require_token():
    with TestClient(app) as c:
        assert c.get("/api/v1/receipts").status_code == 401
        assert c.post("/api/v1/chat", json={"question": "merhaba"}).status_code == 401
