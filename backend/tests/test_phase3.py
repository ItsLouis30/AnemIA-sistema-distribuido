"""Paridad, contratos y recuperación del límite HTTP ML."""
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app as gateway_app
from backend.app.services import ml_client
from backend.app.services.run_identity import new_identity
from backend.tests.test_api import EXAMPLE_CASE
from services.ml_service.main import app as ml_app
from services.ml_service import artifacts

GOLDEN = json.loads((Path(__file__).parent / "golden_phase1.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("golden", GOLDEN)
@pytest.mark.parametrize("model", ("random_forest", "xgboost"))
def test_ml_http_matches_golden(ml_inprocess, golden, model):
    case = {**EXAMPLE_CASE, "EdadMeses": golden["age"], "Hemoglobina": golden["hb"],
            "AlturaREN": golden["altitude"]}
    identity = new_identity(model)
    response = ml_inprocess.post("/v1/predict", json={"identity": identity, "case": case,
                                                       "model": model})
    assert response.status_code == 200
    body = response.json()
    assert body["identity"]["run_id"] == identity["run_id"]
    assert body["diagnosis_code"] == golden[model]
    assert body["hbc"] == golden["hbc"]


def test_ml_rejects_wrong_model_version(ml_inprocess):
    identity = {**new_identity("random_forest"), "model_version": "0" * 64}
    response = ml_inprocess.post("/v1/predict", json={"identity": identity,
                                                       "case": EXAMPLE_CASE,
                                                       "model": "random_forest"})
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MODEL_VERSION_MISMATCH"


def test_missing_artifact_is_unready_and_does_not_train(monkeypatch, ml_inprocess, tmp_path):
    monkeypatch.setattr(artifacts, "SAVED_MODELS_DIR", str(tmp_path))
    assert ml_inprocess.get("/health/ready").status_code == 503
    response = ml_inprocess.post("/v1/predict", json={
        "identity": new_identity("random_forest"), "case": EXAMPLE_CASE,
        "model": "random_forest"})
    assert response.status_code == 503
    assert list(tmp_path.iterdir()) == []


def test_gateway_reports_failure_and_recovers_without_restart(monkeypatch, ml_inprocess):
    service = ml_inprocess
    gateway = TestClient(gateway_app)
    monkeypatch.setattr("backend.app.services.pipeline_service.persist_run", lambda *_: True)

    def offline(_method, _path, **_kwargs):
        raise ml_client.MLServiceError()

    monkeypatch.setattr(ml_client, "_request", offline)
    failed = gateway.post("/agents/run", json={"case": EXAMPLE_CASE}).json()
    assert failed["ok"] is False and failed["state"] == "FAILED"
    assert failed["error_code"] == "ML_UNAVAILABLE" and failed["prediction"] is None
    assert gateway.post("/predict", json={"case": EXAMPLE_CASE}).status_code == 503

    monkeypatch.setattr(ml_client, "_request",
                        lambda method, path, **kwargs: service.request(method, path, **kwargs))
    recovered = gateway.post("/agents/run", json={"case": EXAMPLE_CASE}).json()
    assert recovered["ok"] is True
    assert recovered["prediction"]["diagnosis_code"]
    assert recovered["run_id"] != failed["run_id"]


def test_one_retry_keeps_same_request_body(monkeypatch):
    calls = []

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def request(self, method, path, **kwargs):
            calls.append((method, path, kwargs))
            if len(calls) == 1:
                raise httpx.ConnectError("offline")
            return httpx.Response(200, json={"status": "ready"})

    monkeypatch.setattr(ml_client.httpx, "Client", FakeClient)
    response = ml_client._request("GET", "/health/ready")
    assert response.status_code == 200 and len(calls) == 2
    assert calls[0] == calls[1]
