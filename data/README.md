# data — Capas Medallón

| Capa | Contenido | Origen | Versionada en Git |
| --- | --- | --- | --- |
| `raw/` | Excel oficiales DGT `ACC_ANIMALES` (2023-2025) + diccionario | Descarga manual de la DGT | No (solo hash) |
| `bronze/` | CSV de ingesta inmutable, 1 fila = 1 accidente | `notebooks/00_ingesta_raw_a_bronze.ipynb` | No (solo hash) |
| `silver/` | Datos validados, tipados y geolocalizados por tramo | `notebooks/02_transformacion_silver.ipynb` | No (solo hash) |
| `gold/` | **Dataset de modelado**: 622 tramos × 15 columnas | `notebooks/03_features_gold.ipynb` | **Sí** (`accidentalidad_burgos_gold.csv`) |
| `geo/` | Trazados e hitos km de OpenStreetMap del mapa real | `scripts/fetch_geo_data.py` (API Overpass) | **Sí** (GeoJSON/JSON) |
| `processed/` | Salidas intermedias de scripts | scripts | No |

Cada subcarpeta tiene su propio `README.md` con el detalle.

**Integridad:** `manifest.sha256` cataloga el SHA-256 de todas las capas
tabulares. El Gold es el único fichero de datos versionado que entra en el
catálogo; `geo/` también va en Git (GeoJSON/JSON, fuera del catálogo: su
integridad la garantiza Git) y el resto se regeneran desde la
fuente. Regenerar el catálogo:

```bash
python scripts/build_data_manifest.py          # reescribe data/manifest.sha256
python scripts/build_data_manifest.py --check  # verifica sin reescribir (lo usa CI)
```

Los hashes se calculan sobre finales de línea normalizados a LF
(`sha256_file()` en `src/acciguard/data/pipeline.py`), así que el catálogo es
idéntico en Windows y en Linux.

El test `tests/test_data.py` verifica esquema, unicidad de `tramo_id`, rangos,
clases y que el hash del Gold coincide con el catálogo.
