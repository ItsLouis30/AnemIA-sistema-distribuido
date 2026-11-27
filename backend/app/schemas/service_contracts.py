"""Contratos internos v1 para la futura extracción de ML y XAI."""
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field

from backend.app.schemas.prediction_schema import CaseInput, ModelName

RunState = Literal["PENDING", "IN_PROGRESS", "COMPLETED", "DEGRADED", "FAILED"]
ErrorCode = Literal["VALIDATION_ERROR", "ML_UNAVAILABLE", "MODEL_VERSION_MISMATCH",
                    "XAI_UNAVAILABLE", "INTERNAL_ERROR"]


class ServiceIdentity(BaseModel):
    contract_version: Literal["v1"] = "v1"
    run_id: str = Field(min_length=32, max_length=36)
    trace_id: str = Field(min_length=32, max_length=36)
    service_version: str
    model_version: str
    instance_id: str


class MLPredictRequest(BaseModel):
    identity: ServiceIdentity
    case: CaseInput
    model: ModelName


class MLPredictResponse(BaseModel):
    identity: ServiceIdentity
    model: ModelName
    diagnosis_code: str
    diagnosis_label: str
    probability: float
    class_probabilities: Dict[str, float]
    hbc: float
    metrics: Dict[str, Any] = Field(default_factory=dict)
    served_by: str


class XAIExplainRequest(BaseModel):
    identity: ServiceIdentity
    case: CaseInput
    model: ModelName
    diagnosis_code: Optional[str] = None
    method: Literal["combined", "shap", "lime"] = "combined"


class XAIExplainResponse(BaseModel):
    identity: ServiceIdentity
    method_requested: Literal["combined", "shap", "lime"]
    method_effective: str
    factors: list[Dict[str, Any]]
    shap: Optional[Dict[str, Any]] = None
    lime: Optional[Dict[str, Any]] = None
    top_factor: Optional[str] = None
    served_by: str


class ServiceError(BaseModel):
    identity: ServiceIdentity
    code: ErrorCode
    message: str
    retryable: bool = False
    detail: Optional[str] = None
