"""
backend/app/services/model_loader.py
================================================================
Estado de modelos obtenido por HTTP del servicio ML.
"""
from __future__ import annotations

from backend.app.services.ml_client import MLServiceError, models


def get_status() -> list[dict]:
    try:
        return models()
    except MLServiceError:
        return [{"name": name, "trained": False} for name in ("random_forest", "xgboost")]


def ensure_trained(name: str = "random_forest") -> bool:
    return any(row["name"] == name and row["trained"] for row in get_status())
