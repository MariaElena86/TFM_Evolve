# data/raw

**Origen:** ficheros Excel oficiales descargados de la **DGT** (microdatos de
accidentes de tráfico `ACC_ANIMALES`, años 2023-2025) y el diccionario de
variables publicado por la propia DGT.

**Cómo se usa:** se leen tal cual (inmutables) desde `acciguard.data.ingestion`
y `notebooks/00_ingesta_raw_a_bronze.ipynb` para producir la capa Bronze.
No se versionan en Git; sus SHA-256 figuran en `../manifest.sha256`.

Rutas y provincias configurables en `config/files_config.yml`.
