# AnemIA v2 — arquitectura distribuida y cierre del proyecto

**Estado al 28 de noviembre de 2026:** implementación y documentación del prototipo académico cerradas en la rama feature/anemIA-v2-distribuido. Este documento describe el sistema construido y la evidencia registrada. Los planes anteriores permanecen recuperables en el historial de Git; las evidencias por fase siguen en los documentos enlazados abajo.

AnemIA es un sistema de apoyo a la decisión para la evaluación referencial de anemia infantil en Puno. No es un dispositivo médico ni sustituye una evaluación profesional. La v2 distribuye inferencia ML y explicabilidad XAI en procesos independientes, conservando la interfaz y el orquestador multiagente.

## 1. Qué cambió desde la v1

| Aspecto | V1 del curso de IA | V2 de Sistemas Distribuidos |
|---|---|---|
| Procesos | Frontend, backend monolítico y PostgreSQL; seis agentes, ML y XAI dentro del backend. | Gateway/orquestador, API ML, API XAI, balanceador, frontend y PostgreSQL. |
| Comunicación | Llamadas Python dentro del backend. | REST/JSON entre gateway, ML y XAI; SQL/TCP hacia PostgreSQL. |
| Disponibilidad | Una instancia de inferencia, acoplada al backend. | Dos réplicas ML, balanceo Nginx y degradación explícita si XAI falla. |
| Identidad | Respuesta y logs sin correlación uniforme entre servicios. | run_id, trace_id, versiones e instance_id propagados y registrados. |
| Despliegue | Tres contenedores normales en Compose. | Seis servicios lógicos y siete contenedores normales en un host Compose. |

Los agentes siguen siendo clases Python coordinadas secuencialmente en el gateway; no se presentan como seis microservicios. La línea base anterior está documentada en [AnemIA v1](ANEMIA_V1_BASELINE_2026-11-27.md) y preservada por el tag anemia-v1-original.

## 2. Arquitectura implementada

~~~mermaid
flowchart LR
    U[Navegador] --> F[Frontend React servido por Nginx :3000]
    U --> G[Gateway FastAPI y seis agentes :8000]
    G --> B[Balanceador Nginx :8080]
    B --> M1[ML réplica 1 :8001]
    B --> M2[ML réplica 2 :8001]
    G --> X[XAI SHAP y LIME :8002]
    G --> DB[(PostgreSQL :5432)]
    G -. opt-in .-> GEM[Gemini externo]
~~~

Frontend y gateway publican los puertos 3000 y 8000. El gateway está en las redes edge y core; ML, XAI, balanceador y PostgreSQL quedan en core, una red interna de Compose. Docker DNS resuelve los nombres de servicio. PostgreSQL conserva el volumen entre detenciones y reinicios normales. PgAdmin existe solo en el perfil opcional tools y no forma parte de los siete contenedores normales.

| Componente | Responsabilidad efectiva |
|---|---|
| Frontend | Formulario clínico, chat, resultado, PDF, dashboard e historial local. |
| Gateway | API pública, validación, seis agentes, orquestación, recomendaciones y única escritura clínica en PostgreSQL. |
| ml-balancer | Distribuye las llamadas de inferencia entre dos réplicas ML y reintenta upstream cuando corresponde. |
| ml-service × 2 | Random Forest/XGBoost y estado de modelos; inferencia sin escritura y sin entrenamiento al arrancar. |
| xai-service | SHAP/LIME, caché de SHAP global y control de concurrencia. |
| PostgreSQL | Evaluaciones, predicciones, logs de agentes, estados y versiones. |

El gateway conserva las rutas externas, incluidas POST /predict, POST /agents/run, POST /explain/shap y POST /explain/lime. ML expone POST /v1/predict y XAI POST /v1/explanations. Los contratos internos Pydantic v1 transportan run_id, trace_id, service_version, model_version e instance_id. El gateway verifica la identidad y la versión antes de aceptar respuestas. Cada servicio tiene liveness/readiness; el manifiesto de modelos comprueba los SHA-256 de los artefactos guardados.

La configuración ejecutable es [docker-compose.yml](../docker-compose.yml); el detalle de red y persistencia está en [Fase 5](ANEMIA_V2_FASE5.md).

## 3. Decisiones tecnológicas para el curso

