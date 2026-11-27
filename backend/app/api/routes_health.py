"""
backend/app/api/routes_health.py
================================================================
  GET /health        — verificación de estado general.
  GET /models/status — estado y métricas de los modelos en memoria.
"""
from __future__ import annotations

from fastapi import APIRouter, Response

from backend.app.core.config import get_settings
from backend.app.core.database import db_available
from backend.app.services.model_loader import get_status
from ml.inference import is_trained

router = APIRouter(tags=["health"])
settings = get_settings()


@router.get("/health/live")
def live():
    return {"status": "alive"}


@router.get("/health/ready")
def ready(response: Response):
    models_ready = all(is_trained(name) for name in ("random_forest", "xgboost"))
    database_ready = db_available(refresh=True)
    if not models_ready or not database_ready:
        response.status_code = 503
    return {"status": "ready" if models_ready and database_ready else "not_ready",
            "database": "connected" if database_ready else "unavailable",
            "models_ready": models_ready}


@router.get("/health")
def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "database": "connected" if db_available() else "unavailable",
        "models": get_status(),
    }


@router.get("/models/status")
def models_status():
    return {"models": get_status()}
