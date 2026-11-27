# AnemIA v2: informe técnico para Sistemas Distribuidos

**Grupo 07 · Versión académica, 27 de noviembre de 2026.** Este informe sustituye, para la exposición del curso, las afirmaciones técnicas y cifras desactualizadas del PDF de IA. No es un artículo publicado. No se atribuye volumen, número, DOI, aceptación editorial ni evaluación clínica externa. La nómina del grupo debe verificarse con la matrícula del curso antes de entregar una portada nominal.

## Resumen

AnemIA apoya la interpretación de anemia infantil de 6 a menos de 60 meses en Puno. La versión de origen ya tenía frontend React, gateway FastAPI, PostgreSQL y seis agentes ejecutados secuencialmente dentro de un proceso Python. La v2 separa inferencia ML y explicabilidad XAI en procesos FastAPI comunicados por REST/JSON, conserva el gateway como orquestador y único escritor clínico, y ejecuta dos réplicas ML detrás de Nginx. El prototipo usa Docker Compose con redes `edge` y `core`; solo frontend y gateway publican puertos. Se validaron contratos, fallos parciales, recuperación y distribución de carga. Es un prototipo académico, sin validación prospectiva ni autorización para diagnóstico autónomo.

## 1. Problema, alcance y requisitos

La hemoglobina requiere interpretación por edad y altitud. La implementación toma como referencia los puntos de corte de la [OMS (2024)](https://www.who.int/publications/i/item/9789240088542/) y la [NTS 213 aprobada por RM 251-2024/MINSA](https://www.gob.pe/institucion/minsa/normas-legales/5440166-251-2024-minsa), con la [modificación RM 429-2024/MINSA](https://www.gob.pe/institucion/minsa/normas-legales/5670414-429-2024-minsa). La validez clínica de la fórmula, las recomendaciones y el uso en otros entornos requiere evaluación profesional independiente.

Requisitos funcionales: validar el caso, corregir Hb por altitud, clasificar con RF o XGBoost, explicar con SHAP/LIME, producir recomendaciones referenciales y entregar un reporte. Requisitos de distribución: contratos versionados, IDs correlacionados, versión verificable del modelo, fallos controlados, balanceo de réplicas y trazabilidad. La interfaz mantiene `/agents/run`.

## 2. Arquitectura implementada

`Navegador → frontend Nginx :3000 → gateway FastAPI :8000 → ml-balancer Nginx :8080 → ml-service × 2 :8001`. El gateway también llama a `xai-service :8002` y escribe en PostgreSQL `:5432`. ML y XAI son procesos independientes sin acceso a la base; los seis agentes siguen siendo clases del orquestador, por lo que no se afirma que cada agente sea un microservicio. La red interna de Compose resuelve nombres por DNS y no publica ML, XAI, Nginx interno ni la base.

El gateway asigna `run_id`, `trace_id` y `model_version`; las respuestas internas se validan contra esa identidad. Los artefactos de ambos modelos tienen manifiesto y checksum. XAI puede degradarse sin perder la predicción; una falla ML detiene la clasificación y no inventa un resultado. Nginx distribuye las solicitudes entre réplicas ML y reintenta fallos de transporte. Los detalles están en [Fases 2–6](ANEMIA_V2_PLAN_DISTRIBUIDO.md).

## 3. Evaluación reproducible del clasificador

La comparación de Fase 1 usa las mismas **40 882** etiquetas de prueba temporal 2025, después de entrenar en 2024 y excluir solapamientos exactos. Las etiquetas se derivan de edad y Hb corregida; por eso la regla normativa reproduce el 100 % de ellas y sirve como referencia determinista, no como validación clínica independiente.

| Enfoque | Exactitud | Exactitud balanceada | F1 macro |
|---|---:|---:|---:|
| Regla normativa | 1.0000 | 1.0000 | 1.0000 |
| Random Forest | 0.9900 | 0.9618 | 0.9670 |
| XGBoost | 0.9951 | 0.9839 | 0.9850 |

La clase severa contiene **45 casos** en el test; su recall es 0.9111 (RF) y 0.9556 (XGBoost). No se concluye que XGBoost reduzca omisiones en práctica clínica ni que supere la regla, porque la referencia no es independiente. El JSON, hashes y figuras se regeneran con `python -m ml.evaluate_phase1`; véase [evidencia de Fase 1](ANEMIA_V2_FASE1_AVANCE.md).

## 4. Resultados distribuidos

Con un caso sintético, 8 peticiones de calentamiento, 80 medidas y concurrencia 4, una réplica obtuvo 13.562 solicitudes/s (p50 291.851 ms, p95 340.410 ms, p99 356.222 ms). Dos réplicas calientes obtuvieron 25.856 solicitudes/s (p50 154.376 ms, p95 212.537 ms, p99 223.623 ms) con reparto 41/39. La memoria ML observada al terminar fue 561.6 MiB con una y 569.7 + 563.2 MiB con dos. Al detener una réplica, 40/40 predicciones siguieron correctas; tras restaurarla, 40 solicitudes se repartieron 20/20. Son corridas locales únicas, no límites de producción ni estimaciones de intervalo de confianza. Las muestras y comandos están en [Fase 6](ANEMIA_V2_FASE6.md).

## 5. Seguridad, datos y límites operativos

`/agents/logs` y `/dashboard` requieren `X-Admin-Token`; sin token configurado permanecen cerrados. CORS permite solo orígenes explícitos. El gateway limita el cuerpo a 64 KiB y a 120 solicitudes por minuto por IP y proceso. Estos controles sirven para una demo local, no sustituyen autenticación de usuarios, TLS, un limitador compartido ni una política institucional. El historial del navegador caduca tras siete días y se puede vaciar. La base conserva evaluaciones hasta una limpieza administrativa explícita; no se borra automáticamente el volumen.

Los errores públicos y logs omiten trazas y valores clínicos completos. Gemini está desactivado para datos clínicos salvo `GEMINI_ALLOW_EXTERNAL_CLINICAL=true` junto con una API key. El prompt de recomendaciones optativo usa categoría y factor relevante, sin edad, Hb ni altitud exactas; el chat usa un resumen, aunque la pregunta libre podría contener datos sensibles si se activa. La demo debe usar exclusivamente casos sintéticos.

## 6. Estado de evidencia y trabajo posterior

Implementado: separación ML/XAI, REST/JSON, identidad/versiones, red interna, dos réplicas ML, balanceo, degradación XAI, prueba de caída/recuperación, controles básicos y script de demo. Medido: comparación temporal de tres enfoques y prueba local de 1 frente a 2 réplicas. Posterior: validación clínica externa, autenticación real, TLS, privacidad y retención institucional, observabilidad centralizada y despliegue cloud si se justifica. La exposición no debe presentar estas opciones como implementadas.

### Correcciones respecto del material de IA

- El PDF anterior mostraba cabeceras de revista, DOI y autores abreviados que no representan esta entrega; se retiran.
- La v1 no era un sistema de agentes distribuidos: sus agentes eran clases en un backend.
- El material anterior mezclaba años del split y cifras de entrenamiento/prueba; la fuente actual es el JSON reproducible de Fase 1.
- Las métricas altas del ML no prueban eficacia clínica incremental porque las etiquetas se derivan de la regla.
- Las referencias bibliográficas del PDF previo que carecen de enlace verificable no se reutilizan como sustento de resultados de v2.

### Fuentes

1. OMS, *Guideline on haemoglobin cutoffs to define anaemia in individuals and populations*, 2024, ISBN 978-92-4-008854-2: https://www.who.int/publications/i/item/9789240088542/
2. MINSA, RM 251-2024/MINSA, NTS 213: https://www.gob.pe/institucion/minsa/normas-legales/5440166-251-2024-minsa
3. MINSA, RM 429-2024/MINSA: https://www.gob.pe/institucion/minsa/normas-legales/5670414-429-2024-minsa
4. Evidencia del proyecto: `docs/evidence/phase1/comparison.json` y `docs/evidence/phase6/*.json`, commit de Fase 7.
