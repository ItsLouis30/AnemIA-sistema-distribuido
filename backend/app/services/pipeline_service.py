"""
backend/app/services/pipeline_service.py
================================================================
Servicio de orquestación del sistema multiagente. Ejecuta el pipeline
completo de 6 agentes y persiste el resultado vía database_service.
"""
from __future__ import annotations

from agents.orchestrator_agent import Orchestrator
from backend.app.schemas.service_contracts import MLPredictRequest, MLPredictResponse, ServiceIdentity
from backend.app.services.database_service import persist_run
from backend.app.services.run_identity import new_identity
from backend.app.utils.logger import get_logger

logger = get_logger("pipeline")


def run_pipeline(case, model="random_forest"):
    identity = new_identity(model)
    request = MLPredictRequest(identity=ServiceIdentity(**identity), case=case, model=model)
    logger.info("run_started", extra={"identity": identity, "state": "IN_PROGRESS"})
    report = Orchestrator().run(request.case.model_dump(), model=request.model, identity=identity)
    if report["ok"]:
        prediction = report["prediction"]
        MLPredictResponse(identity=request.identity, served_by=prediction["ml_instance_id"], **{
            key: prediction[key] for key in (
                "model", "diagnosis_code", "diagnosis_label", "probability",
                "class_probabilities", "hbc", "metrics")
        })
    expl = report.get("explainability") or {}
    xai_degraded = not expl or not expl.get("factors") or any(
        (expl.get(key) or {}).get("method") not in (None, expected)
        for key, expected in (("lime", "lime"),)
    ) or (expl.get("shap") or {}).get("local", {}).get("method") not in (None, "shap")
    if report["ok"] and xai_degraded:
        report["degradation_code"] = "XAI_DEGRADED"
    report["state"] = "FAILED" if not report["ok"] else ("DEGRADED" if xai_degraded else "COMPLETED")
    report["persisted"] = persist_run(identity["run_id"], report) if report["ok"] else False
    logger.info("run_finished", extra={"identity": identity, "state": report["state"]})
    return report
