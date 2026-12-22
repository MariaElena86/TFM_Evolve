# Arquitectura, Diseño MLOps y Resultados — AcciGuard Burgos

> **Repositorio oficial:** [MariaElena86/TFM_Evolve](https://github.com/MariaElena86/TFM_Evolve)  
> **Rama de trabajo:** `develop`  
> **Dataset Gold versionado:** [`data/gold/accidentalidad_burgos_gold.csv`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/data/gold/accidentalidad_burgos_gold.csv)

---

## 1. Visión General y Objetivos

**AcciGuard Burgos** es un sistema MLOps de Machine Learning supervisado para clasificar el nivel de **vulnerabilidad vial** (`Alto`, `Medio`, `Bajo`) en los tramos kilométricos de la red viaria de la provincia de Burgos ante colisiones con animales (fauna silvestre y doméstica).

El sistema cubre todo el ciclo de vida del dato y del modelo: desde la ingesta inmutable de microdatos DGT, pasando por el versionado en capas (Medallón), el entrenamiento y registro de candidatos con MLflow, el gobierno y promoción de modelos (Registry), la inferencia online (FastAPI) y batch, la observabilidad (logging estructurado y detección de drift), hasta los quality gates en CI/CD y despliegue dockerizado.

---

## 2. Arquitectura del Sistema y Flujo Medallón

El procesamiento de datos se organiza en cuatro capas:

```text
[ Microdatos DGT Burgos (2023-2025) ]
                │
                ▼
      [ Bronze (Raw Data) ]  ──► [`data/bronze/`](https://github.com/MariaElena86/TFM_Evolve/tree/develop/data/bronze) — Ingesta inmutable
                │
                ▼
      [ Silver (Clean Data) ]  ──► [`data/silver/ACC_ANIMALES_burgos_silver.csv`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/data/silver/ACC_ANIMALES_burgos_silver.csv) — Limpieza y geolocalización
                │
                ▼
      [ Gold (Model-Ready) ]   ──► [`data/gold/accidentalidad_burgos_gold.csv`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/data/gold/accidentalidad_burgos_gold.csv) — Agregación por tramo y target
                │
                ├──► [`scripts/train.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/scripts/train.py) ──► MLflow (Tracking & Registry)
                ├──► [`app/api_fastapi.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/app/api_fastapi.py) (Inferencia online)
                └──► [`app/main_streamlit.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/app/main_streamlit.py) (Dashboard interactivo)
