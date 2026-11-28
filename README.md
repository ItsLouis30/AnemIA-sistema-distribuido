<div align="center">

<img src="docs/assets/anemia-logo.svg" alt="AnemIA" width="120" />

# AnemIA

**Asistente clínico multiagente para el diagnóstico de anemia infantil en zonas altoandinas**

Sistema de apoyo a la decisión clínica que combina **Machine Learning** e **IA explicable (XAI)** para estimar la severidad de anemia infantil en la región de **Puno, Perú**, aplicando la corrección de hemoglobina por altitud (OMS 2024 / NTS 213-MINSA, RM 251-2024 y modificatoria RM 429-2024). El prototipo admite edades de 6 a menos de 60 meses.

La **v2 distribuida está implementada**: un gateway coordina seis agentes, mientras la inferencia ML, la explicación XAI y PostgreSQL funcionan en servicios separados. Docker Compose ejecuta dos réplicas ML detrás de un balanceador interno. El informe y las diapositivas del curso anterior documentan la v1; la arquitectura y la evidencia vigentes se describen aquí y en el [plan maestro de v2](docs/ANEMIA_V2_PLAN_DISTRIBUIDO.md).

La comparación reproducible de la regla normativa, Random Forest y XGBoost sobre el mismo test temporal está en [`docs/ANEMIA_V2_FASE1_AVANCE.md`](docs/ANEMIA_V2_FASE1_AVANCE.md). Se regenera con `python -m ml.evaluate_phase1`; las etiquetas del dataset derivan de edad y hemoglobina corregida, por lo que las métricas del ML no demuestran ventaja clínica sobre la regla.

