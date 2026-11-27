# Fase 5 — topología distribuida y persistencia

Fecha: 2026-11-27. Rama: `feature/anemIA-v2-distribuido`.

## Topología implementada

```mermaid
flowchart LR
    U[Usuario] -->|HTTP :3000| F[Frontend Nginx]
    U -->|HTTP :8000| G[Gateway FastAPI]
    F -->|REST :8000| G
    subgraph edge[Red edge]
      F
      G
    end
    subgraph core[Red core interna]
      M[ml-service :8001]
      X[xai-service :8002]
      DB[(PostgreSQL :5432)]
    end
    G -->|REST/JSON, DNS ml-service| M
    G -->|REST/JSON, DNS xai-service| X
    G -->|SQL/TCP, DNS db| DB
```

Compose tiene cinco servicios por defecto. `edge` conecta frontend y gateway; `core` tiene `internal: true` y conecta gateway, ML, XAI y PostgreSQL. Solo se publican 3000 y 8000. Los puertos 5433, 8001 y 8002 no aceptaron conexiones desde el host. El frontend no pudo resolver `ml-service`; el gateway sí resolvió los tres nombres internos y recibió HTTP 200 de ML/XAI. El perfil opcional `tools` conserva pgAdmin solo para mantenimiento local.

El gateway es el único componente con `DATABASE_URL` y con lógica de persistencia clínica. ML/XAI no recibieron esa variable y no tienen conexión SQL. Una solicitud pública conserva `/agents/run` y `/predict` aunque la ubicación de ML/XAI sea interna: **transparencia de acceso**. El gateway usa nombres DNS en vez de IP de contenedor: **transparencia de ubicación**. La caída de XAI produce degradación explícita sin perder predicción; la caída de ML produce error controlado sin resultado inventado: **fallo parcial visible**. No se atribuye transparencia de replicación todavía; eso corresponde a la Fase 6.

## Arranque, salud y volumen

Se ejecutó `docker compose down` seguido de `docker compose up -d`, conservando el volumen existente. PostgreSQL y ML alcanzaron `healthy` antes de iniciar el gateway; el frontend esperó el health check del gateway. Las cinco sondas terminaron `healthy`. La sonda del frontend usa `127.0.0.1`, ya que Nginx escucha en IPv4 y `localhost` resolvía primero a `::1` dentro del contenedor.

El conteo de `evaluations` fue **17 antes y 17 después** de recrear todos los contenedores. Se generó luego un caso sintético completo con `run_id=ad0dc576-1943-48f3-8542-33552f954017`: PostgreSQL guardó el mismo `trace_id`, `COMPLETED`, `service_version=4.0.0`, el SHA-256 del modelo, una predicción y seis logs. La respuesta identificó `ml-1` y `xai-1` y confirmó `persisted=true`.

Tras detener ML, el gateway mantuvo HTTP 200 en `/agents/run` con `ok=false`, `FAILED`, `ML_UNAVAILABLE` y `prediction=null`. La fila del `run_id=98199668-d9c8-44fd-901d-4712b3b34359` se guardó como `FAILED`, con cuatro logs y **cero predicciones**. Al iniciar solo ML, readiness volvió a 200 sin reiniciar el gateway. Un reinicio aislado de PostgreSQL conservó **19 de 19** evaluaciones y permitió otra ejecución `COMPLETED` con persistencia, también sin reiniciar el gateway.

La base no se vació para la prueba: se verificó un arranque desde contenedores detenidos y la supervivencia del volumen existente. Una prueba desde una BD completamente vacía debe hacerse en un proyecto Compose aislado, sin borrar el volumen usado en esta sesión.

## Verificación reproducible

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec backend python -c "import socket; print([socket.gethostbyname(n) for n in ('db','ml-service','xai-service')])"
```

La suite completó **64 pruebas**, incluida una de persistencia `FAILED` sin predicción ficticia. `docker compose config --quiet` validó la configuración. El reinicio de la pila y del volumen se documenta en [la guía Docker](docker.md). La prueba de réplica, balanceador y latencias p50/p95/p99 queda para la Fase 6.
