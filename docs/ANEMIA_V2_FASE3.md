# Fase 3 — extracción de `ml-service`

Fecha: 2026-11-27. Rama: `feature/anemIA-v2-distribuido`.

## Arquitectura implementada

`frontend → gateway FastAPI → HTTP/JSON → ml-service FastAPI`. PostgreSQL sigue siendo escrito solo por el gateway. XAI permanece local en el gateway hasta la Fase 4; por ello el gateway conserva temporalmente una copia de los artefactos para SHAP/LIME. La predicción y la consulta de modelos sí pasan exclusivamente por HTTP.

`ml-service` expone `POST /v1/predict`, `GET /v1/models`, `GET /health/live` y `GET /health/ready`. El gateway conserva `POST /predict`, `POST /agents/run`, `/models/status` y sus demás rutas. Compose resuelve `ml-service` por DNS interno y configura `ML_SERVICE_URL=http://ml-service:8001`. El puerto 8001 se publica para la prueba de esta fase; el cierre de la red interna es tarea de la Fase 5.

La solicitud y respuesta usan los contratos Pydantic v1 y transportan `run_id`, `trace_id`, `model_version`, `service_version` e `instance_id`. La respuesta agrega `served_by`, expuesto en la predicción pública como `ml_instance_id`. El cliente comprueba que IDs, modelo y versión coinciden. Usa timeout de conexión de 1 s y lectura de 8 s, con un único reintento de la misma solicitud ante conexión fallida, timeout o 502/503/504. `POST /v1/predict` no escribe estado, por lo que el reintento no duplica una transacción clínica.

Si ML está apagado, `/predict` devuelve HTTP 503 y código `ML_UNAVAILABLE`. `/agents/run` conserva HTTP 200 y su esquema histórico, pero devuelve `ok=false`, `state=FAILED`, `error_code=ML_UNAVAILABLE`, `prediction=null` y `persisted=false`. El monitoreo cierra la ejecución. No se inventa diagnóstico ni se reinicia el gateway al recuperar ML.

## Artefactos y reproducción

Los `.joblib` locales de la Fase 1 no están versionados en Git. `services/ml_service/model_manifest.json` fija sus SHA-256, clases, features, preprocesador, fecha de entrenamiento y versiones de librerías. El generador explícito `python -m services.ml_service.build_manifest` carga artefactos ya existentes; no entrena. El servicio verifica checksum antes de aceptar predicciones y declara 503 en readiness si faltan o no coinciden. El arranque normal de `ml-service` solo ejecuta Uvicorn.

Para reconstruir desde el estado validado de Fase 1:

```powershell
.\.venv\Scripts\python.exe -m services.ml_service.build_manifest
.\.venv\Scripts\python.exe -m pytest backend/tests -q
docker compose build ml-service backend
docker compose up -d ml-service backend
docker compose ps
```

Si cambian los `.joblib`, primero se debe repetir la evaluación de Fase 1 y actualizar sus casos golden; luego regenerar el manifiesto y ambas imágenes. **Un checkout limpio no contiene los `.joblib`**, por lo que no puede reconstruir los hashes de este manifiesto sin una copia de los artefactos evaluados. Volver a entrenar crea una versión nueva que requiere su propia evaluación y manifiesto.

## Verificación realizada

- 56 pruebas aprobadas, incluidas ocho combinaciones de casos golden por la API de ML en proceso, rechazo de versión incompatible, artefacto ausente sin entrenamiento, reintento y recuperación simulada.
- Imágenes `backend` y `ml-service` construidas; Compose mostró PostgreSQL y `ml-service` sanos. Readiness de ML y gateway respondió 200.
- En HTTP real del contenedor ML, las ocho combinaciones golden dieron el mismo diagnóstico y Hbc esperado.
- Con ML activo, `/predict` respondió 200 y `/agents/run` devolvió `ok=true`, `state=COMPLETED`, `ml_instance_id=ml-1`, `persisted=true`.
- Tras `docker compose stop ml-service`, `/predict` respondió 503/`ML_UNAVAILABLE`; `/agents/run` devolvió `FAILED`, sin predicción. Al iniciar solo ML, `/agents/run` volvió a `COMPLETED`. El instante de arranque del contenedor gateway fue idéntico antes y después.

## Trabajo que corresponde a la Fase 4

SHAP y LIME continúan cargando el modelo desde el proceso del gateway. La separación total de esa dependencia y la degradación explícita de XAI quedan pendientes de extraer `xai-service`. El contrato HTTP de XAI está definido, pero aún no se invoca por red.
