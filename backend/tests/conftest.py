"""Adaptador de pruebas: gateway real con ML servido por ASGI en proceso."""
import pytest
from fastapi.testclient import TestClient

from backend.app.services import ml_client
from services.ml_service.main import app as ml_app


@pytest.fixture
def ml_inprocess(monkeypatch):
    service = TestClient(ml_app)
    monkeypatch.setattr(ml_client, "_request",
                        lambda method, path, **kwargs: service.request(method, path, **kwargs))
    return service
