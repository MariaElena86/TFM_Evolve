# Model card — AcciGuard Burgos

> Ficha del modelo servido en producción. Actualiza este documento cuando
> cambien los datos, las features o las métricas: el registro de versiones en
> MLflow es la fuente de verdad de las métricas, esta ficha es su resumen.

## 1. Identificación

| Campo | Valor |
| --- | --- |
| Nombre en el Model Registry | `AcciGuardVulnerabilidad` |
| Versión de referencia | `baseline` (v1) — alias `challenger` en la última candidata, `champion` en producción |
| Versión del paquete | `acciguard` 0.1.0 |
| Experimento MLflow | `acciguard-burgos` |
| Tarea | Clasificación multiclase (3 clases) |
| Métrica de selección | `test_macro_f1` |

## 2. Problema y uso previsto

Clasificar cada tramo kilométrico de la red viaria de la provincia de Burgos en
un nivel de **vulnerabilidad** (`Alto`, `Medio`, `Bajo`) ante colisiones con
animales, para priorizar actuaciones preventivas (senalización dinámica,
vallado cinegético, desbroce de márgenes, pasos de fauna).

**Uso prevido:** apoyo a la priorización preventiva en centros de gestión de
tráfico, administraciones titulares y servicios de conservación.

**Uso no previsto:** no sustituye el criterio del Centro de Control, no se usa
para multas, ni para asignar responsabilidad, ni para decisiones sobre personas
concretas.

## 3. Datos de entrenamiento

| Campo | Valor |
| --- | --- |
| Dataset | `data/gold/accidentalidad_burgos_gold.csv` |
| Origen | Microdatos oficiales de la DGT, accidentes de tráfico `ACC_ANIMALES` (2023-2025) |
| Filas | 622 tramos (1 fila por `tramo_id`) |
| Columnas | 15 (9 features + identificador + target + metadatos) |
| Etiquetas | Alto 212 / Medio 205 / Bajo 205 |
| Integridad | SHA-256 en `data/manifest.sha256`, verificado por `tests/test_data.py` |
| Partición | Estratificada 80/20, `random_state=42` (`stratified_holdout`) |

El Gold se regenera de forma reproducible desde Bronze/Silver; el checksum del
dataset usado en cada entrenamiento se registra en MLflow como parámetro
`dataset_sha256`.

## 4. Features (entrada)

| Feature | Tipo | Rango | Descripción |
| --- | --- | --- | --- |
| `tramo_id` | string | — | Identificador del tramo (no entra al modelo, solo como clave) |
| `total_accidentes` | entero | ≥ 0 | Accidentes acumulados 2023-2025 |
| `promedio_anual_acc` | float | ≥ 0 | Accidentes por año |
| `pct_nocturno` | float | [0, 1] | Proporción nocturna/crepuscular (20:00-07:00) |
| `pct_cinegetico` | float | [0, 1] | Proporción de fauna cinegética |
| `pct_corzo` | float | [0, 1] | Proporción de colisiones con corzo |
| `pct_jabali` | float | [0, 1] | Proporción de colisiones con jabalí |
| `pct_meses_criticos` | float | [0, 1] | Proporción en meses de celo/caza |
| `total_victimas` | entero | ≥ 0 | Víctimas acumuladas |
| `pct_victimas` | float | [0, 1] | Proporción de accidentes con víctimas |

## 5. Salida

`vulnerability_class ∈ {Alto, Medio, Bajo}` más las tres probabilidades
(`probabilities`), que suman 1.0.

## 6. Candidatos y métricas

Los cuatro candidatos se entrenan y registran en cada run bajo
`acciguard-model-comparison`:

| Candidato | Tipo |
| --- | --- |
| `baseline_mayoritario` | `DummyClassifier(strategy="most_frequent")` |
| `regresion_logistica` | `LogisticRegression` (balanced, max_iter 1500) |
| `arbol_decision` | `DecisionTreeClassifier` (max_depth 8) |
| `random_forest` | `RandomForestClassifier` (300 estimadores, max_depth 12) |

Métricas registradas por candidato (comparables entre ejecuciones):
`test_macro_f1`, `test_balanced_accuracy`, `test_recall_alto|medio|bajo`.

> **Consulta las métricas vigentes en MLflow** (`http://localhost:5000`,
> experimento `acciguard-burgos`): cada run guarda también
> `evaluation/evaluation.json`, `plots/confusion_matrix.png`,
> `reports/run_summary.md` y `reports/model_comparison.csv`. Este documento se
> actualiza con la cifra del run que se promueva a `champion`.

## 7. Limitaciones

- **Cobertura temporal:** solo trienio 2023-2025; no modela tendencias a largo plazo ni efectos de obras. El holdout temporal (train 2023-2024 → test 2025, notebook `08_validacion_temporal.ipynb`) confirma que el pipeline **no degrada en un año no visto** (macro-F1 0.998 vs 0.482 de la persistencia), pero el target sigue siendo el índice histórico, no una proyección futura.
- **Cobertura geográfica:** solo provincia de Burgos; no extrapolable a otras provincias sin reentrenar.
- **Agregación:** una fila por tramo; no distingue dentro del mismo tramo ni eventos puntuales (niebla, hielo) en el momento del siniestro.
- **Variables ausentes:** no usa meteorología en tiempo real, ni volumen de tráfico, ni estado de la vía.
- **Desbalance leve:** las clases están casi equilibradas por construcción (terciles), por lo que el target refleja el ranking del score y no una probabilidad absoluta de siniestralidad.
- **Corzo/jabali:** las proporciones de especie proceden del recuento de la DGT y pueden tener errores de clasificación en origen.
- **Sin intervalos de confianza:** devuelve un punto por tramo, no una estimación incierta.

## 8. Condicionantes de uso

- La clasificación es **relativa** (ranking entre tramos) y no una tasa absoluta de riesgo.
- Revisar el modelo si `scripts/check_drift.py` alerta (PSI ≥ 0.2, ver `docs/operacion.md`).
- No publicar predicciones por tramo sin supervisión del área técnica.

## 9. Trazabilidad

| Elemento | Dónde está |
| --- | --- |
| Runs, métricas y artefactos | MLflow (`mlruns/`, `sqlite:///mlflow.db`) |
| Versión de datos | `data/manifest.sha256` + parámetro `dataset_sha256` |
| Registro y promoción | `scripts/promote_model.py` (challenger → champion) |
| Firma del modelo | `MLmodel` de cada versión (`signature` + `input_example`) |
| Tests | `tests/` (66 pruebas, cobertura ~75 %) |
