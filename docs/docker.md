# Docker Compose · AnemIA v2

## Topología

| Servicio | Red | Puerto publicado | Función |
|---|---|---|---|
| `frontend` | `edge` | 3000 | SPA React servida por Nginx. |
| `backend` | `edge`, `core` | 8000 | Gateway FastAPI, orquestación y único escritor clínico. |
| `ml-balancer` | `core` | — | Nginx interno que distribuye y reintenta solicitudes ML. |
| `ml-service` (2 réplicas) | `core` | — | Inferencia RF/XGBoost por REST; cada respuesta identifica la instancia. |
| `xai-service` | `core` | — | SHAP/LIME por REST. |
| `db` | `core` | — | PostgreSQL 16 con volumen persistente. |

`core` es una red Docker `internal: true`; `edge` comunica frontend y gateway. Dentro de `core`, el gateway resuelve `db`, `ml-balancer` y `xai-service` por DNS de Compose; Nginx resuelve dinámicamente `ml-service` para encontrar sus réplicas. ML/XAI no tienen `DATABASE_URL` ni escriben en PostgreSQL. El perfil opcional `tools` habilita pgAdmin en `127.0.0.1:5050` para mantenimiento local.

## Operación

Los `.joblib` deben existir y coincidir con `services/ml_service/model_manifest.json` antes de construir las imágenes ML/XAI. Un checkout limpio no contiene esos artefactos; véase [Fase 3](ANEMIA_V2_FASE3.md).

```powershell
docker compose up -d --build
docker compose ps
docker compose exec backend python -c "import socket; print([socket.gethostbyname(n) for n in ('db','ml-balancer','xai-service')])"
docker compose down
```

`docker compose down` elimina contenedores y redes, pero conserva el volumen `postgres_data`. La eliminación explícita de volúmenes borraría los datos y no forma parte del reinicio habitual.

Health checks: PostgreSQL usa `pg_isready`; cada réplica ML y XAI verifican los checksums de ambos modelos; Nginx comprueba `/health` a través de ML; el gateway exige balanceador ML y BD accesibles, mientras XAI es no crítico; el frontend comprueba Nginx en `127.0.0.1:3000`. `depends_on` ordena el arranque DB/ML → balanceador → gateway sano → frontend, sin bloquear el gateway por XAI.

Para comparar capacidad o demostrar la caída de una réplica, usar `docker compose up -d --scale ml-service=1` y luego `docker compose up -d --scale ml-service=2`. El gateway no necesita reiniciarse. Resultados, script y límites de la medición en [Fase 6](ANEMIA_V2_FASE6.md); evidencia de arranque y persistencia en [Fase 5](ANEMIA_V2_FASE5.md).

La [demo de Fase 7](ANEMIA_V2_FASE7.md) prueba caída y recuperación de XAI y ML con datos sintéticos. `/agents/logs` y `/dashboard` exigen `X-Admin-Token` con `ADMIN_TOKEN` configurado en `.env`; vacío, ambos quedan cerrados. Mantener `GEMINI_ALLOW_EXTERNAL_CLINICAL=false` para la demostración.
