"""Contrato público e interno verificable sin los modelos privados .joblib."""
import pytest
from pydantic import ValidationError

from backend.app.main import app as gateway
from backend.app.schemas.service_contracts import (
    MLPredictRequest,
    MLPredictResponse,
    ServiceIdentity,
    XAIExplainRequest,
    XAIExplainResponse,
)
from backend.tests.test_api import EXAMPLE_CASE
from services.ml_service.main import app as ml_app
from services.xai_service.main import app as xai_app


IDENTITY = {
    "contract_version": "v1", "run_id": "a" * 36, "trace_id": "b" * 36,
    "service_version": "4.0.0", "model_version": "c" * 64, "instance_id": "gateway-1",
}


def test_public_and_internal_paths_remain_available():
    assert {"/predict", "/agents/run", "/explain/shap", "/explain/lime"} <= set(gateway.openapi()["paths"])
    assert "/v1/predict" in ml_app.openapi()["paths"]
    assert "/v1/explanations" in xai_app.openapi()["paths"]


def test_ml_contract_roundtrip_and_version_gate():
    request = MLPredictRequest.model_validate({"identity": IDENTITY,
                                               "case": EXAMPLE_CASE, "model": "random_forest"})
    assert request.identity.contract_version == "v1"
    response = MLPredictResponse.model_validate({
        "identity": request.identity.model_dump(), "model": request.model,
        "diagnosis_code": "Normal", "diagnosis_label": "Normal", "probability": 99.0,
        "class_probabilities": {"Normal": 0.99}, "hbc": 11.06,
        "served_by": "ml-1",
    })
    assert response.served_by == "ml-1"
    with pytest.raises(ValidationError):
        MLPredictRequest.model_validate({"identity": {**IDENTITY, "contract_version": "v2"},
                                         "case": EXAMPLE_CASE, "model": "random_forest"})
    with pytest.raises(ValidationError):
        ServiceIdentity.model_validate({key: value for key, value in IDENTITY.items()
                                        if key != "model_version"})


def test_xai_contract_keeps_identity_and_method():
    request = XAIExplainRequest.model_validate({
        "identity": IDENTITY, "case": EXAMPLE_CASE,
        "model": "random_forest", "method": "combined",
    })
    response = XAIExplainResponse.model_validate({
        "identity": request.identity.model_dump(), "method_requested": request.method,
        "method_effective": "shap+lime", "factors": [], "served_by": "xai-1",
    })
    assert response.identity.trace_id == request.identity.trace_id
    with pytest.raises(ValidationError):
        XAIExplainRequest.model_validate({"identity": IDENTITY, "case": EXAMPLE_CASE,
                                          "model": "random_forest", "method": "unknown"})