| Tema evaluado | Decisión aplicada | Motivo en este prototipo |
|---|---|---|
| Comunicación | FastAPI y REST/JSON versionado. | Contratos HTTP verificables y compatibilidad con la API existente; SOAP y gRPC no aportaban una necesidad concreta. |
| Contenedores y descubrimiento | Docker Compose, redes internas, DNS y Nginx. | Demostración reproducible en un host con dos réplicas ML; Kubernetes y cloud no son necesarios para esta demo local. |
| Persistencia | PostgreSQL con gateway como único escritor y migraciones Alembic. | Conserva las transacciones y el esquema ya utilizado; NoSQL y blockchain no resuelven un requisito del caso. |
| Trabajo XAI | Solicitud síncrona con timeout, semáforo y degradación. | El flujo entrega una respuesta en la misma petición; no hay trabajo asíncrono que justifique broker o WebSockets. |
| Trazabilidad | IDs propagados, estados, duraciones y logs JSON. | Permite correlación entre procesos sin un visor de trazas adicional. |
| Calidad | GitHub Actions para contratos, backend, Compose y frontend. | Detecta regresiones en cada push y pull request sin requerir artefactos de modelos privados. |

Estas decisiones muestran comunicación entre procesos, transparencia de acceso y ubicación, descubrimiento, replicación, balanceo y fallos parciales. La distribución ocurre entre contenedores de **una sola computadora**: no hay tolerancia a la caída física del host.

## 4. Corrección clínica, modelos y reproducibilidad

La inferencia admite edades de 6 a menos de 60 meses. La regla OMS 2024 / NTS 213-MINSA usa bandas de 6–23 y 24–59 meses y aplica el ajuste de hemoglobina por altitud desde 500 m s. n. m. SHAP multiclase selecciona la clase predicha. La funcionalidad se fijó con casos golden sintéticos.

La evaluación de Fase 1 empleó el mismo test temporal de **40 882 casos de 2025** para la regla normativa, Random Forest y XGBoost. Los modelos evaluados son artefactos locales ya guardados, identificados por hashes; el generador reproduce las métricas y figuras sin reentrenarlos.

| Enfoque | Exactitud | Balanced accuracy | F1 macro |
|---|---:|---:|---:|
| Regla normativa | 1.0000 | 1.0000 | 1.0000 |
| Random Forest | 0.9900 | 0.9618 | 0.9670 |
| XGBoost | 0.9951 | 0.9839 | 0.9850 |

Las etiquetas del dataset se derivan de la edad y la hemoglobina corregida. Por eso, la concordancia perfecta de la regla y las métricas altas de ML **no constituyen validación clínica independiente ni prueban valor clínico adicional**. La evidencia, los hashes, las figuras y los límites metodológicos están en [Fase 1](ANEMIA_V2_FASE1_AVANCE.md).

Los archivos .joblib evaluados no están en Git. Una instalación nueva necesita una copia de esos artefactos o un entrenamiento nuevo seguido por evaluación, casos golden y regeneración del manifiesto. ML y XAI rechazan artefactos ausentes o incompatibles; no entrenan durante peticiones ni en el arranque normal.

## 5. Resiliencia y resultados medidos

- El gateway reintenta **una vez** la llamada de inferencia ML con el mismo cuerpo e IDs; la inferencia no escribe datos clínicos.
- Si ML está completamente indisponible, /predict devuelve error controlado y /agents/run termina FAILED, sin diagnóstico inventado.
- Si XAI falla o agota su timeout, /agents/run conserva predicción, recomendaciones y persistencia con estado DEGRADED y código XAI_DEGRADED.
- El balanceador mantiene el servicio cuando una réplica ML cae. La otra puede atender solicitudes sin reiniciar el gateway.
- El gateway persiste ejecuciones y estados en PostgreSQL. Un reinicio normal de contenedores no borra el volumen.

La medición local de [Fase 6](ANEMIA_V2_FASE6.md) utilizó el mismo caso sintético, ocho solicitudes de calentamiento, 80 medidas y concurrencia cuatro por escenario:

| Escenario | Correctas | Throughput | p50 | p95 | p99 | Memoria ML tras carga |
|---|---:|---:|---:|---:|---:|---:|
| Una réplica | 80/80 | 13.562 solicitudes/s | 291.851 ms | 340.410 ms | 356.222 ms | 561.6 MiB |
| Dos réplicas | 80/80; reparto 41/39 | 25.856 solicitudes/s | 154.376 ms | 212.537 ms | 223.623 ms | 569.7 + 563.2 MiB |

El throughput observado fue 1.91 veces mayor con dos réplicas, a cambio de aproximadamente duplicar memoria ML. Cada escenario se midió una vez en esta máquina; estos valores no garantizan capacidad futura. Al detener una réplica, 40/40 solicitudes continuaron por la superviviente; tras restaurar, 40 solicitudes se repartieron 20/20.

El [script de Fase 7](../scripts/demo_phase7.py) registró una ejecución normal COMPLETED, una con XAI caído DEGRADED, 8/8 predicciones con una réplica y 8/8 repartidas 4/4 tras recuperar dos réplicas. La [evidencia de demo](evidence/phase7/demo.json) produjo passed: true.

## 6. Seguridad, operación y observabilidad aplicadas

