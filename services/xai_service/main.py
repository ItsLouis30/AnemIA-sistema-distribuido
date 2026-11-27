"""API XAI aislada del gateway, con concurrencia acotada."""
from __future__ import annotations

import json
import os
import socket
import threading

from fastapi import FastAPI, HTTPException

from backend.app.schemas.service_contracts import XAIExplainRequest, XAIExplainResponse
from explainability import lime_explainer, shap_explainer
from ml.inference import AVAILABLE_MODELS
from services.ml_service.artifacts import ArtifactUnavailable, verify

INSTANCE_ID = os.environ.get("ANEMIA_INSTANCE_ID") or socket.gethostname()
_SLOTS = threading.BoundedSemaphore(value=1)  # LIME usa estado aleatorio interno.
app = FastAPI(title="AnemIA XAI service", version="4.0.0")


def _event(name: str, request: XAIExplainRequest, effective: str | None = None) -> None:
    print(json.dumps({"event": name, "run_id": request.identity.run_id,
                      "trace_id": request.identity.trace_id,
                      "model_version": request.identity.model_version,
                      "instance_id": INSTANCE_ID, "method_effective": effective}), flush=True)


@app.get("/health/live")
def live():
    return {"status": "alive"}


@app.get("/health/ready")
def ready():
    try:
        for name in AVAILABLE_MODELS:
            verify(name)
    except (ArtifactUnavailable, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail={"code": "XAI_UNAVAILABLE"}) from exc
    return {"status": "ready", "instance_id": INSTANCE_ID}


@app.post("/v1/explanations", response_model=XAIExplainResponse)
def explain(request: XAIExplainRequest):
    if not _SLOTS.acquire(timeout=0.1):
        raise HTTPException(status_code=429, detail={"code": "XAI_BUSY"})
    try:
        entry = verify(request.model)
        if request.identity.model_version != entry["sha256"]:
            _event("model_version_mismatch", request)
            raise HTTPException(status_code=409, detail={"code": "MODEL_VERSION_MISMATCH"})
        if request.diagnosis_code is not None and request.diagnosis_code not in entry["classes"]:
            raise HTTPException(status_code=422, detail={"code": "VALIDATION_ERROR"})

        case = request.case.model_dump()
        shap = None
        lime = None
        if request.method in ("combined", "shap"):
            shap = {"global": shap_explainer.global_importance(request.model),
                    "local": shap_explainer.local_explanation(case, request.model)}
        if request.method in ("combined", "lime"):
            lime = lime_explainer.local_explanation(case, request.model)

        factors = ((shap or {}).get("local") or {}).get("factors") or (lime or {}).get("factors") or \
            (shap or {}).get("global") or []
        methods = [((shap or {}).get("local") or {}).get("method"), (lime or {}).get("method")]
        effective = "+".join(value for value in methods if value)
        result = XAIExplainResponse(
            identity=request.identity, method_requested=request.method,
            method_effective=effective, factors=factors, shap=shap, lime=lime,
            top_factor=factors[0]["label"] if factors else "—", served_by=INSTANCE_ID,
        )
        _event("explanation_complete", request, effective)
        return result
    except ArtifactUnavailable as exc:
        _event("artifact_unavailable", request)
        raise HTTPException(status_code=503, detail={"code": "XAI_UNAVAILABLE"}) from exc
    finally:
        _SLOTS.release()
