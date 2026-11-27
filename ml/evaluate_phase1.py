"""Evaluación comparable y regenerable de la Fase 1 sobre test temporal 2025.

Uso: python -m ml.evaluate_phase1. Lee artefactos existentes, nunca los entrena
ni sobrescribe. Escribe JSON y figuras en docs/evidence/phase1/.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import xgboost
import shap
from sklearn.preprocessing import LabelEncoder

from ml.evaluate_models import compute_metrics
from ml.preprocessing_pipeline import CLASS_ORDER, FEATURE_COLUMNS, TARGET, classify_anemia
from ml.training_utils import load_year_frames

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "docs" / "evidence" / "phase1"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def evaluate() -> dict:
    train_path = ROOT / "data/dataset2024.csv"
    test_path = ROOT / "data/dataset2025.csv"
    train, test = load_year_frames([str(train_path)], [str(test_path)])
    labels = LabelEncoder().fit(CLASS_ORDER)
    truth = labels.transform(test[TARGET])
    x_test = test[FEATURE_COLUMNS]
    predicted_rule = labels.transform([
        classify_anemia(float(hbc), float(age)).code
        for hbc, age in zip(test.Hbc, test.EdadMeses)
    ])

    results = {"regla_normativa": compute_metrics(truth, predicted_rule, labels)}
    artifacts = {}
    for name in ("random_forest", "xgboost"):
        path = ROOT / "ml/saved_models" / f"{name}.joblib"
        artifact = joblib.load(path)
        if list(artifact["label_encoder"].classes_) != list(labels.classes_):
            raise ValueError(f"Orden de clases incompatible: {name}")
        pipeline = artifact["pipeline"]
        results[name] = compute_metrics(
            truth, pipeline.predict(x_test), labels, pipeline.predict_proba(x_test)
        )
        artifacts[name] = {"sha256": sha256(path), "bytes": path.stat().st_size}

    report = {
        "method": "train 2024 / test 2025; deduplicación interna y exclusión de filas idénticas train-test",
        "n_train": len(train), "n_test": len(test),
        "class_order": list(labels.classes_),
        "datasets": {p.name: {"sha256": sha256(p), "bytes": p.stat().st_size}
                     for p in (train_path, test_path)},
        "artifacts": artifacts,
        "evaluator_sha256": sha256(Path(__file__)),
        "versions": {"pandas": pd.__version__, "numpy": np.__version__,
                     "sklearn": sklearn.__version__, "xgboost": xgboost.__version__,
                     "shap": shap.__version__, "matplotlib": matplotlib.__version__},
        "metrics": results,
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "comparison.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    names = list(results)
    for metric, ylabel, filename in (
        ("accuracy", "Exactitud", "accuracy.png"),
        ("balanced_accuracy", "Exactitud balanceada", "balanced_accuracy.png"),
        ("f1_macro", "F1 macro", "f1_macro.png"),
    ):
        fig, ax = plt.subplots(figsize=(7, 4))
        values = [results[name][metric] for name in names]
        bars = ax.bar(["Regla", "Random Forest", "XGBoost"], values,
                      color=["#087f8c", "#d9902f", "#5b67b7"])
        ax.bar_label(bars, fmt="%.4f", padding=3)
        ax.set_ylim(0, 1.08)
        ax.set_ylabel(ylabel)
        ax.set_title(f"Test temporal 2025: {len(test):,} casos")
        fig.tight_layout()
        fig.savefig(OUTPUT / filename, dpi=160)
        plt.close(fig)

    for name in names:
        matrix = np.asarray(results[name]["confusion_matrix"])
        fig, ax = plt.subplots(figsize=(6.8, 5.7))
        ax.imshow(matrix, cmap="Blues")
        for row in range(4):
            for col in range(4):
                ax.text(col, row, str(matrix[row, col]), ha="center", va="center")
        ax.set_xticks(range(4), labels.classes_, rotation=35, ha="right")
        ax.set_yticks(range(4), labels.classes_)
        ax.set_xlabel("Predicción")
        ax.set_ylabel("Etiqueta 2025")
        ax.set_title(name.replace("_", " ").title())
        fig.tight_layout()
        fig.savefig(OUTPUT / f"confusion_{name}.png", dpi=160)
        plt.close(fig)
    return report


if __name__ == "__main__":
    report = evaluate()
    for name, metrics in report["metrics"].items():
        print(name, metrics["accuracy"], metrics["balanced_accuracy"], metrics["f1_macro"])
