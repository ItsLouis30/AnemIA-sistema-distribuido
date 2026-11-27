# Fase 1 — corrección clínica, evaluación y casos golden

Fecha: 2026-11-27. Fase completada mediante evaluación reproducible de los artefactos guardados. El entrenamiento original no se repitió: los hashes identifican inequívocamente los dos modelos evaluados.

## Correcciones aplicadas

- Clasificación de 6 a menos de 24 meses: normal ≥10.5; leve ≥9.5; moderada ≥7.0; severa <7.0 g/dL.
- Clasificación de 24 a menos de 60 meses: normal ≥11.0; leve ≥10.0; moderada ≥7.0; severa <7.0 g/dL.
- Ajuste de altitud desde 500 m s. n. m.; por debajo, ajuste cero.
- Dominio de inferencia de 6 a menos de 60 meses en API, agente de datos y formulario.
- SHAP multiclase selecciona la clase predicha tanto para lista de matrices como para arreglo tridimensional.
- Se reemplazó la mención incorrecta de RM-258-2020 en README, código, agente y PDF del frontend.

## Evidencia de evaluación

Los datasets tienen edades de 6.01 a 59.99 meses; sus altitudes mínimas son 820 m (2024) y 641 m (2025). Por ello, el cambio del umbral de altitud no modifica estas filas, pero sí afecta casos nuevos de baja altitud.

En el dataset 2025 completo, la regla normativa corregida reproduce las 44,052 etiquetas `Dx_anemia`. En el test temporal filtrado reproduce las 40,882. La etiqueta es derivada de edad y Hbc; el 100 % de concordancia de la regla no constituye validación clínica independiente.

Con el split temporal del proyecto (41,036 train 2024; 40,882 test 2025 tras deduplicación y exclusión de 33 solapamientos), los artefactos locales ya existentes dan:

| Enfoque | Exactitud | Balanced accuracy | F1 macro |
|---|---:|---:|---:|
| Regla normativa | 1.0000 | 1.0000 | 1.0000 |
| Random Forest guardado | 0.9900 | 0.9618 | 0.9670 |
| XGBoost guardado | 0.9951 | 0.9839 | 0.9850 |

Las tres filas usan exactamente las mismas 40,882 etiquetas y orden de clases. El generador `python -m ml.evaluate_phase1` produce [métricas y hashes](evidence/phase1/comparison.json), gráficas de exactitud, exactitud balanceada y F1 macro, y una matriz de confusión por enfoque. No modifica los `.joblib`; los hashes del JSON permiten detectar un cambio de artefactos o datasets. Las métricas antiguas embebidas en los modelos y `ml/saved_models/*_metrics.json` quedan como registros históricos; para la comparación de Fase 1 la fuente canónica es el JSON generado aquí.

La regla debe ser el referente clínico determinista. RF y XGBoost son experimentos sobre etiquetas derivadas de esa misma regla; sus valores altos no prueban valor clínico incremental ni generalización a otras regiones. La clase severa tiene solo 45 casos en el test: el recall es 0.9111 en RF y 0.9556 en XGBoost, frente a 1.0000 de la regla.

Los cuatro [casos golden sintéticos](../../backend/tests/golden_phase1.json) fijan Hbc, clasificación por regla y salida de cada modelo. En el caso de 24 meses, Hbc 10.76, la regla y RF dan anemia leve, mientras XGBoost da normal; se conserva esa discrepancia como evidencia medible, sin cambiar artificialmente la inferencia.

Verificación final: 38 pruebas aprobadas en 7.31 s y type-check del frontend correcto. Dos ejecuciones consecutivas del evaluador produjeron el mismo SHA-256 del JSON: `D58C9C98FA0EF75BFFEB77D53B6C016429A08F85EDD3A6DDF8F8D7BA1967E819`. Las siete figuras PNG también se regeneraron correctamente.

Fuentes normativas: [RM 251-2024-MINSA y NTS 213](https://www.gob.pe/institucion/minsa/normas-legales/5440166-251-2024-minsa), [modificatoria RM 429-2024](https://www.gob.pe/institucion/minsa/normas-legales/5670414-429-2024-minsa), [directriz OMS 2024](https://www.who.int/publications/i/item/9789240088542/).

## Trabajo posterior, fuera de Fase 1

El informe y las diapositivas finales deberán usar estas cifras y explicar la limitación metodológica. El dashboard muestra las métricas históricas embebidas en cada artefacto, no la comparación de tres enfoques; su contrato actual se conserva. Antes de una publicación clínica habría que validar el enfoque con datos independientes, revisión profesional y política de uso.
