"""API HTTP del proceso de inferencia ML."""
from __future__ import annotations

import os
import socket
import json

from fastapi import FastAPI, HTTPException

from backend.app.schemas.service_contracts import MLPredictRequest, MLPredictResponse
from ml.inference import AVAILABLE_MODELS, predict_with_artifact
from services.ml_service.artifacts import ArtifactUnavailable, load, manifest, verify

INSTANCE_ID = os.environ.get("ANEMIA_INSTANCE_ID") or socket.gethostname()
app = FastAPI(title="AnemIA ML service", version="3.0.0")


def _event(name: str, request: MLPredictRequest) -> None:
    print(json.dumps({"event": name, "run_id": request.identity.run_id,
                      "trace_id": request.identity.trace_id,
                      "model_version": request.identity.model_version,
                      "instance_id": INSTANCE_ID}), flush=True)


@app.get("/health/live")
def live():
    return {"status": "alive"}


@app.get("/health/ready")
def ready():
    try:
        for name in AVAILABLE_MODELS:
            verify(name)
    except (ArtifactUnavailable, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail={"code": "ML_UNAVAILABLE", "message": str(exc)}) from exc
    return {"status": "ready", "instance_id": INSTANCE_ID}


@app.get("/v1/models")
def models():
    entries = []
    for name in AVAILABLE_MODELS:
        declared = manifest()["models"][name]
        try:
            verify(name)
            trained = True
        except (ArtifactUnavailable, OSError):
            trained = False
        entries.append({"name": name, "trained": trained, "model_version": declared["sha256"],
                        "trained_at": declared.get("trained_at"), "metrics": declared.get("metrics", {}),
                        "features": declared["features"],
                        "classes": declared["classes"], "preprocessor": declared["preprocessor"]})
    return {"manifest_version": manifest()["manifest_version"],
            "service_version": manifest()["service_version"], "models": entries}


@app.post("/v1/predict", response_model=MLPredictResponse)
def predict(request: MLPredictRequest):
    try:
        entry = verify(request.model)
        if request.identity.model_version != entry["sha256"]:
            _event("model_version_mismatch", request)
            raise HTTPException(status_code=409, detail={"code": "MODEL_VERSION_MISMATCH",
                                                         "message": "Versión del modelo incompatible"})
        result = predict_with_artifact(request.case.model_dump(), request.model, load(request.model))
    except ArtifactUnavailable as exc:
        _event("artifact_unavailable", request)
        raise HTTPException(status_code=503, detail={"code": "ML_UNAVAILABLE", "message": str(exc)}) from exc
    _event("prediction_complete", request)
    return MLPredictResponse(identity=request.identity, served_by=INSTANCE_ID, **result)
