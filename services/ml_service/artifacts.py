"""Acceso estricto a artefactos inmutables; nunca entrena modelos."""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import joblib

from ml.inference import AVAILABLE_MODELS, SAVED_MODELS_DIR

MANIFEST_PATH = Path(__file__).with_name("model_manifest.json")


class ArtifactUnavailable(Exception):
    pass


@lru_cache(maxsize=1)
def manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def _digest(path: str, size: int, mtime_ns: int) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify(name: str) -> dict:
    if name not in AVAILABLE_MODELS or name not in manifest()["models"]:
        raise ArtifactUnavailable("Modelo no declarado en el manifiesto")
    entry = manifest()["models"][name]
    path = Path(SAVED_MODELS_DIR) / entry["file"]
    if not path.is_file():
        raise ArtifactUnavailable(f"Artefacto ausente: {name}")
    stat = path.stat()
    if _digest(str(path), stat.st_size, stat.st_mtime_ns) != entry["sha256"]:
        raise ArtifactUnavailable(f"Checksum incompatible: {name}")
    return entry


@lru_cache(maxsize=4)
def _load(name: str, sha256: str):
    return joblib.load(Path(SAVED_MODELS_DIR) / manifest()["models"][name]["file"])


def load(name: str):
    entry = verify(name)
    return _load(name, entry["sha256"])
