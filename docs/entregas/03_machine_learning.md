# 03 - Machine Learning

## Formulación

Clasificación multiclase de vulnerabilidad de un tramo bajo una combinación de condición meteorológica y temporal: **Alto**, **Medio** o **Bajo**. La unidad de evaluación es un tramo-periodo futuro, no un registro individual aleatorio.

## Modelos y baseline

- **Baseline:** clasificador mayoritario (`DummyClassifier`) para establecer el mínimo que debe superar cualquier modelo.
- **Regresión logística multinomial:** referencia interpretable con codificación categórica y escalado dentro de un pipeline.
- **Árbol de decisión:** reglas no lineales comprensibles.
- **Random Forest:** candidato para interacciones y relaciones no lineales.

La selección final considera rendimiento, estabilidad, interpretabilidad y coste operativo de los errores, no solo accuracy.

## Implementación actual (Etapa 4 — notebook `04_modelado_ml.ipynb`)

Hitos 1 y 2 desarrollados sobre la capa Gold (`data/gold/accidentalidad_burgos_gold.csv`, 622 tramos × 15 columnas, 1 fila = 1 tramo):

- **División de datos (Train/Test Split):** matriz `X` de 9 features numéricas (`total_accidentes`, `promedio_anual_acc`, `pct_nocturno`, `pct_cinegetico`, `pct_corzo`, `pct_jabali`, `pct_meses_criticos`, `total_victimas`, `pct_victimas`) y `y = vulnerabilidad`. Split **80%/20% estratificado** (`stratify=y`, `random_state=42`) → **497 train / 125 test**, sin solape y con la proporción de clases equivalente en ambos subconjuntos (≈34% Alto, ≈33% Medio, ≈33% Bajo).
  - Exclusiones justificadas: `tramo_id` (identificador), las tres features categóricas (pendientes de codificación) y `score_vulnerabilidad` (**leakage** — el target es su discretización; incluirlo permitiría aprender la regla trivialmente).
- **Baseline:** `DummyClassifier(strategy="most_frequent")` mediante `make_baseline()` de `src/acciguard/models/baseline.py` (mismo código que usará `scripts/train.py`). Predice siempre la clase más frecuente del train (Alto).

| Modelo | Accuracy | F1-Macro | Balanced Accuracy |
|---|---|---|---|
| `baseline_mayoritario` | 0.3440 | 0.1706 | 0.3333 |

- **Umbral a superar:** Accuracy > 0.3440 y, como métrica principal, **F1-Macro > 0.1706**. El F1 por clase del baseline es 0.5119 en Alto y 0 en Medio y Bajo: cualquier modelo supervisado que no mejore el macro no aporta valor.
- **Nota sobre el split:** la validación cronológica descrita más abajo no es aplicable a nivel Gold, porque el dataset es un snapshot único del trienio 2023-2025 sin dimensión temporal por fila. Sería aplicable a nivel Silver (donde existe `ANYO`); el split estratificado es el que corresponde a la instrucción de esta etapa.

### Regresión logística (Etapa 4 — notebook `05_modelado_regresion_logistica.ipynb`)

Segundo notebook de modelado: implementa el clasificador **`regresion_logistica`** sobre el mismo split y las mismas 9 features que el notebook 04, con pipeline `StandardScaler` + `LogisticRegression(max_iter=1500, class_weight="balanced")`. Los hiperparámetros y la semilla se leen de `config/model_config.yaml` (mismo fichero que consume `src/acciguard/models/train.py`), y un `assert` comprueba que las features coinciden con `FEATURE_COLUMNS` de `src/acciguard/features/build_features.py`.

| Modelo | Accuracy | F1-Macro | Balanced Accuracy |
|---|---|---|---|
| `baseline_mayoritario` | 0.3440 | 0.1706 | 0.3333 |
| **`regresion_logistica`** | **0.9280** | **0.9269** | **0.9276** |