```

### Funciones y ficheros clave del flujo de datos
- **Ingesta de ficheros:** La función `load_files()` y `save_file()` definidas en [`src/acciguard/data/ingestion.py`](https://github.com/MariaElena86/TFM_Evolve/blob/src/develop/src/acciguard/data/ingestion.py) leen los Excel originales de la DGT especificados en [`config/files_config.yml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/config/files_config.yml) y generan la capa Bronze de forma reproducible.
- **Contrato de datos y carga Gold:** La función `validate_gold()` y `load_gold()` definidas en [`src/acciguard/data/pipeline.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/data/pipeline.py) validan estrictamente el esquema de 15 columnas (`GOLD_COLUMNS`), la unicidad del `tramo_id`, la validez de las clases (`Alto`, `Medio`, `Bajo`), los rangos de proporciones `[0, 1]` y los contadores `>= 0`.
- **Integridad y manifiesto:** El script [`scripts/build_data_manifest.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/scripts/build_data_manifest.py) calcula los hashes SHA-256 de todas las capas (normalizando finales de línea a LF en `sha256_file()` de [`src/acciguard/data/pipeline.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/data/pipeline.py), para que el catálogo sea igual en Windows y en Linux) y genera [`data/manifest.sha256`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/data/manifest.sha256). La verificación se hace en dos niveles: los tests de [`tests/test_data.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/tests/test_data.py) y el paso `build_data_manifest.py --check` de CI (sólo exige cuadrar las capas presentes en el entorno, ya que `data/raw`, `data/bronze` y `data/silver` no se versionan).

---

## 3. Modelado, Experiment Tracking y Model Registry

### Procesamiento de features y particionado
- La función `build_features()` definida en [`src/acciguard/features/build_features.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/features/build_features.py) extrae las 9 características numéricas idénticas a las del notebook analítico [`notebooks/04_modelado_ml.ipynb`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/notebooks/04_modelado_ml.ipynb).
- Se aplica un **split estratificado** (80% entrenamiento / 20% prueba con `random_state=42`) mediante `train_test_split()` de scikit-learn para preservar el balance de clases.

### Entrenamiento y registro en MLflow
- El entrenamiento se ejecuta desde [`scripts/train.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/scripts/train.py) (orquestado por la función `train()` en [`src/acciguard/models/train.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/models/train.py)).
- Se entrenan y comparan **cuatro candidatos**:
  1. `baseline_mayoritario` (`DummyClassifier`)
  2. `regresion_logistica` (`LogisticRegression`), implementado y evaluado en detalle en el notebook [`notebooks/05_modelado_regresion_logistica.ipynb`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/notebooks/05_modelado_regresion_logistica.ipynb) (ejecutado, con métricas y gráficas)
  3. `arbol_decision` (`DecisionTreeClassifier`), en [`notebooks/06_arbol_decision.ipynb`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/notebooks/06_arbol_decision.ipynb) (ejecutado, con métricas, árbol e importancias)
  4. `random_forest` (`RandomForestClassifier`), en [`notebooks/07_random_forest.ipynb`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/notebooks/07_random_forest.ipynb) (ejecutado, con métricas e importancias)

### Validación temporal (notebook `08_validacion_temporal.ipynb`)

Experimento paralelo que responde a *"¿y si le llegan datos de 2026?"* sin tocar producción: se reagrega el Silver **por tramo × año** (mismas 9 features), se entrena con **2023-2024** y se evalúa en **2025** (492 tramo-años nunca vistos). El escalado min-max y los terciles del target se estiman **sólo con el train**; 2025 se clasifica con esos umbrales (cero fuga temporal). Hiperparámetros y semilla de `config/model_config.yaml`.

| Modelo | Gold 05-07 (aleatorio) | Panel aleatorio 80/20 | **Panel temporal 2025** |
|---|---|---|---|
| `baseline` | 0.1706 | 0.1688 | 0.1628 |
| `regresion_logistica` | 0.9269 | 0.9618 | **0.9980** |
| `arbol_decision` | 0.9364 | 0.9548 | **0.9840** |
| `random_forest` | 0.9280 | 0.9407 | **0.9860** |
| *persistencia (clase 2024 → 2025)* | — | — | *0.4822* |

- **Sin degradación temporal:** el pipeline mantiene el comportamiento en un año no visto y bate de forma aplastante al baseline (0.163) y a la persistencia (0.482).
- **Techo alto por construcción:** el target es una función determinista de las features (índice del notebook 03); el valor relevante es la **ausencia de caída** respecto al split aleatorio, no el absoluto.
- **No es forecasting:** las features de 2025 son los agregados de 2025; anticipar la siniestralidad futura exigiría más histórico y features exógenas.

---

## 4. Resultados del Proyecto (Métricas en MLflow)

Las ejecuciones reales sobre el Gold versionado de Burgos (622 tramos) han arrojado las siguientes métricas comparables sobre el conjunto de prueba (20% test, 125 tramos):

| Candidato | Macro F1 | Balanced Accuracy | Recall Alto | Recall Medio | Recall Bajo |
| --- | ---: | ---: | ---: | ---: | ---: |
| **`arbol_decision`** *(Mejor)* | **0.9364** | **0.9357** | **0.9535** | **0.9512** | **0.9024** |
| `random_forest` | 0.9280 | 0.9276 | 0.9535 | 0.9024 | 0.9268 |
| `regresion_logistica` | 0.9269 | 0.9276 | 0.9535 | 0.8293 | 1.0000 |
| `baseline_mayoritario` | 0.1706 | 0.3333 | 1.0000 | 0.0000 | 0.0000 |

### Artefactos generados por ejecución
Cada run registra en MLflow:
- Parámetros de trazabilidad: `dataset_sha256`, `dataset_rows`, `split_strategy`, `feature_columns`, `random_seed`.
- Informe cuantitativo: `evaluation/evaluation.json`.
- Gráfica de soporte: `plots/confusion_matrix.png`.
- Informe markdown: `reports/run_summary.md` y tabla comparativa `reports/model_comparison.csv`.
- Modelo serializado con **firma** (`infer_signature`) e `input_example` bajo `model/`.

---

## 5. Gobierno y Promoción de Modelos (Model Registry)

El script [`scripts/promote_model.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/scripts/promote_model.py) gestiona el ciclo de vida en el Model Registry de MLflow (`AcciGuardVulnerabilidad`):

1. **Baseline:** La primera versión registrada recibe automáticamente el alias `baseline`.
2. **Challenger:** Cada nueva candidata recibe el alias `challenger`.
3. **Champion:** El modelo en producción. El script compara el `test_macro_f1` de la candidata contra el champion actual. La promoción exige explícitamente revisión humana (`--confirm-reviewed`) y se niega de forma controlada si la candidata no supera al champion (salvo que se fuerce con `--flag --force`).

---

## 6. Inferencia Online y Batch

- **Inferencia Online (API REST):** Implementada en [`app/api_fastapi.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/app/api_fastapi.py) usando **FastAPI**. Expone:
  - `GET /health`: Estado de salud (usado en el `HEALTHCHECK` de Docker).
  - `GET /metrics`: Métricas derivadas de los logs (volumen, tasa de error, percentiles p50/p95 de latencia).
  - `POST /predict`: Valida la entrada con el esquema Pydantic `RoadSegment` (`extra="forbid"`, rangos `[0, 1]`), cargando el modelo desde el Model Registry (`models:/AcciGuardVulnerabilidad@champion`). Devuelve una respuesta tipada `PredictionResponse`.
- **Interfaz Web:** Implementada en [`app/main_streamlit.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/app/main_streamlit.py) (**Streamlit**), con **KPIs de negocio en la parte superior** (seis indicadores de la vista actual — tramos, accidentes, víctimas, accidentes/año, tramos críticos y % nocturno — recalculados con los filtros), **debajo el mapa real sobre OpenStreetMap** (puntos de tramo coloreados por clase sobre el trazado de la vía, geometrías versionadas en `data/geo/` y generadas por [`scripts/fetch_geo_data.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/scripts/fetch_geo_data.py) a partir de hitos kilométricos y trazados de OpenStreetMap; zoom sin recargas gracias a `st_folium(returned_objects=[])` y cargas con `st.cache_data`), **debajo el ranking de tramos críticos** (cifras de contexto, columnas etiquetadas en español y gráfica de barras), filtros de la red en la barra lateral, un mapa esquemático de la red en Altair y el evaluador puntual. La URL de la API se toma de `API_URL`: `http://localhost:8000` por defecto (Streamlit lanzado en el host) y `http://api:8000` dentro de Docker, donde [`docker-compose.yml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/docker-compose.yml) la fija para el servicio `app`.
- **Inferencia Batch:** Ejecutable mediante el script [`scripts/predict.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/scripts/predict.py) o el CLI empaquetado `acciguard predict` definido en [`src/acciguard/cli.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/cli.py).

---

## 7. Observabilidad y Detección de Drift

- **Logging Estructurado:** La función `get_logger()` y la clase `JsonFormatter` definidas en [`src/acciguard/utils/logger.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/utils/logger.py) emiten eventos en formato JSON por línea con metadatos de latencia y estado.
- **Métricas:** La función `record_request()` y `snapshot()` definidas en [`src/acciguard/observability/metrics.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/observability/metrics.py) calculan el volumen y percentiles.
- **Drift de Datos:** El script [`scripts/check_drift.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/scripts/check_drift.py) y las funciones `population_stability_index()` / `evaluate_drift()` definidas en [`src/acciguard/observability/drift.py`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/src/acciguard/observability/drift.py) miden el PSI por característica frente al baseline de referencia guardado en [`config/drift_baseline.json`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/config/drift_baseline.json), emitiendo una alerta `drift_alert` si el PSI supera el umbral de `0.2`.

---

## 8. Calidad, Tests y CI/CD

- **Suite de Pruebas:** 67 pruebas unitarias y de integración desarrolladas con **Pytest** bajo [`tests/`](https://github.com/MariaElena86/TFM_Evolve/tree/develop/tests) (ficheros `test_api.py`, `test_app_streamlit.py`, `test_data.py`, `test_ingestion.py`, `test_models.py`, `test_observability.py`, `test_registry.py`, `test_training.py`), alcanzando una **cobertura del 74.67%** (superando ampliamente el umbral del 50% fijado en [`pyproject.toml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/pyproject.toml)).
- **Pipelines de CI/CD (GitHub Actions):**
  - [`/.github/workflows/ci-cd.yml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/.github/workflows/ci-cd.yml): Ejecuta linter (`ruff`), tests con cobertura (`pytest`), auditoría de seguridad (`pip-audit`), escaneo de secretos (`detect-secrets` frente a [`.secrets.baseline`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/.secrets.baseline)) e integridad del manifiesto de datos.
  - [`/.github/workflows/model-pipeline.yml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/.github/workflows/model-pipeline.yml): Smoke test de entrenamiento sobre el Gold versionado.
  - [`/.github/workflows/monitoring.yml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/.github/workflows/monitoring.yml): Tarea cron semanal de comprobación de drift.
  - [`/.github/workflows/release.yml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/.github/workflows/release.yml): Publicación en PyPI y Docker Hub.

---

## 9. Despliegue y Contenerización

- **[`Dockerfile`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/Dockerfile):** Imagen multi-stage basada en Python 3.11-slim, que compila el paquete, copia las dependencias en un entorno aislado (`/opt/venv`), crea un usuario sin privilegios (`app`) y define un `HEALTHCHECK` activo contra el endpoint `/health` de la API.
- **[`docker-compose.yml`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/docker-compose.yml):** Orquestación local de los servicios `api` (FastAPI), `app` (Streamlit) y `mlflow` (Tracking Server y Model Registry con base de datos SQLite y almacenamiento de artefactos), con la variable `MLFLOW_SERVER_ALLOWED_HOSTS` configurada para evitar bloqueos por cabeceras `Host` en redes Docker.
- **[`requirements.lock.txt`](https://github.com/MariaElena86/TFM_Evolve/blob/develop/requirements.lock.txt):** Congelación exacta de versiones generada directamente desde la imagen en ejecución.
