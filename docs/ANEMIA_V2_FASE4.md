# Fase 4 — XAI independiente y degradación parcial

Fecha: 2026-11-27. Rama: `feature/anemIA-v2-distribuido`.

## Arquitectura y contrato

El gateway llama por REST/JSON a `ml-service` para el diagnóstico y a `xai-service` para SHAP/LIME. `xai-service` usa el mismo manifiesto SHA-256 y los mismos `.joblib` inmutables que ML, pero los carga en su propio proceso. El gateway conserva solo `ml.preprocessing_pipeline` para las reglas clínicas de Hb corregida; su imagen usa `requirements-gateway.txt` y ya no incluye XGBoost, SHAP, LIME, artefactos ni código de explicadores. El contenedor XAI se puede detener sin detener gateway ni ML.

`POST /v1/explanations` acepta el contrato Pydantic v1 con `identity`, `case`, `model`, `diagnosis_code` opcional y `method` (`combined`, `shap` o `lime`). Devuelve `method_requested` y `method_effective` por separado, factores y los campos SHAP/LIME compatibles con la respuesta anterior. `served_by` identifica la instancia XAI. `/health/live` comprueba el proceso; `/health/ready` verifica ambos checksums y devuelve 503 si faltan artefactos.

El gateway conserva `/explain/shap` y `/explain/lime` con su estructura anterior. Un error de estas rutas devuelve 503 con `XAI_UNAVAILABLE`; una incompatibilidad de versión devuelve 409. El cliente verifica `run_id`, `trace_id`, versión y método solicitado antes de aceptar una respuesta.

## Degradación y límites

El cliente XAI tiene 1 s para conectar y 20 s para leer. No reintenta un cálculo XAI costoso tras timeout. El servicio admite una explicación simultánea por instancia mediante semáforo; otras solicitudes reciben 429 y el gateway las degrada. SHAP global está cacheado por modelo y LIME reutiliza el explicador por modelo y checksum; el semáforo evita uso concurrente del estado aleatorio de LIME.

Cuando XAI falla, el orquestador continúa con recomendaciones y monitoreo. `/agents/run` mantiene `ok=true`, la predicción original, la recomendación y la persistencia; indica `state=DEGRADED`, `degradation_code=XAI_DEGRADED`, `xai_error_code=XAI_UNAVAILABLE` y `explainability=null`. La interfaz muestra una advertencia y el PDF señala la ausencia de explicación. Si un método alternativo produce factores, conserva esos factores y declara su nombre en `method_effective`, también con estado degradado.

El timeout de 20 s limita la espera del gateway, **no cancela por fuerza** un cálculo que ya comenzó en el hilo del servicio. El semáforo impide que ese cálculo dispare trabajos XAI simultáneos. Una cancelación estricta de CPU requeriría procesos trabajadores o una cola con cancelación, fuera del alcance de esta fase.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
cd frontend; npm run type-check; cd ..
docker compose build xai-service backend
docker compose up -d xai-service backend
docker compose ps
```

La suite pasó con **63 pruebas**: contratos, métodos, compatibilidad de rutas, versión incompatible, artefacto ausente sin entrenamiento, concurrencia, timeout y degradación con recuperación. El frontend pasó `tsc --noEmit`.

En contenedores separados se observó `COMPLETED`, `method_requested=combined`, `method_effective=shap+lime`, predicción y persistencia. Con `docker compose stop xai-service`, `/agents/run` respondió `DEGRADED` con predicción, recomendación y persistencia intactas; `/explain/shap` respondió 503. Tras iniciar solo XAI volvió a `COMPLETED`; el instante de arranque del gateway no cambió. Se comprobó dentro del gateway que no existe `/app/explainability` ni `/app/ml/saved_models/random_forest.joblib`.

La imagen final reducida del gateway se reconstruyó y respondió readiness 200, `COMPLETED` con `shap+lime` y persistencia. Se comprobó dentro del contenedor la ausencia de los paquetes XGBoost/SHAP y de los archivos locales XAI/`.joblib`. El cierre de puertos internos, redes privadas y el arranque limpio de cinco componentes quedan para la Fase 5.
