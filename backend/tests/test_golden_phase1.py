"""Casos sintéticos fijados a los artefactos evaluados en Fase 1."""
import json
from pathlib import Path

import pytest

from ml.inference import is_trained, predict
from ml.preprocessing_pipeline import classify_anemia, correct_hemoglobin_for_altitude

CASES = json.loads((Path(__file__).parent / "golden_phase1.json").read_text(encoding="utf-8"))
BASE = {
    "Prov_EESS": "SANROMAN", "Dist_EESS": "JULIACA", "Sexo": "F",
    "Juntos": 0, "SIS": 1, "Qaliwarma": 0, "Cred": 1,
    "Suplementacion": 1, "Consejeria": 0, "Sesion": 0,
    "ProvinciaREN": "SANROMAN", "DistritoREN": "JULIACA",
}


@pytest.mark.parametrize("golden", CASES)
def test_golden_clinical_and_models(golden):
    case = {**BASE, "EdadMeses": golden["age"], "Hemoglobina": golden["hb"],
            "AlturaREN": golden["altitude"]}
    hbc = correct_hemoglobin_for_altitude(golden["hb"], golden["altitude"])
    assert hbc == golden["hbc"]
    assert classify_anemia(hbc, golden["age"]).code == golden["rule"]
    if not all(is_trained(name) for name in ("random_forest", "xgboost")):
        pytest.skip("Los artefactos .joblib no están disponibles")
    for name in ("random_forest", "xgboost"):
        result = predict(case, name)
        assert result["hbc"] == hbc
        assert result["diagnosis_code"] == golden[name]
