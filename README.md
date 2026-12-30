# AcciGuard Burgos: Clasificacion de Vulnerabilidad Vial ante Colisiones con Animales

> **▶ Vídeo demostrativo (5 min):** [ver en Google Drive](https://drive.google.com/file/d/1Bz-5-ZyO0QXUkhAhXLw3ofbq0wggi_BI/view?usp=drive_link)

## 1. Vision General del Proyecto

**AcciGuard Burgos** es un sistema analitico y de Machine Learning supervisado desarrollado para clasificar de manera sistematica el nivel de **vulnerabilidad vial** (**Alto**, **Medio**, **Bajo**) en los tramos de carretera de la provincia de Burgos ante colisiones con animales (fauna silvestre/cinegetica y animales domesticos).

La provincia de Burgos es una de las zonas de Espana con mayor siniestralidad provocada por la irrupcion de fauna en la calzada. **AcciGuard Burgos** espacializa el riesgo a escala de tramo kilometrico, permitiendo a los centros de gestion de trafico, administraciones titulares y servicios de conservacion priorizar intervenciones preventivas (senalizacion dinamica, vallado cinegetico, desbroce de margenes o pasos de fauna) en las areas de mayor fragilidad.

---

## 2. Objetivos y Preguntas de Investigacion

### Pregunta Principal de Investigacion
> **¿Que tramos de la red viaria de la provincia de Burgos presentan una mayor vulnerabilidad historica ante colisiones con animales y como influyen la tipologia de especie (corzo, jabali vs. otras), la franja nocturna/crepuscular y la estacionalidad en dicho nivel de riesgo?**

### Objetivos Clave
1. **Caracterizacion Espacio-Temporal:** Identificar los tramos negros y patrones temporales (franja nocturna 20:00–07:00 h y meses de celo/caza) asociados a la siniestralidad por animales a partir de los microdatos oficiales de la DGT (2023–2025; 7.660 registros).
2. **Modelo de Clasificacion Multiclase:** Desarrollar y evaluar algoritmos de Machine Learning (Regresion Logistica Multinomial, Arboles de Decision, Random Forest) frente a un baseline estatico para categorizar la vulnerabilidad en tres niveles (Alto, Medio, Bajo).
3. **Producto Minimo Viable (MVP):** Desplegar una aplicacion web interactiva en **Streamlit** con visualizacion cartografica de la provincia de Burgos, filtros dinamicos por especie de animal, visibilidad y ranking de tramos criticos para la toma de decisiones operativas.

---

## 3. Principales Hallazgos del Analisis Exploratorio (EDA 2023–2025)

* **Volumen Total:** 7.660 accidentes registrados en la provincia de Burgos en el trienio (2.391 en 2023, 2.350 en 2024 y 2.919 en 2025).
* **Predominio Cinegetico:** El **97.2%** de las colisiones corresponden a fauna silvestre/cinegetica. El **Corzo** (66.8%) y el **Jabali** (24.6%) acumulan el **91.4%** del total de siniestros.
* **Impacto de la Nocturnidad:** El **57.0%** de los accidentes ocurren en horario nocturno o crepuscular (entre las 20:00 h y las 07:00 h), concentrando su pico maximo entre las 20:00 h y las 23:00 h.
* **Siniestralidad por Via:** Las carreteras convencionales aglutinan el **92.5%** de los accidentes, destacando la **N-234** (637 accidentes), **CL-629** (334), **N-1** (312), **A-1** (264) y **N-623** / **N-122** (249).

> El detalle completo, con graficas ejecutadas, esta en [`notebooks/01_eda_bronze.ipynb`](notebooks/01_eda_bronze.ipynb).

---

## 4. Arquitectura del Sistema y Flujo Medallon

El procesamiento de datos y modelado se organiza bajo la **Arquitectura Medallon** garantizando trazabilidad y reproducibilidad MLOps:

```text
[ Microdatos DGT Burgos (2023-2025) ]
                │
                ▼
      [ Bronze (Raw Data) ] ──> Ingesta inmutable de CSVs oficiales de la DGT
                │
                ▼
      [ Silver (Clean Data) ] ──> Limpieza, tipado ISO, geolocalizacion por tramos y recodificacion de especies/nocturnidad
                │
                ▼
      [ Gold (Model-Ready) ] ──> Dataset agregado por tramo con calculo del indice de vulnerabilidad (Suma Ponderada)
                │
                ├──> [ MLflow Experiment Tracking + Model Registry ]
                ├──> [ FastAPI Service Backend (inferencia online) ]
                ├──> [ scripts/predict.py (inferencia batch) ]
                └──> [ Streamlit Interactive Dashboard ]
```

**Ficheros clave del flujo:**

* **Ingesta:** `src/acciguard/data/ingestion.py` (`load_files()`, `save_file()`) con `config/files_config.yml` (rutas y provincias).
* **Contrato del Gold:** `src/acciguard/data/pipeline.py` (`GOLD_COLUMNS`, `validate_gold()`, `load_gold()`): esquema de 15 columnas, unicidad de `tramo_id`, clases y rangos.
* **Features:** `src/acciguard/features/build_features.py` (`build_features()`, `FEATURE_COLUMNS`: las 9 features numericas).
* **Integridad:** `scripts/build_data_manifest.py` genera `data/manifest.sha256`; lo verifican `tests/test_data.py` y el paso `--check` de CI.

---

## 5. Estructura del Repositorio

```text
.
├── .github/workflows/       # CI/CD: lint, tests+cobertura, pip-audit, detect-secrets, smoke training, release
├── .secrets.baseline        # Baseline de detect-secrets (gates de secretos)
├── config/                  # YAML de configuracion (rutas, modelo, drift baseline)
├── data/                    # Capas Medallon [bronze/silver/raw/processed ignorados en Git]
│   ├── gold/accidentalidad_burgos_gold.csv   # Snapshot versionado del dataset de modelado
│   ├── geo/                                   # Trazados OSM e hitos km del mapa real (versionado)
│   └── manifest.sha256                       # Catalogo de hashes de integridad
├── docs/
│   ├── model_card.md        # Ficha del modelo (metricas, datos, limitaciones, uso previsto)
│   ├── operacion.md         # Despliegue, monitorizacion, drift y reentrenamiento
│   └── entregas/            # Entregables oficiales del Master
├── notebooks/               # Cuadernos Jupyter (fuera del paquete), todos ejecutados
│   ├── 00_ingesta_raw_a_bronze.ipynb
│   ├── 01_eda_bronze.ipynb
│   ├── 02_transformacion_silver.ipynb
│   ├── 03_features_gold.ipynb
│   ├── 04_modelado_ml.ipynb
│   ├── 05_modelado_regresion_logistica.ipynb
│   ├── 06_arbol_decision.ipynb
│   ├── 07_random_forest.ipynb
│   └── 08_validacion_temporal.ipynb
├── src/acciguard/           # Codigo reutilizable (src layout)
│   ├── data/                # Ingesta y ETL Medallon
│   ├── features/            # Feature engineering y target
│   ├── models/              # Entrenamiento, evaluacion y prediccion
│   ├── observability/       # Logging JSON, metricas derivadas y drift
│   ├── agents/              # Extensiones opcionales de recuperacion
│   ├── cli.py               # Punto de entrada empaquetado (`acciguard ...`)
│   └── utils/               # Logger estructurado y conectores
├── app/                     # Interfaces: FastAPI (api_fastapi.py) y Streamlit (main_streamlit.py)
├── scripts/                 # Ejecuciones repetibles: train, predict, promote, ingesta, drift, geo...
├── tests/                   # 67 pruebas (Pytest) con cobertura ~75 %
├── Dockerfile               # Imagen de servicios (FastAPI/Streamlit/scripts)
├── Dockerfile.notebooks     # Imagen ligera para Jupyter
├── docker-compose.yml       # Orquestacion (app, api, mlflow, train, jupyter, qdrant)
├── pyproject.toml           # Paquete, entry points, cobertura y lint
├── requirements.txt         # Dependencias con rangos verificados
├── requirements.lock.txt    # Versiones exactas usadas en la imagen (entorno reproducible)
└── README.md                # Documentacion principal
```

---

## 6. Guia de Instalacion y Ejecucion

### Opcion A: Despliegue con Docker Compose (Recomendado)

```bash
# 1. Clonar el repositorio
git clone https://github.com/MariaElena86/TFM_Evolve.git
cd TFM_Evolve

# 2. Configurar variables de entorno (opcional: todos los valores por defecto funcionan)
cp .env.example .env

# 3. Construir y levantar los contenedores
docker compose up --build
```

**Imagenes que corren:**

| Imagen | Contenedor | Servicio | Puerto |
| --- | --- | --- | --- |
| `acciguard:local` | `api` | FastAPI (`uvicorn app.api_fastapi:app`) | `localhost:8000` |
| `acciguard:local` | `app` | Streamlit (`streamlit run app/main_streamlit.py`) | `localhost:8501` |
| `acciguard:local` | `train` | Entrenamiento (perfil `training`) | — |
| `ghcr.io/mlflow/mlflow:v3.18.1` | `mlflow` | Tracking server + Model Registry | `localhost:5000` |
| `acciguard-notebooks:local` | `jupyter` | Jupyter Lab (perfil `jupyter`) | `localhost:8888` |
| `qdrant/qdrant:v1.12.1` | `qdrant` | Vector store (perfil `genai`) | `localhost:6333` |

```bash
docker compose --profile training run --rm train   # entrenar
docker compose --profile jupyter up -d             # Jupyter Lab
```

**URLs desde el navegador del host** (los puertos se publican sólo en
`127.0.0.1`, es decir, sólo cargan en esta máquina):

| Servicio | URL | Notas |
| --- | --- | --- |
| Streamlit | `http://localhost:8501` | interfaz de priorización |
| API FastAPI | `http://localhost:8000/docs` | Swagger; también `GET /health` y `POST /predict` |
| MLflow | `http://localhost:5000` | tracking server + Model Registry |
| Jupyter Lab | `http://localhost:8888` | exige `docker compose --profile jupyter up -d` |
| Qdrant | `http://localhost:6333` | exige `--profile genai` (opcional) |

> **`http://api:8000` no carga en el navegador** (`ERR_NAME_NOT_RESOLVED`):
> `api` es el nombre del servicio **dentro de la red de Docker**, que es
> como `docker-compose.yml` lo referencia como `API_URL` del contenedor
> `app`. Fuera de Docker se usa siempre `http://localhost:8000`.

El `Dockerfile` define `HEALTHCHECK` contra `GET /health`, y `docker-compose.yml`
lo repite para `api`, `app` (Streamlit `/_stcore/health`), `mlflow` y `jupyter`;
el perfil `training` espera a que MLflow este sano antes de entrenar. Todo
corre **localmente con Docker Compose**: no hay orquestador (Kubernetes) ni
despliegue remoto.

> **Nota MLflow 3.x:** el servidor valida el `Host` header (proteccion
> anti DNS-rebinding). `docker-compose.yml` fija
> `MLFLOW_SERVER_ALLOWED_HOSTS` para admitir `mlflow:5000` (red interna) y
> `localhost:5000` (navegador).

### Opcion B: Ejecucion Local en Python

```bash
# 1. Crear y activar entorno virtual
python -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate

# 2. Instalar el proyecto (editable) y dependencias
python -m pip install --upgrade pip
python -m pip install -e ".[test]"

# 3. Ejecutar la suite de pruebas (con cobertura)
pytest -q --cov=acciguard --cov-report=term-missing

# 4. Lint
ruff check src app scripts tests

# 5. Iniciar la aplicacion Streamlit
streamlit run app/main_streamlit.py
```

> `pip install -e .` es imprescindible: `tests/`, `scripts/` y los notebooks
> importan el paquete `acciguard`.

---

## 7. Entrenar el modelo

**Tipo de ejecucion:** entrenamiento por lotes (batch), reproducible y con
semilla fija (`random_seed: 42`).

```bash
# Entrena los 4 candidatos sobre el Gold versionado y los registra en MLflow
python scripts/train.py --data-path data/gold/accidentalidad_burgos_gold.csv

# Equivalente con el paquete instalado
acciguard train --data-path data/gold/accidentalidad_burgos_gold.csv

# En Docker (perfil training)
docker compose --profile training run --rm train
```

**Que produce:**

* Un run raiz `acciguard-model-comparison` con los parametros del experimento
  (`dataset_sha256`, `split_strategy`, `feature_columns`, `random_seed`, ...)
  y la metrica `best_test_macro_f1`.
* Cuatro runs anidados (`baseline_mayoritario`, `regresion_logistica`,
  `arbol_decision`, `random_forest`) con metricas comparables:
  `test_macro_f1`, `test_balanced_accuracy` y `test_recall_*`.
* Artefactos por candidato: `evaluation/evaluation.json`,
  `plots/confusion_matrix.png`, `reports/run_summary.md`, `model/` (con
  **firma** e `input_example`) y, en el raiz, `reports/model_comparison.csv`.

**Registro y promocion del modelo:** ver la seccion 13 (alias
`challenger`/`champion`, comparacion de `test_macro_f1` y revision humana
obligatoria; no hay despliegue automatico).

---

## 8. Resultados del proyecto

Metricas sobre el conjunto de prueba (20 %, 125 tramos) del Gold versionado,
registradas en MLflow (experimento `acciguard-burgos`):

| Candidato | Macro F1 | Balanced Accuracy | Recall Alto | Recall Medio | Recall Bajo |
| --- | ---: | ---: | ---: | ---: | ---: |
| **`arbol_decision`** *(mejor)* | **0.9364** | **0.9357** | 0.9535 | 0.9512 | 0.9024 |
| `random_forest` | 0.9280 | 0.9276 | 0.9535 | 0.9024 | 0.9268 |
| `regresion_logistica` | 0.9269 | 0.9276 | 0.9535 | 0.8293 | 1.0000 |
| `baseline_mayoritario` | 0.1706 | 0.3333 | 1.0000 | 0.0000 | 0.0000 |

**Validacion temporal** (notebook `08_validacion_temporal.ipynb`: train
2023-2024 -> test 2025, 492 tramo-anos nunca vistos, umbrales estimados solo
con el train, cero fuga): macro-F1 de **0.9980** (`regresion_logistica`)
frente a 0.1628 del baseline y 0.4822 de la persistencia, es decir, **sin
degradacion en un anio no visto**.

> **Honestidad del resultado:** el target es una funcion determinista de las
> features (indice del notebook 03), por lo que el valor relevante es la
> ausencia de caida respecto al split aleatorio, no el absoluto; el modelo
> clasifica el ranking historico de tramos, no predice siniestralidad futura.
> Las metricas vigentes se consultan en MLflow (`http://localhost:5000`).

---

## 9. Obtener una prediccion

### 9.1 Inferencia online (API REST)

```bash
# Arrancar la API (o usar el contenedor `api` de docker compose)
uvicorn app.api_fastapi:app --port 8000

# Comprobacion de salud
curl http://localhost:8000/health

# Prediccion con un tramo de ejemplo
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "tramo_id": "TR-001",
    "total_accidentes": 42,
    "promedio_anual_acc": 14.0,
    "pct_nocturno": 0.57,
    "pct_cinegetico": 0.97,
    "pct_corzo": 0.66,
    "pct_jabali": 0.24,
    "pct_meses_criticos": 0.31,
    "total_victimas": 8,
    "pct_victimas": 0.19
  }'
```

Tambien desde el navegador: `http://localhost:8501` (Streamlit precarga los
agregados de cualquier tramo del Gold versionado). El orden de la pagina, de
arriba abajo, es **KPIs de negocio, mapa real, ranking, mapa esquematico y
evaluador**, con los filtros en la barra lateral:

* **Indicadores de la red** (KPIs de negocio): seis cifras de la vista actual
  (recalculadas con los filtros) — tramos, accidentes 2023-2025, victimas,
  accidentes/ano, tramos criticos (Alto) y proporcion nocturna ponderada —
  con formato numerico espanol y ayuda por indicador.
* **Mapa real de la red** (A3): mapa sobre OpenStreetMap con un punto por
  tramo coloreado por clase (tooltip con localizador, clase, score y
  accidentes) y el trazado real de la via. Vista "Top 20 por volumen" o
  carretera concreta; respeta los filtros. Los datos versionados en
  `data/geo/` se generan con `scripts/fetch_geo_data.py`: hitos
  kilometricos de OpenStreetMap (`highway=milestone`) para situar el pk de
  cada tramo y trazados de las principales carreteras de Burgos. La
  posicion de cada tramo es una interpolacion aproximada entre hitos. El
  zoom y el desplazamiento no disparan recargas: `st_folium` se llama con
  `returned_objects=[]` y las cargas de datos van cacheadas con
  `st.cache_data`.
* **Ranking de tramos criticos** (A1): tabla con el top-N ordenado por
  `score_vulnerabilidad`, con tres cifras de contexto (tramos en la vista,
  accidentes acumulados y score maximo), columnas etiquetadas en espanol
  (clase, score a 3 decimales y proporcion nocturna como porcentaje) y
  grafica de barras coloreada por clase en un desplegable.
* **Filtros de la red** (A2): panel lateral con seleccion multiple de
  vulnerabilidad, tipo de via y titularidad, mas buscador parcial de
  tramo/carretera. Los filtros afectan al ranking y al desplegable del
  evaluador, con contador de "N de M tramos" y aviso si el filtro vacia
  todo (se pasa a evaluacion manual).
* **Mapa esquematico de la red** (A3): complemento en planta horizontal,
  cada carretera es una linea y cada tramo un segmento entre sus km
  (parseados del `tramo_id`) coloreado por clase con tooltip. Vista por
  defecto "Top 20 por volumen" o carretera concreta; cubre las 348
  carreteras del Gold, tambien las que no tienen trazado descargado.
* **Evaluador puntual**: el formulario original (3 conteos + 6
  proporciones) que llama a `POST /predict`.

### 9.2 Inferencia batch (script)

```bash
# input.json puede contener un objeto o una lista de tramos
python scripts/predict.py --input input.json --model-uri models:/AcciGuardVulnerabilidad@champion
acciguard predict --input input.json
```

### 9.3 Contrato de la API

| Metodo | Ruta | Entrada | Salida | Errores |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | — | `{"status": "ok", "service": "acciguard-api"}` | — |
| `GET` | `/metrics` | — | Volumen, tasa de error y latencia p50/p95 por endpoint | — |
| `POST` | `/predict` | `RoadSegment` (ver abajo) | `PredictionResponse` | `422` entrada invalida, `503` modelo no disponible |

`RoadSegment` (pydantic, `extra="forbid"`):

| Campo | Tipo | Restriccion |
| --- | --- | --- |
| `tramo_id` | `str` | `min_length=1` |
| `total_accidentes` | `int` | `>= 0` |
| `promedio_anual_acc` | `float` | `>= 0` |
| `pct_nocturno`, `pct_cinegetico`, `pct_corzo`, `pct_jabali`, `pct_meses_criticos`, `pct_victimas` | `float` | `0 <= x <= 1` |
| `total_victimas` | `int` | `>= 0` |

`PredictionResponse`:

```json
{
  "tramo_id": "TR-001",
  "vulnerability_class": "Alto",
  "probabilities": {"Alto": 0.61, "Medio": 0.27, "Bajo": 0.12},
  "model_uri": "models:/AcciGuardVulnerabilidad@champion"
}
```

Documentacion interactiva: `http://localhost:8000/docs` (Swagger).

---

## 10. Tipo de inferencia

**Predominantemente online**, con una via batch de apoyo:

* **Online:** `POST /predict` en FastAPI, modelo cargado desde el Model Registry
  (`models:/AcciGuardVulnerabilidad@champion`) con cache, un unico archivo
  (`app/api_fastapi.py`). Es la via que consume Streamlit.
* **Batch:** `scripts/predict.py` (o `acciguard predict`) para puntuar un JSON
  con uno o varios tramos sin levantar el servidor.

No hay inferencia programada ni streaming.

---

## 11. Artefactos y metadatos

Ademas del propio modelo, cada ejecucion deja:

| Artefacto | Donde | Contenido |
| --- | --- | --- |
| Runs de MLflow | `mlruns/` + `sqlite:///mlflow.db` | Params, metricas, tags, duracion y estado de cada run |
| Informe de evaluacion | `evaluation/evaluation.json` | Macro F1, balanced accuracy, recall/precision/F1 por clase, matriz de confusion |
| Grafica | `plots/confusion_matrix.png` | Matriz de confusion del candidato |
| Informe markdown | `reports/run_summary.md` | Resumen legible del run y sus metricas |
| Comparativa | `reports/model_comparison.csv` | Metricas de los 4 candidatos en una tabla |
| Modelo versionado | `model/MLmodel`, `model/model.pkl` | **Firma** (esquema entrada/salida), `input_example`, `requirements.txt` |
| Version de datos | `data/manifest.sha256` + param `dataset_sha256` | SHA-256 del dataset usado en cada entrenamiento |
| Logs estructurados | stdout (JSON por linea) | `timestamp`, `level`, `logger`, `message` + campos extra (`endpoint`, `latency_ms`, `tramo_id`...) |
| Metricas de inferencia | `GET /metrics` | Volumen, errores y latencia p50/p95 por endpoint |
| Baseline de drift | `config/drift_baseline.json` | Distribucion de referencia de las 9 features |
| Lockfile | `requirements.lock.txt` | Versiones exactas congeladas desde la imagen Docker |
| Paquete distribuible | `python -m build` → `dist/*.whl` | Wheel del paquete `acciguard` |

---

## 12. Model card

La ficha completa del modelo (metricas, datos de entrenamiento, features,
limitaciones y uso previsto) esta en **[`docs/model_card.md`](docs/model_card.md)**.
Las metricas vigentes se consultan en MLflow (`http://localhost:5000`,
experimento `acciguard-burgos`).

---

## 13. CI/CD, calidad y promocion

`.github/workflows/ci-cd.yml` ejecuta en cada PR y en cada push a `main`,
`develop` o `feature/**`:

1. `ruff check src app scripts tests` (lint).
2. `pytest --cov=acciguard --cov-fail-under=50` (tests + **cobertura minima 50 %**).
3. `pip-audit -r requirements.txt` (**seguridad de dependencias**).
4. `detect-secrets` contra `.secrets.baseline` (**escaneo de secretos**).
5. Verificacion de `data/manifest.sha256` con `build_data_manifest.py --check`
   (**integridad de datos**: hash de cada capa presente y del Gold versionado).

Cualquier paso en rojo deja el run en rojo y **bloquea** el job
`publish-image`, que solo publica la imagen en `ghcr.io` desde `main`.

`.github/workflows/model-pipeline.yml` ejecuta ademas un **smoke test de
entrenamiento** completo (`scripts/train.py` sobre el Gold versionado).

`.github/workflows/release.yml` (**manual**, `workflow_dispatch`) publica la
version en **PyPI** y **Docker Hub**; requiere configurar los secretos
`PYPI_API_TOKEN`, `DOCKERHUB_USERNAME` y `DOCKERHUB_TOKEN` en el repositorio
(ver cabecera del fichero). Sin ellos el paso de login/upload falla, que es
el comportamiento esperado hasta que el propietario los defina.

**Flujo de ramas** (detalle en [`CONTRIBUTING.md`](CONTRIBUTING.md)):

```text
main ──► feature/<nombre> ──► pull request ──► checks en verde ──► merge en main
                │
                └── develop (rama de integración: recibe los pushes directos)
```

**Promocion del modelo (manual y documentada):**

```bash
python scripts/promote_model.py --run-id <RUN_ID>                        # → alias `challenger`
python scripts/promote_model.py --run-id <RUN_ID> \
    --promote-to-champion --confirm-reviewed                             # → alias `champion`
```

* La **v1** se marca como `baseline`.
* Antes de promover, el script **compara** `test_macro_f1` de la candidata con
  la del `champion` y se niega si no mejora (`--force` para forzar).
* La promocion es **manual**: exige `--confirm-reviewed` (revision humana) y
  no existe job automatico que asigne `champion`.

---

## 14. Operacion, monitorizacion y reentrenamiento

Guia completa en **[`docs/operacion.md`](docs/operacion.md)**. Resumen:

* **Despliegue:** `docker compose up --build`; verificacion con `docker compose ps`
  y `curl localhost:8000/health` (evidencia en `docs/operacion.md`).
* **Logging:** cada peticion escribe una linea JSON con timestamp, nivel,
  endpoint, estado y latencia.
* **Metricas:** `GET /metrics` agrega volumen, tasa de error y percentiles de latencia.
* **Drift:** `python scripts/check_drift.py --data <dataset>` calcula el PSI por
  feature frente a `config/drift_baseline.json` y **alerta** por encima de 0.2.
* **Reentrenamiento:** ver seccion 4 de `docs/operacion.md` (criterios,
  cadencia anual con los microdatos de la DGT y disparador por drift).

---

## 15. Licencia y Autoria

* **Proyecto:** Trabajo Fin de Master (TFM) - Master en Ciencia de Datos e Inteligencia Artificial.
* **Licencia:** [MIT](LICENSE).
* **Contribuir:** ver [CONTRIBUTING.md](CONTRIBUTING.md).
