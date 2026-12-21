# notebooks

Notebooks exclusivos para EDA y prototipado. Convención aplicada: `<orden>_<descripción>.ipynb`, donde el orden sigue el flujo medallón (Bronze → Silver → Gold).

| Notebook | Capa | Contenido |
|---|---|---|
| `00_ingesta_raw_a_bronze.ipynb` | Bronze | Ingesta Raw→Bronze (2023-2025) + generación del diccionario de datos |
| `01_eda_bronze.ipynb` | Bronze | EDA de los accidentes con animales (volumen, especies, temporalidad, vía) |
| `02_transformacion_silver.ipynb` | Silver | Tramos de 10 km, features derivadas y publicación de Silver |
| `03_features_gold.ipynb` | Gold | Agregación por tramo, Índice de Vulnerabilidad y target multiclase |
| `04_modelado_ml.ipynb` | ML | Train/Test split estratificado y modelo baseline (DummyClassifier) |
| `05_modelado_regresion_logistica.ipynb` | ML | Regresión logística multinomial (StandardScaler + class_weight balanceado), métricas vs baseline, matriz de confusión y coeficientes |
| `06_arbol_decision.ipynb` | ML | Árbol de decisión (`max_depth` del YAML), comparativa vs baseline/logística, matriz de confusión, diagrama del árbol e importancia Gini |
| `07_random_forest.ipynb` | ML | Random Forest (300 árboles, `max_depth` del YAML), comparativa vs baseline/logística/árbol, matriz de confusión e importancia promediada |
| `08_validacion_temporal.ipynb` | ML | **Holdout temporal real**: train 2023-2024 → test 2025 con umbrales del train (cero fuga), comparación vs split aleatorio, baseline de persistencia y referencias Gold 05-07 |
