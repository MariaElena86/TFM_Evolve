# Entrega 2: Datos y Preparación

**Asignatura:** Proyecto Final de Máster (TFM)  
**Máster:** Máster en Ciencia de Datos e Inteligencia Artificial  
**Proyecto:** AcciGuard Burgos — Clasificación de Vulnerabilidad Vial ante Colisiones con Animales  

---

## 1. Qué Datos Necesita el Producto

El objetivo de **AcciGuard Burgos** es clasificar el nivel de vulnerabilidad vial (**`Alto`**, **`Medio`**, **`Bajo`**) en los tramos de la red viaria de la provincia de Burgos ante colisiones con animales (fauna silvestre/cinegética y animales domésticos).

### 📌 Unidad de Análisis
La unidad fundamental de observación es el **tramo de carretera**: segmentos de unos 10 km identificados por `tramo_id` (ej. *N234_KM460_470*). Cada observación acumula la siniestralidad histórica del tramo en el periodo de estudio junto con sus proporciones por condición (nocturnidad, especie, estacionalidad).

> **Nota de evolución:** el diseño inicial planteaba un trinomio (tramo,
> condición meteorológica, franja temporal); la integración de meteorología
> quedó fuera de esta versión (ver §5) y la franja temporal se modela como
> proporción nocturna (`pct_nocturno`, 20:00-07:00).

### 📋 Inventario de Datos

* **Imprescindibles (Must-Have):**
  1. **Histórico de Siniestralidad Vial (DGT):** microdatos oficiales `ACC_ANIMALES` con fecha, hora, carretera, punto kilométrico, especie, gravedad y víctimas.
  2. **Diccionario de variables de la DGT:** para tipar y codificar los microdatos de forma reproducible.
  3. **Geometría de la red (OpenStreetMap):** hitos kilométricos (`highway=milestone`) y trazados de carretera para situar cada tramo en el mapa real.
  4. **Franja Temporal:** clasificación nocturna/crepuscular (20:00-07:00) derivada de la hora del accidente.

* **Deseables (Nice-to-Have, no usados en esta versión):**
  1. **Series Meteorológicas (Open-Meteo API):** temperatura, precipitación y visibilidad por tramo y fecha.
  2. **Intensidad Media Diaria de Tráfico (IMD):** volumen de vehículos diario por tramo para normalizar la exposición al tráfico.

### ⏱️ Granularidad e Histórico Seleccionado
* **Granularidad final:** agregación por tramo (1 fila por `tramo_id` en el Gold). El evento individual (fecha/hora) vive en las capas Bronze y Silver.
* **Profundidad del Histórico:** **trienio 2023-2025** (7.660 accidentes): el periodo completo publicado por la DGT en microdatos de accidentes con animales.

---

## 2. Fuentes Reales y Viabilidad

Para garantizar la estabilidad y legalidad del producto sin depender de fuentes frágiles (evitando *web scraping* y datasets sintéticos de Kaggle), el proyecto se apoya exclusivamente en fuentes oficiales y APIs públicas abiertas:

| Fuente de Datos | Proveedor | Tipo de Acceso | Cobertura / Granularidad | Estabilidad y Calidad | Plan B / Contingencia |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Siniestralidad Vial** | DGT / Portal de Datos Abiertos del Gobierno | Descarga directa XLSX | Provincia de Burgos (2023-2025) / Evento | **Alta** (Fuente oficial del Estado) | Registros de la Junta de Castilla y León |
| **Geometría de Red Viaria** | OpenStreetMap (colaboradores, API Overpass) | API pública JSON / GeoJSON sin clave | Trazado de las 20 carreteras con más accidentes de Burgos + hitos kilométricos (`highway=milestone`) | **Alta** (comunidad activa; licencia ODbL) | IGN / MITMA para trazado oficial; simplificación lineal por coordenadas |

