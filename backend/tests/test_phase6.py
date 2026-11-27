"""Contratos del gateway ante fallos de una réplica o respuesta ML inválida."""
import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import ml_client
from backend.app.services.run_identity import new_identity
from backend.tests.test_api import EXAMPLE_CASE


def test_public_predict_exposes_replica_id(ml_inprocess):
    response = TestClient(app).post("/predict", json={"case": EXAMPLE_CASE})
    assert response.status_code == 200
    assert response.json()["ml_instance_id"]


def test_invalid_ml_response_never_becomes_a_prediction(monkeypatch):
    monkeypatch.setattr(ml_client, "_request",
                        lambda *_args, **_kwargs: httpx.Response(200, json={"invalid": True}))
    with pytest.raises(ml_client.MLServiceError) as error:
        ml_client.predict(EXAMPLE_CASE, "random_forest", new_identity("random_forest"))
    assert error.value.status_code == 502


def test_model_version_conflict_is_explicit(monkeypatch):
    monkeypatch.setattr(ml_client, "_request",
                        lambda *_args, **_kwargs: httpx.Response(409, json={
                            "detail": {"code": "MODEL_VERSION_MISMATCH"}}))
    with pytest.raises(ml_client.MLServiceError) as error:
        ml_client.predict(EXAMPLE_CASE, "random_forest", new_identity("random_forest"))
    assert error.value.code == "MODEL_VERSION_MISMATCH" and error.value.status_code == 409


def test_ml_timeout_is_controlled(monkeypatch):
    class TimeoutClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def request(self, *_args, **_kwargs):
            raise httpx.ReadTimeout("replica lenta")

    monkeypatch.setattr(ml_client.httpx, "Client", TimeoutClient)
    monkeypatch.setattr(ml_client.time, "sleep", lambda *_: None)
    with pytest.raises(ml_client.MLServiceError) as error:
        ml_client.predict(EXAMPLE_CASE, "random_forest", new_identity("random_forest"))
    assert error.value.code == "ML_UNAVAILABLE" and error.value.status_code == 503
