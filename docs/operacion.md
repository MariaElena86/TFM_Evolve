# Operación — AcciGuard Burgos

> Guía operativa del despliegue, la monitorización, la detección de drift y el
> reentrenamiento. La ficha del modelo está en [`model_card.md`](model_card.md).

## 1. Despliegue

### 1.1 Levantar el sistema

```bash
docker compose up --build
docker compose ps          # todos los servicios "healthy"
curl http://localhost:8000/health        # {"status":"ok", ...}
curl http://localhost:8501               # Streamlit
curl http://localhost:5000               # MLflow
```

El `Dockerfile` declara un `HEALTHCHECK` contra `GET /health` y
`docker-compose.yml` lo repite para `api`, `mlflow` y `jupyter`. El servicio
`train` (perfil `training`) espera a que MLflow esté sano antes de entrenar:

```bash
docker compose --profile training run --rm train
```

### 1.2 Componentes y puertos

| Servicio | Puerto | Imagen | URL en el navegador | Verificación |
| --- | --- | --- | --- | --- |
| `api` (FastAPI) | 8000 | `acciguard:local` | `http://localhost:8000/docs` | `GET /health`, `GET /metrics`, Swagger en `/docs` |
| `app` (Streamlit) | 8501 | `acciguard:local` | `http://localhost:8501` | interfaz web |
| `mlflow` (tracking + registry) | 5000 | `ghcr.io/mlflow/mlflow:v3.18.1` | `http://localhost:5000` | `GET /health` |
| `jupyter` (perfil `jupyter`) | 8888 | `acciguard-notebooks:local` | `http://localhost:8888` | `GET /api` |
| `qdrant` (perfil `genai`) | 6333 | `qdrant/qdrant:v1.12.1` | `http://localhost:6333` | opcional (LLMOps deshabilitado) |

> **Aviso `ERR_NAME_NOT_RESOLVED`:** `http://api:8000` **no** es una URL de
> navegador. `api` sólo resuelve dentro de la red de Docker (así lo usa
> `API_URL` en `docker-compose.yml`); desde el host hay que usar
> `http://localhost:8000`. Los puertos se publican en `127.0.0.1`, así que
> tampoco cargan desde otro equipo de la red local.

Jupyter no arranca con un `docker compose up` normal (tiene perfil propio):

```bash
docker compose --profile jupyter up -d   # http://localhost:8888
```


### 1.3 Variables de entorno

Ver `.env.example`. Todas son opcionales: los valores por defecto funcionan
con `docker compose up`.

### 1.4 Datos del mapa real (`data/geo/`)

El mapa de OpenStreetMap de la app lee dos ficheros versionados:

| Fichero | Contenido |
| --- | --- |
| `data/geo/coordenadas_tramos.json` | lat/lon de cada tramo situado entre hitos km de OSM |
| `data/geo/carreteras.geojson` | trazado (`LineString`) de las carreteras principales |

Se regeneran de forma idempotente (espejos de Overpass + reintentos):

```bash
python scripts/fetch_geo_data.py                      # hitos km + trazados
python scripts/fetch_geo_data.py --solo-coordenadas   # sólo recalcula posiciones
python scripts/fetch_geo_data.py --refs N-232 CL-629  # recompletar trazados
```

`docker-compose.yml` monta `./data/geo` en el servicio `app` en solo lectura:
regenerados los ficheros basta con recargar el navegador. Sólo si cambian las
dependencias (`folium`, `streamlit-folium`) hay que reconstruir la imagen:
`docker compose up -d --build app`.

**Limitación operativa:** no todas las carreteras tienen hitos kilométricos
en OpenStreetMap; los tramos de las que no los tienen **no aparecen en el
mapa real** (siguen visibles en el mapa esquemático y en el ranking). Detalle
y licencia en [`data/geo/README.md`](../data/geo/README.md).

## 2. Monitorización

### 2.1 Logging estructurado

Cada evento se escribe como **una línea JSON por evento** (stdout), con
`timestamp`, `level`, `logger`, `message` y los campos extra del evento
(`endpoint`, `status`, `latency_ms`, `tramo_id`, `model_uri`...). Generado por
`acciguard.utils.logger.get_logger` / `JsonFormatter`.

```json
{"timestamp": "2026-12-14T13:20:11.412+00:00", "level": "INFO",
 "logger": "acciguard.api", "message": "inference",
 "endpoint": "/predict", "status": 200, "latency_ms": 7.9, "tramo_id": "TR-001"}
```

### 2.2 Métricas de inferencia

`GET /metrics` devuelve volumen, errores y latencia derivados de los logs
(módulo `acciguard.observability.metrics`):

```json
{
  "requests_total": 128,
  "errors_total": 1,
  "error_rate": 0.0078,
  "endpoints": {
    "/predict": {"requests": 100, "errors": 1,
                 "latency_ms_p50": 6.8, "latency_ms_p95": 14.2, "latency_ms_max": 41.0}
  }
}
```

**Qué vigilar:** `error_rate` por encima de ~1 %, `latency_ms_p95` por encima
de 100 ms, o cualquier `503` (modelo no disponible).

### 2.3 Disponibilidad

- `GET /health` → `200 {"status": "ok"}` mientras el modelo esté cargado.
- `503` en `/predict` si el modelo no se pudo cargar (revisar el log al arrancar).

## 3. Drift de datos

1. **Baseline versionado:** `config/drift_baseline.json` (distribución de las
   9 features sobre el Gold versionado). Regenerar con
   `python scripts/build_drift_baseline.py` cuando cambie el Gold.