- **Recall por clase:** Bajo 1.0000, Alto 0.9535, Medio 0.8293 (la clase frontera, con 8 tramos Medio confundidos).
- **Reproducibilidad:** las métricas del notebook coinciden exactamente con las registradas en MLflow para `regresion_logistica` (macro-F1 0.9269, balanced accuracy 0.9276), es decir, el cuaderno reproduce el entrenamiento de producción.
- **Interpretabilidad:** los coeficientes estandarizados sitúan `pct_nocturno` como la variable con más peso (+4.538 Alto / −4.291 Bajo), seguida de `total_accidentes` y `promedio_anual_acc` (±2.31); `pct_corzo` apenas aporta (−0.018 en Alto).
- **Comparativa:** frente al champion `arbol_decision` (0.9364) pierde 0.0095 de macro-F1, pero aporta el modelo lineal interpretable que sirve de referencia y de explicación para el Centro de Control.

### Árbol de decisión (Etapa 4 — notebook `06_arbol_decision.ipynb`)

Tercer notebook de modelado: `DecisionTreeClassifier(max_depth=8, class_weight="balanced")` con la configuración leída de `config/model_config.yaml`, el mismo split estratificado y las mismas 9 features (validadas con `assert` contra `FEATURE_COLUMNS`).

| Modelo | Accuracy | F1-Macro | Balanced Accuracy |
|---|---|---|---|
| `baseline_mayoritario` | 0.3440 | 0.1706 | 0.3333 |
| `regresion_logistica` (nb 05) | 0.9280 | 0.9269 | 0.9276 |
| **`arbol_decision`** | **0.9360** | **0.9364** | **0.9357** |

- **Recall por clase:** Alto 0.9535, Medio 0.9512, Bajo 0.9024 (4 tramos Bajo confundidos con Medio).
- **Reproducibilidad:** F1-Macro 0.9364 idéntico al registrado en MLflow para `arbol_decision`.
- **Interpretabilidad:** incluye el diagrama del árbol (profundidad ≤ 3 visualizada) y la importancia Gini por feature.

### Random Forest (Etapa 4 — notebook `07_random_forest.ipynb`)

Cuarto notebook de modelado: `RandomForestClassifier(n_estimators=300, max_depth=12, class_weight="balanced")` desde `config/model_config.yaml`, mismo split y features que el resto de candidatos.

| Modelo | Accuracy | F1-Macro | Balanced Accuracy |
|---|---|---|---|
| `baseline_mayoritario` | 0.3440 | 0.1706 | 0.3333 |
| `arbol_decision` (nb 06) | 0.9360 | 0.9364 | 0.9357 |
| **`random_forest`** | **0.9280** | **0.9280** | **0.9276** |

- **Recall por clase:** Alto 0.9535, Medio 0.9024, Bajo 0.9268.
- **Reproducibilidad:** F1-Macro 0.9280 idéntico al registrado en MLflow para `random_forest`.
- **Interpretabilidad:** importancia promediada de features sobre los 300 árboles.



- Holdout cronológico: el periodo más reciente se reserva para test y no participa en el ajuste de preprocesado.
- Evaluación adicional recomendada: holdout por carretera/tramo para medir generalización espacial.
- Evitar partición aleatoria de filas correlacionadas entre el mismo tramo y periodos próximos.
- El umbral que define la etiqueta se fija mediante criterio experto y datos de desarrollo; nunca se ajusta usando el test.

## Métricas técnicas

- Macro-F1 como métrica principal por tratar las tres clases de forma equilibrada.
- Balanced accuracy, recall por clase y matriz de confusión.
- Reportar intervalos/variación temporal cuando el volumen permita evaluación por varios periodos.

## Coste y métricas de negocio

Un falso negativo de clase Alto puede dejar un tramo sin atención preventiva; un falso positivo puede desviar sal, patrullas o inspecciones. El coste relativo debe acordarse con el Centro de Control y Conservación antes de fijar umbrales de decisión. No se declaran ahorros ni reducciones de siniestros sin evaluación prospectiva.

## Tracking y entrega

- MLflow registra checksum del dataset, configuración, split, features, modelos, métricas y artefactos de evaluación.
- Solo un modelo revisado puede recibir el alias de producción en el Model Registry.
- FastAPI expone la clase y probabilidades para un tramo/condición.
- Streamlit permite explorar la predicción como apoyo; muestra su carácter orientativo y evita recomendaciones automáticas de despliegue.
- CI prueba código y contratos; el pipeline de modelo realiza smoke training reproducible sobre fixture sintético, no sobre datos reales.
