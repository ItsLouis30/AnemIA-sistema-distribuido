# CI de AnemIA v2

El flujo `.github/workflows/ci.yml` se ejecuta en cada `push`, `pull_request` y de forma manual. Tiene dos trabajos independientes:

1. **Backend y contratos:** instala `requirements-ci.txt`, comprueba las rutas públicas e internas, los contratos versionados y las pruebas clínicas, de XAI y de las fases 5 y 7. Valida además la configuración de Docker Compose. La ejecución de Pytest tiene un límite de 120 segundos.
2. **Frontend:** ejecuta `npm ci`, la comprobación de tipos y el build de producción.

Las pruebas elegidas no necesitan los archivos `.joblib` privados ni arrancar los contenedores. El flujo no despliega ni modifica un entorno publicado.

Para reproducir las 41 comprobaciones del backend en Linux desde la raíz del repositorio:

```bash
python -m pip install -r requirements-ci.txt
python -m pytest -q backend/tests/test_ci_contracts.py backend/tests/test_clinical.py backend/tests/test_shap_selection.py backend/tests/test_phase5.py backend/tests/test_phase7.py
docker compose config --quiet
```

En Windows, las tres pruebas HTTP con `TestClient` pueden quedarse esperando. Para ejecutar localmente las otras 38 pruebas:

```bash
python -m pip install -r requirements-ci.txt
python -m pytest -q backend/tests/test_ci_contracts.py backend/tests/test_clinical.py backend/tests/test_shap_selection.py backend/tests/test_phase5.py backend/tests/test_phase7.py::test_rate_limit_window backend/tests/test_phase7.py::test_gemini_requires_explicit_opt_in backend/tests/test_phase7.py::test_recommendation_prompt_omits_full_case backend/tests/test_phase7.py::test_agent_error_does_not_echo_clinical_values backend/tests/test_phase7.py::test_chat_does_not_send_complete_report
docker compose config --quiet
```

Para el frontend:

```bash
cd frontend
npm ci
npm run type-check
npm run build
```

OpenTelemetry, Collector y Jaeger se retiraron de esta versión por el consumo de recursos en el equipo de desarrollo. La correlación existente con `run_id` y `trace_id` se conserva.

Las tres pruebas HTTP preexistentes de `test_phase7.py` permanecen en el repositorio y se incluyen en la CI de Linux. En Windows, sus llamadas a `TestClient` pueden quedarse esperando dentro del middleware de solicitudes.

## Verificación de la suite completa

El 27 de noviembre de 2026 se ejecutó `python -m pytest -q` en un contenedor Linux temporal (Python 3.11), con los artefactos `.joblib` locales montados desde el repositorio. Resultado: **79 passed, 3 warnings**, en 31,48 segundos; los avisos son de deprecación de SHAP. El contenedor tuvo límites de 2 CPU, 3 GB de memoria y 5 minutos para Pytest. Esta ejecución completa es local; la CI de GitHub ejecuta las 41 pruebas seleccionadas que no dependen de los artefactos privados.