2. **Comprobación:**

   ```bash
   python scripts/check_drift.py --data data/gold/accidentalidad_burgos_gold.csv
   # o con el paquete instalado:
   acciguard check-drift --data data/gold/accidentalidad_burgos_gold.csv
   ```

3. **Criterio:** PSI por feature; **alerta `drift_alert`** cuando
   `PSI >= 0.2` (`acciguard.observability.drift.DRIFT_THRESHOLD`). La alerta
   se emite por logging estructurado y el script sale con código distinto de 0.
4. **Qué hacer con la alerta:**
   - `PSI < 0.1` por todas las features → vigilar, sin acción.
   - `0.1 ≤ PSI < 0.2` → revisar la calidad de la ingesta (columnas, rangos).
   - `PSI ≥ 0.2` → **reentrenar** (sección 4) y regenerar el baseline.

## 4. Reentrenamiento

**Criterios de reentrenamiento** (cualquiera de ellos):

1. **Cadencia:** anual, cuando la DGT publica los microdatos del nuevo año
   (pipeline `scripts/ingesta_*` → notebooks `00`-`03` → Gold nuevo).
2. **Drift:** alerta `drift_alert` de la sección 3.
3. **Caída de métricas:** `best_test_macro_f1` por debajo del champion en
   una validación o recall de la clase `Alto` por debajo del umbral acordado.
4. **Cambio de contrato:** nuevas features, nuevas clases o nuevo target
   (actualizar `config/model_config.yaml`, `src/acciguard/data/pipeline.py`
   y `docs/model_card.md`, con tests).

**Procedimiento:**

```bash
# 1. Regenerar capas y Gold (notebooks 00→03), verificar integridad
python scripts/build_data_manifest.py && git diff --stat data/manifest.sha256

# 2. Entrenar los 4 candidatos
python scripts/train.py --data-path data/gold/accidentalidad_burgos_gold.csv

# 3. Registrar la candidata → alias `challenger`
python scripts/promote_model.py --run-id <RUN_ID>

# 4. Revisar métricas y ficha del modelo (revisión humana, obligatoria)

# 5. Promover a `champion` (compara contra el champion actual; `--force` si procede)
python scripts/promote_model.py --run-id <RUN_ID> --promote-to-champion --confirm-reviewed

# 6. Regenerar el baseline de drift y actualizar la model card
python scripts/build_drift_baseline.py
```

No hay promoción automática: el paso 5 es **manual y documentado**.

## 5. Verificación post-despliegue (checklist)

```bash
docker compose ps                                          # healthy
curl -s localhost:8000/health                              # {"status":"ok"}
curl -s localhost:8000/metrics | python -m json.tool       # volumen/latencia
curl -s -X POST localhost:8000/predict -H 'Content-Type: application/json' \
     -d '{"tramo_id":"TR-001","total_accidentes":42,...}'  # vulnerability_class
pytest -q --cov=acciguard --cov-fail-under=50              # >= 50 %
ruff check src app scripts tests                           # sin errores
```

## 6. Evidencia de operación real

Verificado el 2026-12-14 sobre este repositorio (Docker Desktop 29.9.3):

| Comprobación | Resultado |
| --- | --- |
| `docker build -t acciguard:rubric-check .` | ✅ build completo (multi-stage, 205 paquetes en `/opt/venv`) |
| `docker compose up -d --build` | ✅ `api`, `app` y `mlflow` en estado **healthy** |
| `docker inspect .State.Health.Status` | ✅ `healthy` en los tres servicios |
| `GET http://localhost:8000/health` | ✅ `{"status":"ok","service":"acciguard-api"}` |
| `docker compose --profile training run --rm train` | ✅ 4 candidatos + run raíz registrados en MLflow |
| `scripts/promote_model.py` (challenger → champion) | ✅ v1 `baseline`, v2 `champion` (comparación `test_macro_f1`) |
| `POST /predict` con payload de ejemplo | ✅ `{"vulnerability_class":"Alto", "probabilities":{...}}` |
| `GET /metrics` | ✅ volumen, `error_rate` y latencia p50/p95 por endpoint |
| `GET http://localhost:8501/_stcore/health` (Streamlit) | ✅ `ok` |
| `pytest --cov=acciguard --cov-fail-under=50` | ✅ 66 tests, **74.67 %** cobertura |
| `ruff check src app scripts tests` | ✅ sin errores |
| `pip-audit -r requirements.txt` | ✅ *No known vulnerabilities found* |
| `detect-secrets` vs `.secrets.baseline` | ✅ sin hallazgos nuevos |
| `build_data_manifest.py --check` | ✅ manifiesto verificado (hash de las capas presentes) |

## 7. Incidentes conocidos

| Síntoma | Causa | Acción |
| --- | --- | --- |
| `503` en `/predict` | Modelo no registrado en MLflow | `python scripts/train.py ...` + `promote_model.py` |
| `422` en `/predict` | Entrada fuera del contrato (`extra="forbid"`, rangos) | Corregir el payload (ver README §8.3) |
| Docker falla en `pip install` | Falta `LICENSE` en el build context | El `Dockerfile` lo copia ya (`COPY ... LICENSE ...`) |
| `pip-audit` en rojo | Dependencia vulnerable | Subir el pin en `requirements.txt` / `pyproject.toml` y reejecutar la suite |
| Drift falso positivo tras regenerar el Gold | Baseline desactualizado | `python scripts/build_drift_baseline.py` |
