# Fase 7 — seguridad, operación y material final

Fecha: 2026-11-27. Rama: `feature/anemIA-v2-distribuido`.

## Controles implementados

- `/agents/logs` y `/dashboard` exigen `X-Admin-Token` comparado en tiempo constante con `ADMIN_TOKEN`. Si la variable está vacía, ambos endpoints devuelven 403. El token no va en el frontend.
- CORS usa orígenes explícitos, métodos GET/POST/OPTIONS y los encabezados necesarios. Compose fija `http://localhost:3000`.
- El gateway devuelve 413 para cuerpos mayores a `MAX_REQUEST_BYTES` (64 KiB por defecto) y 429 tras `RATE_LIMIT_PER_MINUTE` (120) solicitudes por IP durante 60 segundos. El contador vive en un solo proceso; no es un limitador distribuido.
- Se retiraron excepciones y trazas internas de las respuestas públicas y logs de agentes. La persistencia registra un fallo sin imprimir detalles de la base. Los eventos ML/XAI usan IDs, estado y versión, sin caso completo.
- Gemini requiere `GEMINI_ALLOW_EXTERNAL_CLINICAL=true` además de una API key. Sin ello, recomendaciones usan las reglas locales y chat indica que la consulta externa está desactivada. Los prompts optativos omiten el caso clínico completo; una pregunta libre todavía puede contener datos sensibles, por lo que el opt-in requiere autorización institucional.
- El historial IndexedDB del navegador caduca a los siete días al consultarlo, permite borrar entradas individuales y vaciar todo. No existe borrado automático de las evaluaciones en PostgreSQL: requeriría política de retención y respaldo institucional. La demo solo usa caso sintético.

## Demostración reproducible

`scripts/demo_phase7.py` comprueba readiness, procesa un caso, detiene XAI, confirma `DEGRADED`, lo restaura, detiene una réplica ML, confirma ocho predicciones correctas y restaura dos réplicas. La ejecución del 27 de noviembre produjo [demo.json](evidence/phase7/demo.json) con `passed: true`: normal `COMPLETED`, XAI caído `DEGRADED`, 8/8 con una réplica y 8/8 repartidas 4/4 tras recuperación. Los siete contenedores quedaron sanos. El script no elimina volúmenes.

## Informe y presentación

- [Informe técnico corregido](ANEMIA_V2_INFORME_FINAL.pdf), con [fuente Markdown](ANEMIA_V2_INFORME_FINAL.md) y generador `python scripts/render_phase7_report.py`. Retira la apariencia de publicación y DOI del PDF anterior, alinea la evaluación con la evidencia de Fase 1 y distingue implementación de evolución.
- [Guion de exposición](ANEMIA_V2_EXPOSICION_FINAL.md) para el deck editable de ocho diapositivas. Los tiempos suman 15 minutos; el ensayo oral de la persona elegida sigue siendo una tarea humana antes de exponer.
- El informe original y las diapositivas del curso de IA se conservan como antecedentes, no como descripción vigente de v2.

## Verificación y límites

76 pruebas de backend aprobadas, type-check y build del frontend correctos, Compose reconstruido y siete contenedores sanos. No se efectuó ensayo oral por un integrante del equipo. Los controles no sustituyen autenticación, TLS, rate limiting compartido, revisión clínica, ni política formal de tratamiento de datos.