- /agents/logs y /dashboard requieren X-Admin-Token; con ADMIN_TOKEN vacío permanecen cerrados.
- CORS usa orígenes explícitos; el gateway limita el tamaño del cuerpo y aplica un límite básico de solicitudes por IP y proceso.
- Las respuestas públicas y los logs no exponen excepciones internas ni el caso clínico completo.
- Gemini requiere API key y activación explícita para enviar un contexto clínico reducido. Sin activación, se usan recomendaciones locales.
- El historial del navegador caduca a los siete días al consultarlo y puede borrarse desde la interfaz.
- Los logs estructurados y las respuestas incluyen IDs, estado, versión y tiempos. Se conserva correlación sin OpenTelemetry, Collector ni Jaeger, retirados de esta versión por consumo local de recursos.

Son controles de **demo académica**, no autenticación de usuarios, HTTPS público, rate limiting compartido ni política institucional de datos. El uso clínico real requeriría validación externa y aprobación de tratamiento de datos. Véase [Fase 7](ANEMIA_V2_FASE7.md).

## 7. Cierre verificable por fases

| Fase | Resultado implementado | Evidencia |
|---|---|---|
| 0 | Línea base v1, tres procesos, pruebas, recursos y tag histórico. | [Línea base](ANEMIA_V1_BASELINE_2026-11-27.md) |
| 1 | Reglas clínicas y SHAP corregidos; comparación temporal con regla, RF y XGBoost; casos golden. | [Fase 1](ANEMIA_V2_FASE1_AVANCE.md) |
| 2 | Contratos internos, identidad, estados, health y migración. | [Fase 2](ANEMIA_V2_FASE2.md) |
| 3 | ML como servicio REST con manifiesto, paridad y fallo controlado. | [Fase 3](ANEMIA_V2_FASE3.md) |
| 4 | XAI como servicio REST y degradación parcial verificable. | [Fase 4](ANEMIA_V2_FASE4.md) |
| 5 | Compose con redes, DNS, persistencia y gateway como único escritor. | [Fase 5](ANEMIA_V2_FASE5.md) |
| 6 | Dos réplicas ML, balanceo, mediciones y recuperación. | [Fase 6](ANEMIA_V2_FASE6.md) |
| 7 | Controles de demo, script repetible, informe y exposición. | [Fase 7](ANEMIA_V2_FASE7.md) |
| Adición posterior | CI de contratos/backend/Compose/frontend, sin visor de trazas. | [CI](ANEMIA_V2_CI.md) |

La **suite completa de 79 pruebas** pasó en un contenedor Linux con los modelos locales; hubo tres avisos de deprecación de SHAP y ningún fallo. La CI de GitHub Actions ejecuta **41 pruebas de backend** que no dependen de .joblib, valida Compose y ejecuta type-check y build del frontend. Ambos trabajos pasaron tras el último cambio del README. Alcance, comandos y resultados: [CI y pruebas](ANEMIA_V2_CI.md).

## 8. Demostración y material del curso

Con Docker Desktop encendido y las imágenes y artefactos ya preparados, desde la raíz del repositorio:

~~~powershell
docker compose up -d --no-build
docker compose ps
~~~

Se esperan siete contenedores healthy. Abrir http://localhost:3000 y evaluar el caso sintético de Juliaca; el gateway está en http://localhost:8000/docs. Para detener sin borrar el volumen:

~~~powershell
docker compose stop
~~~

La presentación actual está en el PDF del directorio PROYECTO: **diez diapositivas de contenido más una de agradecimiento**. El rango sugerido por el docente y por el plan inicial fue de 5 a 10 diapositivas; el grupo decidió conservar la despedida como undécima. El ensayo oral y la exposición en aula corresponden al equipo y no se consignan como pruebas de software ya realizadas. El [informe técnico](ANEMIA_V2_INFORME_FINAL.pdf) y el [guion](ANEMIA_V2_EXPOSICION_FINAL.md) complementan el material; las cifras deben presentarse como resultados locales, no como garantía de producción.

## 9. Límites del resultado entregado

El prototipo es distribuido entre procesos y contenedores en un host, sin alta disponibilidad física. No incluye despliegue cloud, Kubernetes, broker asíncrono, WebSockets, blockchain, model registry ni despliegue y rollback automáticos. OpenTelemetry y su visor no forman parte de la entrega. Los modelos privados no se almacenan en Git; la CI no ejecuta la suite completa dependiente de ellos, aunque esa suite se probó localmente en Linux.

Tampoco hay certificación clínica, validación con etiquetas independientes, autenticación de usuarios finales, TLS público ni política institucional de retención y autorización de datos clínicos. Estas son fronteras del prototipo, no tareas abiertas de las Fases 0–7.

**Conclusión:** AnemIA v2 cumple el objetivo académico de mostrar arquitectura, contratos, comunicación por red, DNS, persistencia, replicación, balanceo y fallos parciales con evidencia reproducible. No queda trabajo de implementación obligatorio para el alcance acordado del curso.
