# data/gold

**Origen:** agregación de `data/silver/ACC_ANIMALES_burgos_silver.csv` en
`notebooks/03_features_gold.ipynb` (1 fila por `tramo_id` de 10 km).

**Cómo se usa:** dataset de modelado del TFM. De él salen las 9 features y el
target `vulnerabilidad` (`Alto`/`Medio`/`Bajo`, terciles del score de
vulnerabilidad) que consumen `src/acciguard/features/`, el entrenamiento
(`scripts/train.py`), la API (`app/api_fastapi.py`) y Streamlit.

| Campo | Valor |
| --- | --- |
| Fichero versionado | `accidentalidad_burgos_gold.csv` (622 filas × 15 columnas) |
| Contrato (esquema, rangos, clases) | `src/acciguard/data/pipeline.py` → `validate_gold()` |
| Integridad | SHA-256 en `../manifest.sha256`; verificado por `tests/test_data.py` |
| Regeneración | `python scripts/build_data_manifest.py` tras regenerar el Gold |

El resto de capas (`bronze`, `silver`, `raw`) **no se versionan** en Git: se
regeneran desde la fuente (DGT) con los notebooks `00`→`03`. Sus hashes sí
figuran en `../manifest.sha256` para detectar alteraciones locales.
