"""Demostración sintética de arranque, degradación XAI y recuperación ML.

Ejecutar desde la raíz con Docker Compose levantado. No elimina volúmenes.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import httpx

CASE = {
    "Prov_EESS": "SANROMAN", "Dist_EESS": "JULIACA", "Sexo": "F",
    "EdadMeses": 53.62, "Juntos": 0, "SIS": 1, "Qaliwarma": 0,
    "Cred": 1, "Suplementacion": 1, "Consejeria": 0, "Sesion": 0,
    "Hemoglobina": 13.7, "ProvinciaREN": "SANROMAN",
    "DistritoREN": "JULIACA", "AlturaREN": 3877,
}


def command(*args: str) -> str:
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout.strip()


def post(client: httpx.Client, path: str) -> dict:
    response = client.post(path, json={"case": CASE, "model": "random_forest"})
    body = response.json()
    return {"status": response.status_code, "state": body.get("state"),
            "diagnosis_code": (body.get("prediction") or body).get("diagnosis_code"),
            "ml_instance_id": (body.get("prediction") or body).get("ml_instance_id"),
            "degradation_code": body.get("degradation_code")}


def ready(client: httpx.Client, attempts: int = 30) -> None:
    for _ in range(attempts):
        try:
            if client.get("/health/ready").status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(2)
    raise RuntimeError("Gateway no recuperó readiness")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence: dict = {"case": "synthetic_juliaca", "steps": {}}
    with httpx.Client(base_url=args.url, timeout=90) as client:
        ready(client)
        evidence["steps"]["baseline"] = post(client, "/agents/run")
        try:
            command("docker", "compose", "stop", "xai-service")
            evidence["steps"]["xai_down"] = post(client, "/agents/run")
        finally:
            command("docker", "compose", "up", "-d", "xai-service")
        replicas = command("docker", "compose", "ps", "-q", "ml-service").splitlines()
        if len(replicas) != 2:
            raise RuntimeError(f"Se esperaban dos réplicas ML; se encontraron {len(replicas)}")
        try:
            command("docker", "stop", replicas[0])
            evidence["steps"]["one_ml_down"] = [post(client, "/predict") for _ in range(8)]
        finally:
            command("docker", "compose", "up", "-d", "--scale", "ml-service=2")
        ready(client)
        evidence["steps"]["recovered"] = [post(client, "/predict") for _ in range(8)]
    evidence["passed"] = (
        evidence["steps"]["baseline"]["diagnosis_code"] == "Normal"
        and evidence["steps"]["xai_down"]["state"] == "DEGRADED"
        and all(x["status"] == 200 and x["diagnosis_code"] == "Normal"
                for step in ("one_ml_down", "recovered") for x in evidence["steps"][step])
        and len({x["ml_instance_id"] for x in evidence["steps"]["recovered"]}) == 2
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"passed": evidence["passed"], "output": str(args.output)}))
    if not evidence["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
