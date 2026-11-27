"""
backend/app/services/explainability_service.py
================================================================
Servicio de explicabilidad: envuelve los explicadores SHAP y LIME.
"""
from __future__ import annotations

from backend.app.services.run_identity import new_identity
from backend.app.services.xai_client import explain


def shap_explanation(case: dict, model_name: str = "random_forest") -> dict:
    return explain(case, model_name, new_identity(model_name), method="shap")["shap"]


def lime_explanation(case: dict, model_name: str = "random_forest") -> dict:
    return explain(case, model_name, new_identity(model_name), method="lime")["lime"]