> La **meteorología (Open-Meteo API)** quedó como mejora futura: esta versión
> no la integra; la nocturnidad y la estacionalidad se cubren con las propias
> horas y fechas de los microdatos de la DGT.

### 🛠️ Ingesta de microdatos DGT
La ingesta parte de los Excel oficiales descargados en `data/raw/` (inmutables): la función `load_files()` de `src/acciguard/data/ingestion.py`, con la configuración de `config/files_config.yml`, los convierte a la capa Bronze de forma reproducible desde el notebook `00_ingesta_raw_a_bronze.ipynb`.

### 🗺️ Ingesta de geometría (OpenStreetMap)
El trazado de la red y sus **hitos kilométricos** se descargan de la [API Overpass](https://overpass-api.de/) de OpenStreetMap con `scripts/fetch_geo_data.py` (sin clave, con reintentos sobre varios espejos). Se guardan en `data/geo/` y de ahí los lee el mapa de la app: cada tramo del Gold se sitúa interpolando su pk medio (`N234_KM460_470` → 465) entre los dos hitos que lo flanquean. Los tramos de carreteras sin hitos en OpenStreetMap no se representan en el mapa real (limitación documentada en `data/geo/README.md`).

---

## 3. Uso, Privacidad y Datos Personales

### 📜 Licencias y Condiciones de Uso
1. **DGT y Datos Abiertos del Gobierno:** Regulados por la **Ley 37/2007** de reutilización de la información del sector público. Licencia abierta que permite uso académico y comercial citando la fuente original.
2. **OpenStreetMap:** © colaboradores de OpenStreetMap, licencia **ODbL** (Open Database License); exige atribución, que se hace en la app y en `scripts/fetch_geo_data.py`.
3. **Open-Meteo API (fuente prevista, no utilizada en esta versión):** licencia **CC BY 4.0** (Attribution 4.0 International), libre para uso analítico con atribución.
4. **IGN / MITMA:** Licencia de datos abiertos geográficos con fines de representación e investigación (fuente alternativa de trazado oficial, no usada en esta versión).

### 🔒 Minimización y Anonimización (Cumplimiento RGPD)
Siguiendo el principio de **minimización de datos personales** exigido en el máster:
* **Cero datos personales:** El dataset de la DGT es filtrado en la extracción para descartar cualquier identificador personal (nombres de conductores, matrículas, edades o número de atestado).
* **Anonimización espacial:** Los eventos se agregan espacialmente a nivel de tramo carretero y franja horaria. Ninguna persona física o vehículo individual es identificable en ninguna de las capas de datos (`Bronze`, `Silver` o `Gold`).

---

## 4. Del Dato Bruto al Dato Utilizable (Flujo Medallón)

El flujo de procesamiento de datos se estructura en tres capas inmutables y de responsabilidad aislada:

```text
[ Fuentes Externas: Excel DGT + OpenStreetMap ]
                │
                ▼
      [ Bronze ]  ──► data/bronze/   CSV de ingesta inmutables (1 fila = 1 accidente)
                │
                ▼
      [ Silver ]  ──► data/silver/   tipado ISO, especies, nocturnidad, tramo de 10 km
                │
                ▼
      [ Gold ]    ──► data/gold/      agregación por tramo + target multiclase
```

### 📋 Descripción Detallada de Capas

1. **🥉 Capa Bronze (Raw):**
   * **Objetivo:** Garantizar la trazabilidad y reproducibilidad del proyecto.
   * **Contenido:** `data/bronze/ACC_ANIMALES_burgos_2023_raw.csv` (y versiones 2024/2025) más `diccionario_datos_acc_animales.csv`, generados desde los Excel de `data/raw/`. Copia fiel e inmutable: no se aplica ninguna limpieza sobre esta capa.

2. **🥈 Capa Silver (Clean & Enriched):**
   * **Objetivo:** Unificar esquemas, tipar columnas y agregar los accidentes al tramo.
   * **Transformaciones:**
     * Conversión de cadenas de texto a timestamps ISO 8601 (`YYYY-MM-DD HH:MM:SS`).
     * Recodificación de especies (corzo, jabalí, resto de fauna cinegética y doméstica) y de la franja nocturna/crepuscular (20:00-07:00).
     * Asignación del tramo de 10 km a partir de la carretera y el punto kilométrico del accidente.
   * **Fichero:** `data/silver/ACC_ANIMALES_burgos_silver.csv`.

3. **🥇 Capa Gold (Model-Ready):**
   * **Objetivo:** Servir como única fuente de verdad para la fase de Machine Learning y la UI de Streamlit.
   * **Estructura de la Tabla Gold (`data/gold/accidentalidad_burgos_gold.csv`, 622 filas × 15 columnas):**

| Columna | Tipo de Dato | Descripción |
| :--- | :--- | :--- |
| `tramo_id` | `String` | Identificador único del tramo de 10 km (ej. `N234_KM460_470`) |
| `carretera` | `String` | Código de la vía (ej. `N-234`, `CL-629`) |
| `tipo_via` | `String` | Tipo de vía |
| `titularidad_via` | `String` | Titularidad de la vía |
| `total_accidentes` | `Integer` | Accidentes acumulados en el tramo (2023-2025) |
| `promedio_anual_acc` | `Float` | Accidentes por año |
| `pct_nocturno` | `Float` | Proporción nocturna/crepuscular (20:00-07:00) |
| `pct_cinegetico` | `Float` | Proporción de fauna cinegética |
| `pct_corzo` | `Float` | Proporción de colisiones con corzo |
| `pct_jabali` | `Float` | Proporción de colisiones con jabalí |
| `pct_meses_criticos` | `Float` | Proporción en meses de celo/caza |
| `total_victimas` | `Integer` | Víctimas acumuladas |
| `pct_victimas` | `Float` | Proporción de accidentes con víctimas |
| `score_vulnerabilidad` | `Float` | Índice de vulnerabilidad (suma ponderada). **No entra al modelo** (leakage: el target es su discretización) |
| **`vulnerabilidad`** | `String` | **Variable Target:** **`Alto`**, **`Medio`**, **`Bajo`** (terciles del score) |

> ⚠️ **Regla de Aislamiento MLOps:** Las transformaciones de modelado como *Split Train/Test*, *StandardScaler* u *One-Hot Encoding* se realizan exclusivamente en los scripts de entrenamiento (`src/acciguard/features/` y `src/acciguard/models/`), manteniendo la capa Gold limpia e independiente de algoritmos específicos. La integridad del Gold está catalogada en `data/manifest.sha256` y verificada por `tests/test_data.py` y por CI.

---

## 5. Riesgos y Limitaciones del Conjunto de Datos

1. **Balance de clases por construcción:** el target son los terciles del score (212 `Alto` / 205 `Medio` / 205 `Bajo`), por lo que las clases quedan casi equilibradas; el entrenamiento usa `class_weight='balanced'` y se evalúa con Recall y F1 por clase. El target refleja el **ranking** del score, no una probabilidad absoluta de siniestralidad.
2. **Cobertura temporal y geográfica:** sólo la provincia de Burgos y el trienio 2023-2025; el modelo no es extrapolable a otras provincias ni a periodos distintos sin reentrenar.
3. **Cobertura del mapa real:** no todas las carreteras tienen hitos kilométricos en OpenStreetMap; esos tramos no aparecen en el mapa real (siguen visibles en el mapa esquemático y en el ranking). Detalle en `data/geo/README.md`.
4. **Resiliencia y Reproducibilidad:** el Gold versionado y el manifiesto SHA-256 (`data/manifest.sha256`) hacen el proyecto autónomo y reproducible localmente: las capas se regeneran desde la fuente con los notebooks `00`→`03` y `data/geo/` se regenera de forma idempotente con `scripts/fetch_geo_data.py` (varios espejos y reintentos).
