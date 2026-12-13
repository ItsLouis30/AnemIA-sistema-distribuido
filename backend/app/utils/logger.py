"""
backend/app/utils/logger.py
================================================================
Configuración centralizada de logging para el backend de AnemIA.
"""
from __future__ import annotations

import logging
import sys
import json
from datetime import datetime, timezone

_CONFIGURED = False


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        identity = getattr(record, "identity", {})
        return json.dumps({
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "run_id": identity.get("run_id"),
            "trace_id": identity.get("trace_id"),
            "model_version": identity.get("model_version"),
            "service_version": identity.get("service_version"),
            "instance_id": identity.get("instance_id"),
            "state": getattr(record, "state", None),
        }, ensure_ascii=False)


def setup_logging(level: int = logging.INFO) -> None:
    """Configura el logging raíz una sola vez (idempotente)."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(handler)
    # Evita que URLs con credenciales en query string (p. ej. Gemini) se
    # impriman completas en los logs informativos del contenedor.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Devuelve un logger con el namespace de AnemIA."""
    setup_logging()
    return logging.getLogger(f"anemia.{name}")
