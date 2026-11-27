"""Identidad de ejecución basada en el manifiesto compartido con ML."""
import json
import os
import socket
import uuid
from functools import lru_cache
from pathlib import Path

SERVICE_VERSION = "3.0.0"
INSTANCE_ID = os.environ.get("ANEMIA_INSTANCE_ID") or socket.gethostname()
MANIFEST_PATH = Path(__file__).resolve().parents[3] / "services/ml_service/model_manifest.json"


@lru_cache(maxsize=1)
def _manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def model_version(name: str) -> str:
    return _manifest()["models"][name]["sha256"]


def new_identity(model: str) -> dict:
    return {
        "contract_version": "v1",
        "run_id": str(uuid.uuid4()),
        "trace_id": str(uuid.uuid4()),
        "service_version": SERVICE_VERSION,
        "model_version": model_version(model),
        "instance_id": INSTANCE_ID,
    }
