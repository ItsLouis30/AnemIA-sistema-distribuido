# AnemIA v1 — línea base verificable

Fecha de medición: 2026-11-27

Rama: `feature/anemIA-v2-distribuido`

Commit medido: `3fc998265325472b39c88ea8348407049d1d6628`

Referencia histórica: `anemia-v1-original` → `fa358935d7cfa7c3dffec42a407917cdabd9a12c`

Este documento congela la línea base de la v1 antes de corregir la lógica clínica o extraer servicios. Las mediciones usan exclusivamente el caso sintético incluido en `backend/tests/test_api.py`.

## 1. Entorno reproducido

| Componente | Versión verificada |
|---|---|
| Python local | 3.12.4 |
| Python backend Docker | 3.11.18 |
| FastAPI | 0.115.6 |
| scikit-learn | 1.6.0 |
| XGBoost | 2.1.4 |
| SHAP | 0.46.0 |
| Node local | 22.23.5 |
| npm local | 11.7.0 |
| Nginx Docker | 1.27.5 |
| PostgreSQL | 16 Alpine |
| Docker Engine | 29.9.2 |
| Docker Desktop | 4.98.0 |
| Docker Compose | 5.6.1 |
| Entorno Docker | 12 CPU, 8,240,852,992 bytes, kernel WSL2 6.6.114.1 |

Preparación local ejecutada:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --requirement requirements.txt
npm --prefix frontend ci
```

`uv.lock` existe, pero `uv` no estaba instalado en la máquina. La línea base local se restauró con las versiones directas fijadas en `requirements.txt`; el frontend se restauró desde `package-lock.json`.

## 2. Pruebas y construcción

| Verificación | Resultado |
|---|---|
| `pip check` | sin dependencias rotas |
| `pytest -q` | 9 aprobadas en 4.16 s |
| pruebas clínicas | 7 aprobadas en 2.72 s |
| `npm run type-check` | correcto |
| `npm run build` | correcto; Webpack 5.107.2 |
| `docker compose config --quiet` | correcto |
| `docker compose build` | correcto; reconstrucción desde el HEAD actual |
| `docker compose up -d` | frontend, backend y PostgreSQL activos |

La suite local necesita acceso al PostgreSQL publicado en `localhost:5433`. Dentro del sandbox, el bloqueo de sockets locales hacía que `/health` pareciera colgado; con acceso local habilitado, las nueve pruebas terminan normalmente.

El build del frontend reportó 22 vulnerabilidades de dependencias npm: 10 moderadas, 10 altas y 2 críticas. No se aplicó `npm audit fix` en Fase 0 para evitar cambiar la línea base sin una revisión controlada.

## 3. Arquitectura de procesos confirmada

```mermaid
flowchart LR
    U[Usuario / navegador] -->|HTTP :3000| FE[Nginx + SPA React]
    FE -->|REST/JSON :8000| BE[FastAPI monolítico]
    BE --> AG[6 agentes como clases Python]
    BE --> ML[ML RF/XGBoost en el mismo proceso]
    BE --> XAI[SHAP/LIME en el mismo proceso]
    BE -->|SQL/TCP| DB[(PostgreSQL :5432)]
    BE -. HTTPS opcional .-> GEM[Gemini]
