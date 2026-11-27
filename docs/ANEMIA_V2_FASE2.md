# Fase 2 — contratos, identidad y observabilidad

Fecha: 2026-11-27. Fase completada en `feature/anemIA-v2-distribuido`. El pipeline sigue en un solo proceso; la extracción de ML y XAI pertenece a las fases 3 y 4.

## Comportamiento implementado

- Cada `POST /agents/run` crea `run_id` y `trace_id` UUIDv4 completos antes de ejecutar agentes. Añade `contract_version=v1`, `service_version=2.0.0`, `model_version` (SHA-256 del `.joblib`) e `instance_id` (variable `ANEMIA_INSTANCE_ID` o hostname). La identidad se conserva en el contexto, respuesta y logs de agentes.
- `backend/app/schemas/service_contracts.py` define solicitudes y respuestas Pydantic v1 para predicción ML y explicación XAI, además de códigos de error y los estados `PENDING`, `IN_PROGRESS`, `COMPLETED`, `DEGRADED`, `FAILED`. El pipeline valida su solicitud y salida ML con el contrato v1. Los contratos son internos por ahora; se usarán como frontera HTTP al extraer servicios.
- La respuesta terminal es `FAILED` si no hubo predicción, `DEGRADED` si falta explicación o se usó un método alternativo, y `COMPLETED` en otro caso. `IN_PROGRESS` se registra al iniciar; `PENDING` está reservado para una futura ejecución asíncrona. La causa original de un fallo de agente se conserva aunque monitoreo se ejecute al final.
- `/health/live` comprueba que la API responde. `/health/ready` devuelve 200 solo con ambos artefactos y PostgreSQL accesibles; devuelve 503 en otro caso y vuelve a sondear la BD en cada petición. `/health` histórico sigue disponible.
- Los eventos `run_started` y `run_finished` son JSON con identidad y estado, sin campos del caso clínico. Las evaluaciones y los logs de agentes persisten `run_id` y `trace_id`; las evaluaciones guardan estado y versiones. Se conserva el JSON clínico existente en la respuesta y en las tablas que ya lo almacenaban.
- `POST /agents/run` conserva los campos de la v1 y añade los metadatos. La inferencia local y las demás rutas públicas siguen disponibles.

## Migración y verificación

Para una BD existente en Docker Compose, reconstruir el backend y ejecutar la revisión dentro de la red de Compose:

```powershell
docker compose build backend
docker compose run --rm backend alembic upgrade head
docker compose run --rm backend alembic current
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Si se ejecuta Alembic desde Windows, `DATABASE_URL` debe apuntar a `localhost` y al puerto publicado por Compose (5433 por defecto); el nombre `db` solo resuelve dentro de Compose. La revisión `20261127_01` añade columnas anulables a `evaluations` y `agent_logs`, preservando filas antiguas. `database/schema.sql` se actualizó para instalaciones nuevas. La revisión se aplicó a la BD local y `alembic current` indicó `20261127_01 (head)` al consultar el puerto publicado. La suite completa pasó: **44 pruebas**, incluidas contratos, UUID, compatibilidad HTTP, propagación de error, metadatos persistidos y JSON de observabilidad. La prueba de persistencia usa SQLite temporal; no modifica datos clínicos de PostgreSQL.

## Límites antes de la Fase 3

Los contratos aún no cruzan la red y los identificadores no se propagan por HTTP: ML y XAI siguen como módulos locales. Los estados transitorios no se persisten porque el endpoint sigue siendo síncrono. `model_version` se calcula sobre el archivo guardado al primer uso y queda cacheado durante el proceso; si se cambia un modelo en ejecución, debe reiniciarse el proceso. Se conserva en esta fase el entrenamiento de respaldo histórico de la v1 cuando falta un artefacto; la Fase 3 lo eliminará del flujo normal de inferencia.
