# Exposición final de AnemIA v2 · Sistemas Distribuidos

Presentación editable en Spaces: `page_aad9334126a48191a26b061596f5f853`. Ocho diapositivas. **Una persona** debe presentar. El siguiente guion suma 15 minutos; el ensayo oral real queda a cargo del equipo.

| # | Tema | Tiempo | Mensaje central |
|---:|---|---:|---|
| 1 | AnemIA v2 | 1:00 | Proyecto académico existente adaptado para el curso. |
| 2 | Problema y v1 | 1:30 | La v1 tenía seis agentes en un proceso backend; no eran servicios distribuidos. |
| 3 | Arquitectura v2 | 2:00 | Gateway, ML, XAI y BD con límites de proceso y comunicación de red. |
| 4 | Decisiones | 1:45 | REST, DNS, Compose y balanceo resuelven necesidades concretas. |
| 5 | Evaluación | 2:00 | Misma prueba temporal para regla, RF y XGBoost; límite metodológico. |
| 6 | Balanceo y fallos | 2:00 | Dos réplicas atienden tráfico; una caída no interrumpe inferencia. |
| 7 | Seguridad | 1:45 | Endpoints sensibles cerrados, límites básicos, datos de demo sintéticos. |
| 8 | Demo y cierre | 3:00 | Ejecutar secuencia normal → XAI caído → ML caído → recuperación. |

## Preparación de la demo

1. Desde la raíz del repositorio: `docker compose up -d --build` y `docker compose ps` (siete contenedores sanos).
2. Usar exclusivamente el caso sintético de Juliaca. Mantener `GEMINI_ALLOW_EXTERNAL_CLINICAL=false`.
3. Abrir `http://localhost:3000` y mostrar `/agents/run` con estado y `run_id`.
4. Ejecutar `\.venv\Scripts\python.exe scripts/demo_phase7.py --output docs/evidence/phase7/demo.json`. El script detiene y restaura XAI y una réplica ML con `finally`; no borra volúmenes.
5. Mostrar `docs/evidence/phase7/demo.json`: `COMPLETED`, `DEGRADED`, ocho predicciones con la superviviente y dos IDs tras recuperación.
6. Tener `docs/evidence/phase6/two_replicas_warm.json` y `one_replica.json` abiertos para las cifras de latencia y throughput.

## Cierre del presentador

“La distribución de AnemIA v2 es observable en procesos, tráfico y fallos parciales. Los seis agentes siguen coordinados por el gateway. La evaluación del modelo usa etiquetas derivadas de la regla normativa y no prueba utilidad clínica adicional. La siguiente etapa sería una validación clínica y una política institucional de seguridad antes de cualquier uso real.”

## Plan de contingencia

Si la demo en vivo falla por Docker o tiempo, presentar los JSON de [Fase 6](evidence/phase6/) y [Fase 7](evidence/phase7/demo.json), que registran ejecuciones reales con casos sintéticos. No afirmar que se hizo una prueba en vivo en ese momento si solo se muestran evidencias guardadas.