![React](https://img.shields.io/badge/React-18-149ECA?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)

</div>

> [!WARNING]
> **Prototipo académico.** AnemIA no reemplaza el diagnóstico ni el tratamiento realizado por profesionales de salud. Toda recomendación generada debe ser validada por personal médico autorizado.

## Resumen

En la sierra peruana, la altitud eleva la concentración de hemoglobina y distorsiona la interpretación clínica: un valor "normal" a nivel del mar puede esconder una anemia a 3 800 m.s.n.m. AnemIA aborda este problema con un **pipeline de seis agentes** que valida el caso, corrige la hemoglobina por altitud, predice la severidad con modelos de ML, explica el porqué de la predicción y propone recomendaciones referenciales del MINSA, todo a través de una interfaz conversacional.

## Características

- **Corrección por altitud** — Hemoglobina ajustada (Hbc) con una **fórmula continua** (OMS 2024 / MINSA) calibrada al propio dataset, idéntica en entrenamiento e inferencia.
- **Diagnóstico con ML** — Random Forest y XGBoost para clasificación multiclase (Normal · Leve · Moderada · Severa), con **balanceo SMOTE** sobre el conjunto de entrenamiento.
- **Evaluación rica** — Accuracy, balanced accuracy, F1 macro/weighted, ROC-AUC, PR-AUC, MCC, Cohen's kappa, matriz de confusión y métricas por clase, en train y test.
- **IA explicable (XAI)** — Importancia de factores por caso con SHAP y LIME, no solo el resultado.
- **Recomendaciones referenciales** — Reglas locales MINSA-CRED por defecto; Gemini es opcional y requiere activación explícita para datos clínicos.
- **Interfaz conversacional** — SPA tipo chat (React) con formulario clínico, panel de resultados, dashboard de métricas, reporte en PDF e historial local.
- **Arquitectura multiagente auditable** — Cada paso del pipeline registra su estado y tiempos.
- **Servicios distribuidos** — Contratos REST versionados entre gateway, ML y XAI; identidad de ejecución, reintento acotado y degradación explícita cuando XAI falla.

## Arquitectura

### De la v1 a la v2 distribuida

| Aspecto | V1 del curso de IA | V2 actual |
|---|---|---|
| Ejecución | Los agentes, la inferencia y XAI compartían el proceso de aplicación. | El gateway conserva la orquestación; ML y XAI son APIs FastAPI independientes. |
| Comunicación | Llamadas internas de Python. | REST/JSON con contratos internos `v1` y validación de identidad y versión del modelo. |
| Disponibilidad | Una instancia de inferencia. | Dos réplicas ML detrás de Nginx; XAI puede fallar sin perder la predicción. |
| Despliegue | Aplicación local del proyecto anterior. | Seis servicios lógicos en Compose, redes `edge`/`core`, PostgreSQL persistente y sondas de salud. |

Topología implementada en [`docker-compose.yml`](docker-compose.yml):

```
Navegador ──▶ Frontend :3000 ──REST──▶ Gateway FastAPI :8000
                                          ├──REST──▶ ml-balancer :8080 ──▶ ml-service × 2 :8001
                                          ├──REST──▶ xai-service :8002
                                          └──SQL───▶ PostgreSQL :5432
```

El gateway publica la API para el frontend y ejecuta los agentes. ML realiza predicciones con Random Forest o XGBoost; XAI calcula SHAP y LIME; PostgreSQL almacena ejecuciones. El balanceador y los servicios internos no publican puertos en el host. Los contratos transportan `run_id`, `trace_id`, versiones e `instance_id`, y los eventos JSON permiten correlacionar una solicitud entre servicios.

El gateway reintenta una vez la llamada ML. Si ML no está disponible, informa `FAILED`; si XAI falla, conserva la predicción y marca `DEGRADED`. La [Fase 6](docs/ANEMIA_V2_FASE6.md) documenta mediciones con una y dos réplicas, además de la caída y recuperación observadas. El [plan maestro](docs/ANEMIA_V2_PLAN_DISTRIBUIDO.md) distingue lo implementado de los opcionales.

## Sistema multiagente

El `Orchestrator` ejecuta los agentes de forma secuencial. Se detiene ante un error crítico de predicción; si XAI falla, conserva la predicción, continúa a recomendaciones y marca la respuesta `DEGRADED`. El agente de monitoreo siempre cierra la auditoría.

| # | Agente | Rol |
|---|--------|-----|
| 1 | **Data** (Registro Clínico) | Valida los campos del caso clínico. |
| 2 | **Preprocessing** (Clínico-Contextual) | Calcula la hemoglobina corregida por altitud (Hbc). |
| 3 | **Prediction** (Predictivo ML) | Estima la severidad con Random Forest o XGBoost. |
| 4 | **Explainability** (XAI) | Genera importancias SHAP y LIME del caso. |
| 5 | **Recommendation** (Terapéutico) | Genera recomendaciones con IA (Gemini); fallback a reglas MINSA-CRED. |
| 6 | **Monitoring** (Coordinador) | Audita tiempos, consolida y cierra el reporte unificado. |

Detalle en [`docs/agents.md`](docs/agents.md).

## Primeros pasos

### Requisitos

- [Python 3.11–3.13](https://www.python.org/) (fijado a 3.12) gestionado con [`uv`](https://github.com/astral-sh/uv) + [Node.js 20+](https://nodejs.org/) para el desarrollo local.
- [Docker](https://www.docker.com/) y Docker Compose para ejecutar la topología distribuida; en desarrollo también pueden iniciarse los procesos por separado.
- Opcional: una **API key de [Google AI Studio](https://aistudio.google.com/app/apikey)** y `GEMINI_ALLOW_EXTERNAL_CLINICAL=true` para Gemini. La configuración por defecto usa reglas locales.

### Configuración (`.env`)

El proyecto usa un **único `.env` en la raíz** para el backend, el agente de recomendaciones y las variables de Compose. El frontend recibe la URL pública de la API durante su build. Copia la plantilla:

```bash
cp .env.example .env
```

Variables relevantes:

| Variable | Por defecto | Para qué sirve |
|----------|-------------|----------------|
| `DATABASE_URL` | `…@db:5432/anemia_db` | Conexión SQLAlchemy interna. En modo local sin Compose requiere un PostgreSQL accesible desde el host. |
| `ML_SERVICE_URL` | `http://localhost:8001` | Endpoint HTTP de inferencia (`http://ml-balancer:8080` en Compose). |
| `XAI_SERVICE_URL` | `http://localhost:8002` | Endpoint HTTP de explicaciones (`http://xai-service:8002` en Compose). |
| `CORS_ORIGINS` | `http://localhost:3000` | Orígenes permitidos para el frontend. |
| `DEFAULT_MODEL` | `random_forest` | Modelo por defecto (`random_forest` \| `xgboost`). |
| `REACT_APP_API_URL` | `http://localhost:8000` | URL del backend que consume el frontend. |
| `GEMINI_API_KEY` | *(vacío)* | API key de Gemini. **Vacío → el agente usa reglas MINSA** (no se rompe nada). |
| `GEMINI_ALLOW_EXTERNAL_CLINICAL` | `false` | Activa explícitamente el envío de un contexto reducido a Gemini; la pregunta libre del chat también podría contener datos sensibles. |
| `ADMIN_TOKEN` | *(vacío)* | Token para `/agents/logs` y `/dashboard`; vacío mantiene ambos endpoints cerrados. |
| `MAX_REQUEST_BYTES` | `65536` | Tamaño máximo del cuerpo en el gateway. |
| `RATE_LIMIT_PER_MINUTE` | `120` | Límite básico por IP y proceso gateway. |
| `GEMINI_MODELS` | `gemini-3.1-flash-lite,gemini-2.5-flash,gemini-2.5-flash-lite,gemini-3.5-flash` | Cadena de modelos a intentar en orden (degradación automática). |
| `GEMINI_MAX_OUTPUT_TOKENS` | `400` | Límite de tokens de salida (recomendaciones cortas, controla el gasto). |
| `GEMINI_TEMPERATURE` | `0.4` | Creatividad de las recomendaciones. |

> [!WARNING]
> El `.env` real está en `.gitignore` (no se commitea). Si pegas una API key real,
> no la compartas en capturas ni repos públicos; rótala si se filtra. `.env.example`
> va siempre con `GEMINI_API_KEY` vacío.

### Opción A — Local

**1. Entorno Python (con `uv`):**

```bash
uv venv                                  # crea .venv
# Activar el entorno:
.venv\Scripts\activate                   # Windows (PowerShell/CMD)
# source .venv/bin/activate              # Linux/macOS

uv pip install -r requirements.txt       # instala backend + ML + SMOTE + httpx
```

**2. (Opcional) Regenerar el dataset limpio.** El repo ya incluye `data/dataset2024.csv`
limpio; si partes del export crudo de RENIPRESS, ejecútalo de nuevo:

```bash
python ml/etl_clean_dataset.py           # imputa, normaliza y deja el CSV listo (in place)
```

**3. Preparar los modelos** si faltan los `.joblib`. Un reentrenamiento crea una versión nueva: repetir la evaluación de Fase 1, revisar sus casos golden y generar el manifiesto.

```bash
python ml/train_random_forest.py
python ml/train_xgboost.py
python -m services.ml_service.build_manifest
```

**4. Iniciar los tres procesos FastAPI** (cada comando en una terminal desde la raíz):

```bash
uvicorn services.ml_service.main:app --host 0.0.0.0 --port 8001
uvicorn services.xai_service.main:app --host 0.0.0.0 --port 8002
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

**5. Frontend (otra terminal):**

```bash
cd frontend
npm install
npm start                                # http://localhost:3000
```

| Servicio | URL |
|----------|-----|
| Frontend | http://localhost:3000 |
| API + Swagger | http://localhost:8000/docs |

> [!IMPORTANT]
> **Los servicios ML y XAI no entrenan al iniciar ni durante una petición.** Si faltan los
> `.joblib` o no coinciden con el manifiesto, readiness devuelve 503. Los artefactos de
> Fase 1 no están versionados en Git; una instalación limpia necesita una copia evaluada
> o un entrenamiento nuevo con su propia evaluación y manifiesto.

> [!NOTE]
> **Sin PostgreSQL** la API puede responder sin persistencia. En la topología Compose
> de Fase 5, PostgreSQL solo está en la red interna; para ejecutar el gateway fuera de
> Compose se necesita un PostgreSQL local o un mapeo de puerto de desarrollo explícito.

### Opción B — Docker Compose

Antes de construir, prepara los `.joblib` y el manifiesto como se indica en la opción local. Los artefactos evaluados no están en Git; una copia nueva del repositorio requiere obtenerlos o entrenar y evaluar una versión propia.

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
```

| Servicio | URL |
|----------|-----|
| Frontend | http://localhost:3000 |
| API + Swagger | http://localhost:8000/docs |
| Balanceador, ML, XAI y PostgreSQL | Solo DNS interno de Compose (`ml-balancer:8080`, `ml-service:8001`, `xai-service:8002`, `db:5432`) |

Compose publica únicamente frontend y gateway. Sus seis servicios lógicos tienen health checks y ML corre con dos réplicas (siete contenedores en total). El frontend espera al gateway sano, que a su vez espera al balanceador, ML y PostgreSQL. XAI no bloquea el arranque del gateway porque su fallo se informa como `DEGRADED`. Véase el [cierre de Fase 6](docs/ANEMIA_V2_FASE6.md).

> [!NOTE]
> En Docker, `docker-compose.yml` carga el `.env` de la raíz en el backend vía `env_file`,
> Gemini solo se usa si `GEMINI_API_KEY` está definida **y** `GEMINI_ALLOW_EXTERNAL_CLINICAL=true`.
> En la demo, dejar esa opción en `false`. No pongas la clave en `docker-compose.yml`: déjala en `.env`.

Comandos de Compose y topología en [la guía Docker](docs/docker.md); instalación detallada en [`docs/setup.md`](docs/setup.md).

## API

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET`  | `/health` | Estado del servicio. |
| `GET`  | `/models/status` | Estado y **métricas completas** (train/test, matriz de confusión, por clase) de los modelos. |
| `POST` | `/predict` | Predicción de severidad para un caso. |
| `POST` | `/explain/shap` | Explicación SHAP del caso. |
| `POST` | `/explain/lime` | Explicación LIME del caso. |
| `POST` | `/agents/run` | Ejecuta el pipeline multiagente completo. |
| `GET`  | `/agents/logs` | Histórico de ejecuciones; exige `X-Admin-Token`. |
| `GET`  | `/dashboard` | Métricas agregadas; exige `X-Admin-Token`. |

Documentación interactiva en `/docs`; ejemplos en [`docs/api.md`](docs/api.md).

La exposición final, el informe corregido y la evidencia de seguridad están en el [cierre de Fase 7](docs/ANEMIA_V2_FASE7.md). El historial de la interfaz se guarda en este navegador durante siete días y puede vaciarse desde la página de historial.

## Operación y verificación

- **Salud y fallos:** los servicios exponen liveness/readiness; ML rechaza artefactos ausentes o incompatibles. El script [`scripts/demo_phase7.py`](scripts/demo_phase7.py) reproduce el flujo normal, la caída de XAI, la continuidad con una réplica ML y la recuperación. La evidencia está en [Fase 7](docs/ANEMIA_V2_FASE7.md).
- **Seguridad de la demo:** `/agents/logs` y `/dashboard` requieren `X-Admin-Token`; hay CORS explícito, límite de tamaño de solicitud y un límite básico por IP en el gateway. Gemini está desactivado para datos clínicos salvo opt-in explícito. Estos controles no sustituyen autenticación de usuarios, HTTPS ni una política institucional de datos.
- **Pruebas:** la suite completa pasó **79/79** en Linux con los modelos locales (`python -m pytest -q`). La [CI de GitHub Actions](.github/workflows/ci.yml) ejecuta 41 pruebas de backend sin los `.joblib` privados, valida Compose y comprueba tipos y build del frontend en cada push y pull request. Comandos, alcance y resultado están en [ANEMIA_V2_CI.md](docs/ANEMIA_V2_CI.md).
- **Observabilidad:** se conservan IDs de ejecución, versiones, estados, duraciones y logs estructurados. OpenTelemetry, Collector y Jaeger no forman parte de esta versión por su consumo de recursos local.

El despliegue público, el rollback automático, un broker asíncrono y la orquestación en Kubernetes siguen como posibles evoluciones; no son requisitos para ejecutar la v2 actual.

## Dataset

El entrenamiento combina **dos datasets** de RENIPRESS-Puno con el mismo esquema: `data/dataset2025.csv` (2025, curado a mano, ≈ 44 000 filas) y `data/dataset2024.csv` (2024, limpiado por ETL, ≈ 41 000 filas). Al unirlos se eliminan **3 137 duplicados exactos**, quedando **≈ 81 950 registros** para el split. El objetivo es la **clasificación multiclase** de la severidad de anemia (`Dx_anemia`), muy desbalanceada (Normal ≈ 86 % · Severa ≈ 0.13 %).

`data/dataset2024.csv` se obtiene del crudo con `ml/etl_clean_dataset.py`, que **imputa** los vacíos de los programas sociales (`Juntos`/`SIS`/`Qaliwarma`) por moda, normaliza las etiquetas, recorta rangos imposibles y deduplica (el crudo original se respalda en `data/raw/`). La consolidación de ambos datasets y el deduplicado exacto **previo al split** los realiza `load_datasets()` en `ml/preprocessing_pipeline.py`. Hay una muestra de 200 filas en `data/sample/sample_200.csv`. Variables, balanceo y métricas en [`docs/models.md`](docs/models.md).

**Caso de ejemplo (Juliaca):**

```
Sexo F · Edad 53.62 meses · Hb 13.7 g/dL · Altitud 3877 m.s.n.m.
→ Hbc ≈ 11.06 g/dL (ajuste −2.64) → Diagnóstico: Normal (bajo riesgo)
```

## Estructura del repositorio

```
backend/          API FastAPI (core, api, schemas, services, models, utils, tests)
frontend/         SPA React + Webpack (pages, components/dashboard, hooks, services, types)
agents/           6 agentes + orquestador · agents/llm/ (cliente Gemini)
ml/               ETL, preprocesamiento, entrenamiento RF/XGB (SMOTE), evaluación e inferencia
explainability/   SHAP y LIME
services/         APIs independientes de ML y XAI, y manifiesto de artefactos
infra/nginx/      Balanceo interno de las dos réplicas ML
database/         schema.sql, seed.sql, migraciones (Alembic)
data/             dataset2025.csv + dataset2024.csv (entrenamiento) · raw/ (crudo) · sample/
notebooks/        EDA, entrenamiento, XAI y demo del pipeline
docs/             documentación técnica
.github/workflows/ CI de backend, contratos, Compose y frontend
docker-compose.yml · Dockerfile.* · pyproject.toml · requirements.txt · .env(.example)
```

## Tecnologías

**Frontend** — React 18 · TypeScript · Webpack 5 · Tailwind CSS · Framer Motion · React Router · Axios · Recharts · Lucide

**Backend** — FastAPI · Uvicorn · SQLAlchemy · Alembic · PostgreSQL · Pydantic · httpx

**ML / XAI** — scikit-learn · XGBoost · imbalanced-learn (SMOTE) · SHAP · LIME · pandas · NumPy

**IA generativa** — Google Gemini (API REST) para el agente de recomendaciones

**Tooling** — `uv` · Docker Compose · GitHub Actions

## Notebooks

Exploración y experimentación reproducible en [`notebooks/`](notebooks/):

1. `01_eda.ipynb` — análisis exploratorio
2. `02_training_random_forest.ipynb` — entrenamiento Random Forest
3. `03_training_xgboost.ipynb` — entrenamiento XGBoost
4. `04_shap_lime_explainability.ipynb` — explicabilidad
5. `05_demo_pipeline.ipynb` — demostración del pipeline completo

## Documentación

[Plan maestro v2](docs/ANEMIA_V2_PLAN_DISTRIBUIDO.md) · [Evaluación clínica y ML](docs/ANEMIA_V2_FASE1_AVANCE.md) · [Balanceo y fallos](docs/ANEMIA_V2_FASE6.md) · [Seguridad y demo](docs/ANEMIA_V2_FASE7.md) · [CI y pruebas](docs/ANEMIA_V2_CI.md) · [Informe final](docs/ANEMIA_V2_INFORME_FINAL.pdf) · [Guion de exposición](docs/ANEMIA_V2_EXPOSICION_FINAL.md)

[Arquitectura](docs/architecture.md) · [Setup](docs/setup.md) · [Base de datos](docs/database.md) · [Docker](docs/docker.md) · [Frontend](docs/frontend.md) · [Agentes](docs/agents.md) · [Modelos](docs/models.md) · [API](docs/api.md)

---

<div align="center">

Proyecto académico · Inteligencia Artificial · Ciclo VII · Ingeniería de Sistemas

</div>
