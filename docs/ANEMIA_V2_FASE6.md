# Fase 6 — dos réplicas ML, balanceo y tolerancia a fallos

Fecha: 2026-11-27. Rama: `feature/anemIA-v2-distribuido`.

## Arquitectura ejecutada

```mermaid
flowchart LR
    U[Usuario] --> G[Gateway :8000]
    G -->|REST/JSON| B[ml-balancer Nginx :8080]
    B -->|DNS ml-service| M1[ML réplica 1 :8001]
    B -->|DNS ml-service| M2[ML réplica 2 :8001]
    G --> X[XAI :8002]
    G --> DB[(PostgreSQL :5432)]
```

`ml-service` tiene `deploy.replicas: 2`, sin `container_name` ni `ANEMIA_INSTANCE_ID` fijo. Cada proceso usa su hostname Docker como `instance_id`, devuelto en `/v1/predict`, `/predict` y `/agents/run`, y emitido en eventos JSON de ML. El gateway sigue con un único destino, `http://ml-balancer:8080`, interno a la red `core`. El balanceador usa [resolución DNS dinámica de Nginx](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#server) para incorporar o retirar IP de réplicas sin reiniciarse y [reintento de upstream](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_next_upstream) ante error, timeout o 502/503/504. La inferencia es sin escritura: un reintento puede repetir cómputo, pero no duplica una transacción clínica. El gateway mantiene su propio reintento de una solicitud ML.

`ml-balancer`, ML, XAI y BD permanecen en la red interna, sin puertos publicados. Frontend y gateway conservan 3000/8000 públicos. Las sondas de PostgreSQL, ambas réplicas ML, Nginx, XAI, gateway y frontend estaban sanas al cierre.

## Medición reproducible

El script [benchmark_phase6.py](../scripts/benchmark_phase6.py) envía el mismo caso sintético de Random Forest por `/predict`, con 8 solicitudes de calentamiento, 80 medidas y concurrencia 4. Calcula percentiles interpolados sobre las latencias del cliente, throughput de la corrida y distribución según `ml_instance_id`. `docker stats --no-stream` da una instantánea de memoria al terminar, no el máximo del proceso. Cada escenario se midió una vez en Docker Desktop de esta máquina; los resultados son comparativos locales, sin intervalo de confianza ni garantía de rendimiento futuro.

| Escenario | Correctas | Distribución | p50 | p95 | p99 | Solicitudes/s | Memoria ML tras la carga |
|---|---:|---|---:|---:|---:|---:|---|
| 1 réplica | 80/80 | 80 | 291.851 ms | 340.410 ms | 356.222 ms | 13.562 | 561.6 MiB |
| 2 réplicas calientes | 80/80 | 41 / 39 | 154.376 ms | 212.537 ms | 223.623 ms | 25.856 | 569.7 + 563.2 MiB |

La primera corrida de dos réplicas también dio 80/80 y reparto 40/40, con 26.870 solicitudes/s. Las muestras por solicitud y las instantáneas de memoria están en [evidence/phase6](evidence/phase6/). La comparación muestra mayor capacidad y menor latencia en esta carga a cambio de aproximadamente duplicar memoria ML. El p99 se basa en solo 80 muestras y es especialmente sensible a variación.

Comandos para repetir la comparación sin borrar el volumen:

```powershell
docker compose up -d --scale ml-service=1
.\.venv\Scripts\python.exe scripts/benchmark_phase6.py --scenario one_replica --requests 80 --concurrency 4 --warmup 8 --output docs/evidence/phase6/one_replica.json
docker compose up -d --scale ml-service=2
.\.venv\Scripts\python.exe scripts/benchmark_phase6.py --scenario two_replicas --requests 80 --concurrency 4 --warmup 8 --output docs/evidence/phase6/two_replicas.json
```

## Fallo y recuperación observados

Se detuvo una sola réplica (`docker stop` de su contenedor) manteniendo gateway, Nginx y la otra réplica activos. Las 40 solicitudes siguientes devolvieron diagnóstico correcto, 40/40 desde la superviviente, 13.771 solicitudes/s y ningún fallo. El instante de arranque del gateway no cambió. `docker compose up -d --scale ml-service=2` restauró la réplica; una nueva corrida de 40 solicitudes se repartió 20/20, sin errores. La réplica restaurada conservó su hostname porque se inició el mismo contenedor.

Las [pruebas de Fase 6](../backend/tests/test_phase6.py) también cubren respuesta ML inválida (502), conflicto de versión (409), timeout agotado (503) e ID de instancia público. La recuperación del gateway sin reinicio ya tiene prueba en Fase 3. La suite completa pasó con **68 pruebas**.

La demostración de Fase 7 podrá usar esta secuencia y las muestras guardadas. Los percentiles no incluyen SHAP/LIME ni tiempo de interacción del frontend: miden solo `/predict` a través del gateway y el balanceador.
