"""Contrato XAI y degradación parcial comprobada desde el gateway."""
import threading

import httpx
from fastapi.testclient import TestClient

from backend.app.main import app as gateway_app
from backend.app.services import xai_client
from backend.app.services.run_identity import new_identity
from backend.tests.test_api import EXAMPLE_CASE
from services.ml_service import artifacts
from services.xai_service import main as xai_main


def test_xai_contract_preserves_explanations(ml_inprocess):
    identity = new_identity("random_forest")
    payload = {"identity": identity, "case": EXAMPLE_CASE, "model": "random_forest",
               "diagnosis_code": "Normal", "method": "combined"}
    response = TestClient(xai_main.app).post("/v1/explanations", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["identity"]["trace_id"] == identity["trace_id"]
    assert result["method_requested"] == "combined"
    assert result["method_effective"]
    assert result["shap"]["local"]["factors"]
    assert result["lime"]["factors"]
    assert result["served_by"]


def test_legacy_explanation_routes_keep_their_shapes(ml_inprocess):
    gateway = TestClient(gateway_app)
    shap = gateway.post("/explain/shap", json={"case": EXAMPLE_CASE})
    lime = gateway.post("/explain/lime", json={"case": EXAMPLE_CASE})
    assert shap.status_code == lime.status_code == 200
    assert "global" in shap.json() and "local" in shap.json()
    assert "method" in lime.json() and "factors" in lime.json()


def test_xai_rejects_wrong_version(ml_inprocess):
    identity = {**new_identity("random_forest"), "model_version": "0" * 64}
    response = TestClient(xai_main.app).post("/v1/explanations", json={
        "identity": identity, "case": EXAMPLE_CASE, "model": "random_forest", "method": "shap"})
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MODEL_VERSION_MISMATCH"


def test_xai_missing_artifact_does_not_train(monkeypatch, tmp_path):
    monkeypatch.setattr(artifacts, "SAVED_MODELS_DIR", str(tmp_path))
    assert TestClient(xai_main.app).get("/health/ready").status_code == 503
    response = TestClient(xai_main.app).post("/v1/explanations", json={
        "identity": new_identity("random_forest"), "case": EXAMPLE_CASE,
        "model": "random_forest", "method": "shap"})
    assert response.status_code == 503
    assert list(tmp_path.iterdir()) == []


def test_xai_concurrency_is_bounded(monkeypatch):
    slots = threading.BoundedSemaphore(1)
    slots.acquire()
    monkeypatch.setattr(xai_main, "_SLOTS", slots)
    response = TestClient(xai_main.app).post("/v1/explanations", json={
        "identity": new_identity("random_forest"), "case": EXAMPLE_CASE,
        "model": "random_forest", "method": "shap"})
    assert response.status_code == 429
    slots.release()


def test_gateway_preserves_prediction_when_xai_fails_and_recovers(monkeypatch, ml_inprocess):
    gateway = TestClient(gateway_app)
    monkeypatch.setattr("backend.app.services.pipeline_service.persist_run", lambda *_: True)
    restored = xai_client._request

    def offline(_payload):
        raise xai_client.XAIServiceError()

    monkeypatch.setattr(xai_client, "_request", offline)
    failed = gateway.post("/agents/run", json={"case": EXAMPLE_CASE}).json()
    assert failed["ok"] is True and failed["state"] == "DEGRADED"
    assert failed["degradation_code"] == "XAI_DEGRADED"
    assert failed["xai_error_code"] == "XAI_UNAVAILABLE"
    assert failed["prediction"]["diagnosis_code"] and failed["recommendation"]
    assert failed["explainability"] is None
    assert gateway.post("/explain/shap", json={"case": EXAMPLE_CASE}).status_code == 503

    monkeypatch.setattr(xai_client, "_request", restored)
    recovered = gateway.post("/agents/run", json={"case": EXAMPLE_CASE}).json()
    assert recovered["ok"] is True and recovered["explainability"]
    assert recovered["explainability"]["shap"]["local"]["factors"]


def test_xai_http_timeout_is_controlled(monkeypatch):
    class TimeoutClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def post(self, *_args, **_kwargs):
            raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(xai_client.httpx, "Client", TimeoutClient)
    try:
        xai_client.explain(EXAMPLE_CASE, "random_forest", new_identity("random_forest"))
    except xai_client.XAIServiceError as exc:
        assert exc.code == "XAI_UNAVAILABLE" and exc.status_code == 503
    else:
        raise AssertionError("El timeout XAI debe degradar de forma controlada")
