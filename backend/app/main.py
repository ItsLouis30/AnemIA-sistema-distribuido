"""
backend/app/main.py
================================================================
Punto de entrada de la API FastAPI de AnemIA.

Ejecución local (desde la raíz del repo):
    uvicorn backend.app.main:app --reload --port 8000
o bien:
    cd backend && uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

# Garantiza que la raíz del repo esté en sys.path (paquetes ml/agents/...).
import backend.app  # noqa: F401

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api import (
    routes_agents,
    routes_dashboard,
    routes_explainability,
    routes_health,
    routes_prediction,
)
from backend.app.core.config import get_settings
from backend.app.core.security import allow_request
from backend.app.core.database import init_db
from backend.app.api import routes_chat
from backend.app.utils.logger import get_logger

logger = get_logger("main")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando %s (%s)", settings.app_name, settings.environment)
    try:
        init_db()
    except Exception:  # noqa: BLE001
        logger.warning("init_db() falló; la API seguirá sin persistencia")
    yield
    logger.info("Apagando %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="Sistema multiagente con ML y XAI para anemia infantil en Puno, Perú.",
    version="4.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Admin-Token"],
)


@app.middleware("http")
async def request_limits(request: Request, call_next):
    if request.url.path.startswith("/health") or request.method == "OPTIONS":
        return await call_next(request)
    if request.headers.get("content-length"):
        try:
            if int(request.headers["content-length"]) > settings.max_request_bytes:
                return JSONResponse({"detail": {"code": "REQUEST_TOO_LARGE"}}, status_code=413)
        except ValueError:
            return JSONResponse({"detail": {"code": "INVALID_LENGTH"}}, status_code=400)
    body = await request.body()
    if len(body) > settings.max_request_bytes:
        return JSONResponse({"detail": {"code": "REQUEST_TOO_LARGE"}}, status_code=413)
    client = request.client.host if request.client else "unknown"
    if not allow_request(client):
        return JSONResponse({"detail": {"code": "RATE_LIMITED"}}, status_code=429,
                            headers={"Retry-After": "60"})
    return await call_next(request)

app.include_router(routes_health.router)
app.include_router(routes_prediction.router)
app.include_router(routes_explainability.router)
app.include_router(routes_agents.router)
app.include_router(routes_chat.router)
app.include_router(routes_dashboard.router)


@app.get("/", tags=["root"])
def root():
    return {
        "app": settings.app_name,
        "version": "2.0.0",
        "docs": "/docs",
        "endpoints": [
            "/health", "/models/status", "/predict",
            "/explain/shap", "/explain/lime",
            "/agents/run", "/agents/logs", "/dashboard",
        ],
    }
