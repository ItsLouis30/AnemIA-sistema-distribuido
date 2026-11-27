"""Carga sintética idéntica para comparar una y dos réplicas ML por el gateway."""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import subprocess
import time
from collections import Counter
from pathlib import Path

import httpx

CASE = {
    "Prov_EESS": "SANROMAN", "Dist_EESS": "JULIACA", "Sexo": "F",
    "EdadMeses": 53.62, "Juntos": 0, "SIS": 1, "Qaliwarma": 0, "Cred": 1,
    "Suplementacion": 1, "Consejeria": 0, "Sesion": 0, "Hemoglobina": 13.7,
    "ProvinciaREN": "SANROMAN", "DistritoREN": "JULIACA", "AlturaREN": 3877,
}


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * p / 100
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


async def benchmark(url: str, count: int, concurrency: int, warmup: int) -> dict:
    semaphore = asyncio.Semaphore(concurrency)
    responses: list[dict] = []
    async with httpx.AsyncClient(timeout=20, limits=httpx.Limits(max_connections=concurrency)) as client:
        async def one() -> dict:
            async with semaphore:
                started = time.perf_counter()
                try:
                    response = await client.post(f"{url}/predict", json={"case": CASE,
                                                                           "model": "random_forest"})
                    body = response.json()
                    return {"status": response.status_code,
                            "instance_id": body.get("ml_instance_id"),
                            "diagnosis_code": body.get("diagnosis_code"),
                            "latency_ms": round((time.perf_counter() - started) * 1000, 3)}
                except (httpx.HTTPError, ValueError):
                    return {"status": 0, "instance_id": None, "diagnosis_code": None,
                            "latency_ms": round((time.perf_counter() - started) * 1000, 3)}

        await asyncio.gather(*(one() for _ in range(warmup)))
        started = time.perf_counter()
        responses = await asyncio.gather(*(one() for _ in range(count)))
        elapsed = time.perf_counter() - started

    latencies = [row["latency_ms"] for row in responses]
    successes = [row for row in responses if row["status"] == 200 and
                 row["diagnosis_code"] == "Normal"]
    return {
        "requests": count, "warmup": warmup, "concurrency": concurrency,
        "elapsed_seconds": round(elapsed, 3),
        "successful": len(successes), "failed": count - len(successes),
        "throughput_rps": round(count / elapsed, 3),
        "latency_ms": {name: round(percentile(latencies, p), 3) for name, p in
                       (("p50", 50), ("p95", 95), ("p99", 99))},
        "instance_distribution": dict(Counter(row["instance_id"] for row in successes)),
        "samples": responses,
    }


def memory_snapshot() -> dict:
    ids = subprocess.run(["docker", "compose", "ps", "-q", "ml-service"],
                         capture_output=True, text=True, check=True).stdout.split()
    if not ids:
        return {"replicas": 0, "usage": []}
    output = subprocess.run(["docker", "stats", "--no-stream", "--format",
                             "{{.Name}}|{{.MemUsage}}", *ids], capture_output=True,
                            text=True, check=True).stdout
    return {"replicas": len(ids), "usage": [line for line in output.splitlines() if line]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--requests", type=int, default=80)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--warmup", type=int, default=8)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.requests < 1 or args.concurrency < 1 or args.warmup < 0:
        parser.error("requests/concurrency deben ser positivos y warmup no negativo")
    result = asyncio.run(benchmark(args.url.rstrip("/"), args.requests,
                                   args.concurrency, args.warmup))
    result["scenario"] = args.scenario
    result["memory_after_run"] = memory_snapshot()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("scenario", "successful", "failed",
                                                   "throughput_rps", "latency_ms",
                                                   "instance_distribution", "memory_after_run")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
