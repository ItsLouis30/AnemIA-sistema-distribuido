"""Frontera HTTP del gateway con el servicio XAI."""
from __future__ import annotations

import os

import httpx

from backend.app.schemas.service_contracts import XAIExplainRequest, XAIExplainResponse, ServiceIdentity

XAI_SERVICE_URL = os.environ.get("XAI_SERVICE_URL", "http://localhost:8002").rstrip("/")
TIMEOUT = httpx.Timeout(connect=1.0, read=float(os.environ.get("XAI_READ_TIMEOUT", "20")),
                        write=3.0, pool=1.0)


class XAIServiceError(Exception):
    def __init__(self, code: str = "XAI_UNAVAILABLE", message: str = "Servicio XAI no disponible",
                 status_code: int = 503):
        self.code = code
        self.status_code = status_code
        super().__init__(message)


def _request(payload: dict) -> httpx.Response:
    try:
        with httpx.Client(base_url=XAI_SERVICE_URL, timeout=TIMEOUT) as client:
            return client.post("/v1/explanations", json=payload)
    except (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError) as exc:
        raise XAIServiceError() from exc


def explain(case: dict, model: str, identity: dict, diagnosis_code: str | None = None,
            method: str = "combined") -> dict:
    request = XAIExplainRequest(identity=ServiceIdentity(**identity), case=case,
                                model=model, diagnosis_code=diagnosis_code, method=method)
    response = _request(request.model_dump())
    if response.status_code == 409:
        raise XAIServiceError("MODEL_VERSION_MISMATCH", "Versión XAI incompatible", 409)
    if response.status_code != 200:
        raise XAIServiceError()
    try:
        result = XAIExplainResponse.model_validate(response.json())
    except (ValueError, TypeError) as exc:
        raise XAIServiceError("XAI_UNAVAILABLE", "Respuesta XAI inválida", 502) from exc
    if (result.identity.run_id != identity["run_id"] or
            result.identity.trace_id != identity["trace_id"] or
            result.identity.model_version != identity["model_version"] or
            result.method_requested != method):
        raise XAIServiceError("MODEL_VERSION_MISMATCH", "Identidad XAI incompatible", 502)
    return result.model_dump(exclude={"identity", "served_by"}) | {"xai_instance_id": result.served_by}
