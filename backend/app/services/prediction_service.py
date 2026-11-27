"""
backend/app/services/prediction_service.py
================================================================
Servicio de predicción: inferencia para un caso clínico individual.
"""
from __future__ import annotations

from backend.app.services.ml_client import predict
from backend.app.services.run_identity import new_identity


def predict_case(case: dict, model_name: str = "random_forest") -> dict:
    return predict(case, model_name, new_identity(model_name))
