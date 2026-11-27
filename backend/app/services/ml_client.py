"""Única frontera del gateway con el proceso ML."""
from __future__ import annotations

import os
import time

import httpx

from backend.app.schemas.service_contracts import MLPredictRequest, MLPredictResponse, ServiceIdentity

ML_SERVICE_URL = os.environ.get("ML_SERVICE_URL", "http://localhost:8001").rstrip("/")
TIMEOUT = httpx.Timeout(connect=1.0, read=8.0, write=3.0, pool=1.0)


class MLServiceError(Exception):
    def __init__(self, code: str = "ML_UNAVAILABLE", message: str = "Servicio ML no disponible",
                 status_code: int = 503):
        self.code = code
        self.status_code = status_code
        super().__init__(message)


def _request(method: str, path: str, **kwargs) -> httpx.Response:
    # Un único reintento conserva el mismo cuerpo e IDs; /v1/predict no tiene efectos laterales.
    for attempt in range(2):
        try:
            with httpx.Client(base_url=ML_SERVICE_URL, timeout=TIMEOUT) as client:
                response = client.request(method, path, **kwargs)
            if response.status_code in (502, 503, 504) and attempt == 0:
                time.sleep(0.1)
                continue
            return response
        except (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError) as exc:
            if attempt == 0:
                time.sleep(0.1)
                continue
            raise MLServiceError() from exc
    raise MLServiceError()


def predict(case: dict, model: str, identity: dict) -> dict:
    request = MLPredictRequest(identity=ServiceIdentity(**identity), case=case, model=model)
    response = _request("POST", "/v1/predict", json=request.model_dump())
    if response.status_code != 200:
        if response.status_code == 409:
            raise MLServiceError("MODEL_VERSION_MISMATCH", "Versión del modelo incompatible", 409)
        raise MLServiceError()
    try:
        result = MLPredictResponse.model_validate(response.json())
    except (ValueError, TypeError) as exc:
        raise MLServiceError("ML_UNAVAILABLE", "Respuesta ML inválida", 502) from exc
    if (result.identity.run_id != identity["run_id"] or
            result.identity.trace_id != identity["trace_id"] or
            result.identity.model_version != identity["model_version"] or
            result.model != model):
        raise MLServiceError("MODEL_VERSION_MISMATCH", "Identidad ML incompatible", 502)
    return result.model_dump(exclude={"identity", "served_by"}) | {"ml_instance_id": result.served_by}


def models() -> list[dict]:
    response = _request("GET", "/v1/models")
    if response.status_code != 200:
        raise MLServiceError()
    try:
        payload = response.json()
        return payload["models"]
    except (ValueError, KeyError, TypeError) as exc:
        raise MLServiceError("ML_UNAVAILABLE", "Respuesta de modelos inválida", 502) from exc


def ready() -> bool:
    try:
        response = _request("GET", "/health/ready")
        return response.status_code == 200 and response.json().get("status") == "ready"
    except (MLServiceError, ValueError):
        return False
