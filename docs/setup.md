# Puesta en marcha · AnemIA

## Opción A — Docker (recomendada)
```bash
docker compose up -d --build
docker compose ps
```
- Frontend: http://localhost:3000
- Gateway (Swagger): http://localhost:8000/docs
- ML, XAI y PostgreSQL: accesibles solo por DNS de la red interna de Compose.
- pgAdmin (opcional): `docker compose --profile tools up` → http://localhost:5050

Antes de construir, los dos `.joblib` deben coincidir con el manifiesto de modelos. Los archivos no están en Git; véase [Fase 3](ANEMIA_V2_FASE3.md). Para redes y persistencia, véase [Docker](docker.md).

## Opción B — Local (uv + .venv)

### 1. Servicios Python (Python 3.11+)
```bash
uv venv
.venv\Scripts\activate            # Windows (Linux/macOS: source .venv/bin/activate)
uv pip install -r requirements.txt

# Solo si faltan los artefactos: entrenar, reevaluar y actualizar el manifiesto.
uv run python ml/train_random_forest.py
uv run python ml/train_xgboost.py
uv run python -m services.ml_service.build_manifest

# Levantar cada proceso en una terminal desde la raíz.
uv run uvicorn services.ml_service.main:app --host 0.0.0.0 --port 8001
uv run uvicorn services.xai_service.main:app --host 0.0.0.0 --port 8002
uv run uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```
> `uv` gestiona el entorno y las dependencias; `uvicorn` sirve FastAPI. No confundir.
> Sin PostgreSQL la API puede responder sin persistencia. La configuración Compose de Fase 5 no publica la BD; el modo local requiere una BD propia o un mapeo de desarrollo.

### 2. Frontend (React + Webpack, Node 20)
```bash
cd frontend
npm install
npm start          # http://localhost:3000
npm run build      # build de producción → frontend/dist/
```

Variable de entorno del frontend: `REACT_APP_API_URL=http://localhost:8000`.

## Pruebas
```bash
uv run pytest backend/tests -q
cd frontend; npm run type-check
```

Ver también [Docker](docker.md) y el [plan maestro](ANEMIA_V2_PLAN_DISTRIBUIDO.md).
