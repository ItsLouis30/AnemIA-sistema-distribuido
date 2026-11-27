"""Identidad inmutable de una ejecución; preparada para cruzar HTTP en v3."""
from functools import lru_cache
import hashlib
import os
import socket
import uuid

from ml.inference import load_model, model_path

SERVICE_VERSION = "2.0.0"
INSTANCE_ID = os.environ.get("ANEMIA_INSTANCE_ID") or socket.gethostname()


@lru_cache(maxsize=4)
def model_version(name: str) -> str:
    path = model_path(name)
    if not os.path.isfile(path):
        load_model(name)  # conserva el fallback histórico de la v1
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def new_identity(model: str) -> dict:
    return {
        "contract_version": "v1",
        "run_id": str(uuid.uuid4()),
        "trace_id": str(uuid.uuid4()),
        "service_version": SERVICE_VERSION,
        "model_version": model_version(model),
        "instance_id": INSTANCE_ID,
    }
