from fastapi.testclient import TestClient

from app.main import app


def test_app_serves_openapi():
    assert TestClient(app).get("/openapi.json").status_code == 200