```

Servicios Compose verificados:

| Servicio | Límite real | Puerto publicado | Health check Compose |
|---|---|---:|---|
| `frontend` | contenedor Nginx | 3000 | no |
| `backend` | contenedor Uvicorn/FastAPI con agentes, ML y XAI | 8000 | no |
| `db` | contenedor PostgreSQL | 5433→5432 | sí |
| `pgadmin` | perfil opcional, fuera del flujo | 5050 | no |

Los agentes, ML y XAI no son servicios independientes: comparten proceso, memoria y ciclo de vida dentro de `backend`.

## 4. Inventario de contratos HTTP v1

| Método y ruta | Entrada/salida principal | Dependencias internas |
|---|---|---|
| `GET /` | metadatos y lista de rutas | ninguna |
| `GET /health` | estado general, BD y modelos | PostgreSQL y lectura de artefactos |
| `GET /models/status` | estado/métricas de RF y XGBoost | lectura de ambos `.joblib` |
| `POST /predict` | `PredictRequest` → `PredictionResponse` | inferencia local |
| `POST /explain/shap` | `PredictRequest` → explicación SHAP | modelo y explicador local |
| `POST /explain/lime` | `PredictRequest` → explicación LIME | modelo y explicador local |
| `POST /agents/run` | `PredictRequest` → `AgentRunResponse` | pipeline completo y persistencia |
| `GET /agents/logs` | historial con límite 1–500 | PostgreSQL |
| `POST /chat` | mensaje y reporte aportado por el cliente | Gemini o fallback |
| `GET /dashboard` | agregado operativo | PostgreSQL |

Contrato de evaluación actual:

- cuerpo: `{ "case": <caso clínico>, "model": "random_forest|xgboost" }`;
- validación: Pydantic en `backend/app/schemas/`;
- contrato público principal a preservar durante la migración: `POST /agents/run`;
- formatos: HTTP + JSON; PostgreSQL usa SQL/TCP.

## 5. Checksums de datos y artefactos del host

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| `data/dataset2024.csv` | 3,522,769 | `1F3C7775EABF49F1DC7D5354E72D8EFBBB808467CD2040821D50951B96A279F6` |
| `data/dataset2025.csv` | 3,713,566 | `A5BBDF7C43C46CA8FDF3B4AD1D4F6A6D103C9166D1F936496135F48648D53DD1` |
| `ml/saved_models/comparison.json` | 10,127 | `0BCA5DDAE79F37B95800650D8AB2D3ACAEB5A009AE81DBA6F11A783D56731491` |
| `ml/saved_models/random_forest_metrics.json` | 4,325 | `A99C71545B53CA850A7D8DFD8E04569010B081F2F0E2E0CA6F700400265B3EC2` |
| `ml/saved_models/random_forest.joblib` | 121,485,728 | `809C47F05F1C08F9047458E06A78B9E63A7E59F88A967FD53CDEC262B3F7F16F` |
| `ml/saved_models/xgboost_metrics.json` | 4,267 | `5409663274851585604ED87F8DB4418962EB3151FF20F9EDB38635F9EDD94990` |
| `ml/saved_models/xgboost.joblib` | 3,570,842 | `9CA7E2928BD0EB9ACBE8A5F0F506327D722CBE5580A29C44499EFDD952468B62` |

Compose monta `./ml/saved_models` sobre `/app/ml/saved_models`; por ello, en ejecución local los artefactos del host sombrean los artefactos entrenados dentro de la imagen.

## 6. Métricas de referencia

Prueba caliente, cinco ejecuciones secuenciales por ruta, Random Forest, sin Gemini configurado:

| Endpoint | Respuestas | Mínimo ms | Mediana ms | Máximo observado ms | Promedio ms |
|---|---|---:|---:|---:|---:|
| `/predict` | 5×200 | 65.6 | 69.2 | 173.8 | 91.0 |
| `/explain/shap` | 5×200 | 537.8 | 549.8 | 606.6 | 562.0 |
| `/explain/lime` | 5×200 | 231.8 | 235.5 | 243.7 | 237.5 |
| `/agents/run` | 5×200 | 848.6 | 856.7 | 875.6 | 859.4 |

El “máximo observado” no es un p95 estadísticamente estable: con cinco muestras solo sirve como referencia inicial. Las pruebas formales de carga deben aumentar iteraciones, concurrencia y registrar p50/p95/p99.

Mediciones de arranque/carga fría observadas:

| Operación | Latencia |
|---|---:|
| frontend `/` antes de reconstruir | 247.4 ms |
| `/health` antes de reconstruir | 1,746.7 ms |
| `/models/status` antes de reconstruir | 760.3 ms |
| frontend `/` después de reconstruir | 341.2 ms |
| primer `/health` después de reconstruir | 3,922.5 ms |
| carga directa RF desde `.joblib` | 1,569 ms |
| carga directa XGBoost desde `.joblib` | 138 ms |

Memoria sin carga y después de cinco recorridos completos:

| Servicio | Inicial | Tras mediciones |
|---|---:|---:|
| frontend | 11.2 MiB | 11.2 MiB |
| backend | 404.9 MiB | 631.6 MiB |
| PostgreSQL | 21.07 MiB | 22.58 MiB |

## 7. Imágenes reconstruidas

| Imagen | Digest/ID | Tamaño decimal |
|---|---|---:|
| backend | `sha256:f5d6410049dfba454c1c98e6774bccd0129d3f37c69473301d0b44952712b239` | 3,599,544,625 bytes |
| frontend | `sha256:e55299bb15f0faa90c810aaa7f9f2246752626472579a0dd1f76fcb0911b2955` | 83,876,717 bytes |

Hallazgos del build backend:

1. instala compiladores y dependencias de notebooks en la imagen final;
2. `xgboost==2.1.4` en Linux incorpora `nvidia-nccl-cu12` aunque el proyecto usa CPU;
3. entrena RF y XGBoost durante cada capa invalidada de datos/código ML;
4. usa `requirements.txt` y no `uv.lock`, por lo que dependencias transitivas pueden variar;
5. las imágenes base usan tags y no digests fijados en los Dockerfiles;
6. frontend y backend no tienen health checks en Compose.

Estas observaciones no se corrigieron en Fase 0: son entradas verificadas para las fases de extracción y empaquetado.

## 8. Criterio de salida de Fase 0

- [x] rama y tag histórico verificados;
- [x] entorno Python y frontend restaurado;
- [x] pruebas actuales ejecutadas y verdes;
- [x] frontend compilado;
- [x] imágenes reconstruidas desde el HEAD actual;
- [x] tres servicios v1 levantados y consultables;
- [x] inventario de contratos y procesos registrado;
- [x] checksums de datasets/modelos registrados;
- [x] latencia y memoria de referencia registradas;
- [x] arquitectura v1 confirmada.

La siguiente actividad autorizada por el plan es la Fase 1: corregir bandas clínicas, umbral de altitud, dominio de edad y SHAP multiclase antes de crear los casos golden definitivos.
