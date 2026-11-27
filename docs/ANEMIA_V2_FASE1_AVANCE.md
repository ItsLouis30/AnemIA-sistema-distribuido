# Fase 1 — avance de corrección clínica y XAI

Fecha: 2026-11-27. Esta fase sigue abierta hasta regenerar métricas y figuras desde un entrenamiento controlado, validar los casos golden y revisar la documentación completa.

## Correcciones aplicadas

- Clasificación de 6 a menos de 24 meses: normal ≥10.5; leve ≥9.5; moderada ≥7.0; severa <7.0 g/dL.
- Clasificación de 24 a menos de 60 meses: normal ≥11.0; leve ≥10.0; moderada ≥7.0; severa <7.0 g/dL.
- Ajuste de altitud desde 500 m s. n. m.; por debajo, ajuste cero.
- Dominio de inferencia de 6 a menos de 60 meses en API, agente de datos y formulario.
- SHAP multiclase selecciona la clase predicha tanto para lista de matrices como para arreglo tridimensional.
- Se reemplazó la mención incorrecta de RM-258-2020 en README, código, agente y PDF del frontend.

## Evidencia de evaluación

Los datasets tienen edades de 6.01 a 59.99 meses; sus altitudes mínimas son 820 m (2024) y 641 m (2025). Por ello, el cambio del umbral de altitud no modifica estas filas, pero sí afecta casos nuevos de baja altitud.

En el dataset 2025 completo, la regla normativa corregida reproduce las 44,052 etiquetas `Dx_anemia`: exactitud, balanced accuracy y F1 macro de 1.0000. Este resultado muestra que la etiqueta es derivada de edad y Hbc; no constituye evidencia de capacidad predictiva independiente.

Con el split temporal del proyecto (41,036 train 2024; 40,882 test 2025 tras deduplicación y exclusión de 33 solapamientos), los artefactos locales ya existentes dan:

| Enfoque | Exactitud | Balanced accuracy | F1 macro |
|---|---:|---:|---:|
| Regla normativa sobre el dataset completo 2025 | 1.0000 | 1.0000 | 1.0000 |
| Random Forest guardado | 0.9900 | 0.9618 | 0.9670 |
| XGBoost guardado | 0.9951 | 0.9839 | 0.9850 |

La fila normativa usa el dataset completo, mientras los modelos usan el split filtrado: la comparación estricta sobre las mismas 40,882 filas y sus figuras todavía debe generarse. Tampoco se han reentrenado ni sobrescrito los `.joblib` del host. Sus hashes están en `ANEMIA_V1_BASELINE_2026-11-27.md`.

Verificación: 34 pruebas aprobadas, incluidas las tres pruebas HTTP de dominio; type-check del frontend correcto.

Fuentes normativas: [RM 251-2024-MINSA y NTS 213](https://www.gob.pe/institucion/minsa/normas-legales/5440166-251-2024-minsa), [modificatoria RM 429-2024](https://www.gob.pe/institucion/minsa/normas-legales/5670414-429-2024-minsa), [directriz OMS 2024](https://www.who.int/publications/i/item/9789240088542/).

## Pendiente para cerrar Fase 1

1. Implementar un evaluador reproducible con la misma partición para regla, RF y XGBoost; generar tablas, matrices y hashes sin alterar los artefactos históricos.
2. Decidir y documentar la validez científica de usar ML cuando la etiqueta se deriva de la regla normativa.
3. Unificar todas las cifras del informe, dashboard y archivos JSON con esa evaluación.
4. Crear casos golden sintéticos y pruebas de paridad después de congelar los resultados corregidos.
5. Revisar recomendaciones y textos clínicos para no presentar una predicción del modelo como diagnóstico confirmado.
