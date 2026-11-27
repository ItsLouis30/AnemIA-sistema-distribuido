"""Genera fuera del servidor el manifiesto de artefactos ya entrenados."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path

import joblib

from ml.inference import AVAILABLE_MODELS, model_path

OUTPUT = Path(__file__).with_name("model_manifest.json")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build() -> dict:
    models = {}
    for name in AVAILABLE_MODELS:
        path = Path(model_path(name))
        if not path.is_file():
            raise FileNotFoundError(f"Falta el artefacto: {path}")
        artifact = joblib.load(path)
        models[name] = {
            "file": path.name,
            "sha256": sha256(path),
            "classes": [str(value) for value in artifact["label_encoder"].classes_],
            "features": [str(value) for value in artifact["pipeline"].named_steps[
                "preprocessor"].feature_names_in_],
            "preprocessor": type(artifact["pipeline"].named_steps["preprocessor"]).__name__,
            "trained_at": artifact.get("trained_at"),
            "metrics": artifact.get("metrics", {}),
        }
    return {
        "manifest_version": "v1",
        "service_version": "3.0.0",
        "libraries": {package: importlib.metadata.version(package) for package in
                      ("scikit-learn", "xgboost", "joblib", "numpy")},
        "models": models,
    }


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Manifiesto generado: {OUTPUT}")
