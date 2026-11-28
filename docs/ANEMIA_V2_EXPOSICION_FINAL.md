# Guion de exposición final — AnemIA v2

Presentación actual: PROYECTO/AnemIA_v2_Presentacion_Final.pdf, **once diapositivas**, incluida una última de agradecimiento que el grupo decidió conservar. Expone una sola persona. Los tiempos siguientes suman **15 minutos**; son una guía para el ensayo humano, no una exposición ya realizada.

| # | Diapositiva | Tiempo | Mensaje que debe quedar claro |
|---:|---|---:|---|
| 1 | Portada | 0:30 | Proyecto previo de IA adaptado al curso de Sistemas Distribuidos. |
| 2 | Problema y propósito | 1:00 | La altitud exige interpretar la Hb corregida por edad; es apoyo académico, no diagnóstico autónomo. |
| 3 | Requerimientos e historias | 0:50 | Se conserva la función clínica y se agregan contratos, identidad y manejo de fallos. |
| 4 | Arquitectura v1 | 1:30 | Tres contenedores, pero ML, XAI y seis agentes compartían un solo backend; los agentes eran clases, no servicios. |
| 5 | Evolución v1→v2 | 0:55 | Corrección clínica primero; después contratos, extracción de ML/XAI, red, balanceo y seguridad. |
| 6 | Arquitectura v2 | 2:00 | Gateway, ML, XAI, balanceador y PostgreSQL se comunican por red; seis servicios lógicos, siete contenedores en un host. |
| 7 | Tecnologías y decisiones | 1:00 | REST/JSON, Compose/DNS, Nginx y PostgreSQL responden a requisitos concretos. Broker, Kubernetes, blockchain y SOAP no eran necesarios para este MVP. |
| 8 | Escalabilidad | 1:40 | La prueba local pasó de 13.562 a 25.856 solicitudes/s y de p95 340.410 a 212.537 ms con dos réplicas, a costa de más memoria. Es throughput, no exactitud clínica. |
| 9 | Fallos y demostración | 4:00 | Mostrar un caso sintético y distinguir la evidencia de Fase 6 (40/40, 20/20) del script de Fase 7 (8/8 y 4/4). XAI se restaura antes de detener una réplica ML. |
| 10 | Conclusiones y límites | 1:30 | El sistema es distribuido en un host, con CI y degradación controlada; no tolera caída física ni cuenta con validación clínica o seguridad de producción. |
| 11 | Agradecimiento | 0:05 | Cerrar sin añadir contenido técnico. |

## Preparación de la demostración

1. Antes de la exposición, comprobar que .env, imágenes Docker, modelos .joblib y manifiesto están preparados. Encender Docker Desktop y, desde la raíz del repositorio, ejecutar:

   ~~~powershell
   docker compose up -d --no-build
   docker compose ps
   ~~~

   Se esperan siete contenedores healthy. Evitar reconstruir imágenes durante la presentación.

2. Mantener GEMINI_ALLOW_EXTERNAL_CLINICAL=false y utilizar el caso sintético de Juliaca (53.62 meses, Hb 13.7, altitud 3877 m). Abrir http://localhost:3000; mostrar la evaluación, el estado y el run_id.
3. Si se hará la prueba de fallos en vivo, ejecutar desde otra terminal:

   ~~~powershell
   .\.venv\Scripts\python.exe scripts/demo_phase7.py --output "$env:TEMP\anemia-demo-live.json"
   ~~~

   El script detiene y restaura XAI, luego detiene y restaura una réplica ML. No borra volúmenes. Probarlo previamente con la misma PC y reservar los cuatro minutos de la diapositiva 9.
4. Mantener abiertos [demo.json](evidence/phase7/demo.json) y [las mediciones de Fase 6](evidence/phase6/) como respaldo. Si se muestran registros anteriores en vez de una ejecución en vivo, decirlo explícitamente.

## Mensajes metodológicos para preguntas

- La comparación temporal empleó la misma prueba para regla normativa, Random Forest y XGBoost. Sus etiquetas derivan de edad y Hb corregida; por ello las métricas de ML no demuestran superioridad clínica ni validación independiente. Véase [Fase 1](ANEMIA_V2_FASE1_AVANCE.md).
- Los seis agentes siguen en el gateway; la distribución real ocurre entre gateway, ML, XAI, balanceador y PostgreSQL por REST/JSON o SQL/TCP.
- El benchmark de dos réplicas se midió una vez en Docker Desktop con un caso sintético. La duplicación de capacidad observada requiere aproximadamente duplicar memoria ML y no garantiza ese rendimiento en otra máquina.
- El modelo de seguridad es de demo local. El uso real exigiría autenticación de usuarios, TLS, revisión clínica y una política institucional de datos.
- OpenTelemetry, Collector y Jaeger no están incluidos en esta versión. Se mantienen run_id, trace_id y logs estructurados.

El [plan maestro cerrado](ANEMIA_V2_PLAN_DISTRIBUIDO.md) y las evidencias por fase respaldan las cifras y decisiones de la exposición.
