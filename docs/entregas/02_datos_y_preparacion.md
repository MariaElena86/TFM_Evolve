# Entrega 2: Datos y Preparación

**Asignatura:** Proyecto Final de Máster (TFM)  
**Máster:** Máster en Ciencia de Datos e Inteligencia Artificial  
**Proyecto:** AcciGuard Burgos — Clasificación de Vulnerabilidad Vial ante Condiciones Meteorológicas Adversas  

---

## 1. Qué Datos Necesita el Producto

El objetivo de **AcciGuard Burgos** es clasificar el nivel de vulnerabilidad vial (**`Alto`**, **`Medio`**, **`Bajo`**) en las carreteras principales de la provincia de Burgos (**A-1**, **AP-1**, **N-120**, **N-232**, **N-627**) ante condiciones meteorológicas y temporales específicas.

### 📌 Unidad de Análisis
La unidad fundamental de observación es el trinomio:  
$$\text{Unidad de Análisis} = (\text{Tramo de Carretera}, \text{Condición Meteorológica}, \text{Franja Temporal})$$

Donde cada observación representa el comportamiento y siniestralidad histórica acumulada en un segmento de carretera (de aproximadamente 5 a 10 km) bajo un escenario ambiental concreto (ej. *Tramo A-1 PK 220-230, Nieve, Noche*).

### 📋 Inventario de Datos

* **Imprescindibles (Must-Have):**
  1. **Histórico de Siniestralidad Vial (DGT):** Registro de accidentes de tráfico con fecha, hora, carretera, punto kilométrico / tramo, gravedad y causa principal.
  2. **Series Meteorológicas Históricas (Open-Meteo API):** Registros horarios de temperatura, precipitación acumulada (lluvia), precipitación en forma de nieve y visibilidad (niebla).
  3. **Franja Temporal / Luz Solar:** Clasificación del registro en horario diurno o nocturno según la tabla orto/ocaso.

* **Deseables (Nice-to-Have):**
  1. **Intensidad Media Diaria de Tráfico (IMD):** Volumen de vehículos diario por tramo proporcionado por el Ministerio de Transportes (MITMA) para normalizar la exposición al tráfico.

### ⏱️ Granularidad e Histórico Seleccionado
* **Granularidad Temporal:** Horaria y diaria por tramo de carretera.
* **Profundidad del Histórico:** **3 a 5 años (2021-2024)**. Siguiendo las directrices del máster, trabajar con más de 5 años introduce ruido debido a cambios en la infraestructura vial o variaciones en los modelos de predicción meteorológica. 3-5 años ofrece la ventana óptima de estabilidad para entrenar modelos robustos.

---

## 2. Fuentes Reales y Viabilidad

Para garantizar la estabilidad y legalidad del producto sin depender de fuentes frágiles (evitando *web scraping* y datasets sintéticos de Kaggle), el proyecto se apoya exclusivamente en fuentes oficiales y APIs públicas abiertas:

| Fuente de Datos | Proveedor | Tipo de Acceso | Cobertura / Granularidad | Estabilidad y Calidad | Plan B / Contingencia |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Siniestralidad Vial** | DGT / Portal de Datos Abiertos del Gobierno | Descarga directa CSV / XLSX | Provincia de Burgos (2021-2024) / Evento | **Alta** (Fuente oficial del Estado) | Registros de la Junta de Castilla y León |
| **Meteorología Histórica** | Open-Meteo Historical Weather API | API REST (JSON) sin API Key | Coordenadas de Burgos / Horario | **Muy Alta** (10.000 peticiones diarias gratis) | Datos históricos AEMET OpenData |
| **Geometría de Red Viaria** | OpenStreetMap (colaboradores, API Overpass) | API pública JSON / GeoJSON sin clave | Trazado de las 20 carreteras con más accidentes de Burgos + hitos kilométricos (`highway=milestone`) | **Alta** (comunidad activa; licencia ODbL) | IGN / MITMA para trazado oficial; simplificación lineal por coordenadas |

### 🛠️ Ingesta e Integración por API
La ingesta de datos meteorológicos se realiza de forma automatizada mediante llamadas HTTP a la API de **Open-Meteo** especificando latitud/longitud de las estaciones y centroides de los tramos seleccionados en Burgos, obteniendo respuestas estruturadas en JSON.

### 🗺️ Ingesta de geometría (OpenStreetMap)
El trazado de la red y sus **hitos kilométricos** se descargan de la [API Overpass](https://overpass-api.de/) de OpenStreetMap con `scripts/fetch_geo_data.py` (sin clave, con reintentos sobre varios espejos). Se guardan en `data/geo/` y de ahí los lee el mapa de la app: cada tramo del Gold se sitúa interpolando su pk medio (`N234_KM460_470` → 465) entre los dos hitos que lo flanquean. Los tramos de carreteras sin hitos en OpenStreetMap no se representan en el mapa real (limitación documentada en `data/geo/README.md`).

---

## 3. Uso, Privacidad y Datos Personales

### 📜 Licencias y Condiciones de Uso
1. **DGT y Datos Abiertos del Gobierno:** Regulados por la **Ley 37/2007** de reutilización de la información del sector público. Licencia abierta que permite uso académico y comercial citando la fuente original.
2. **Open-Meteo API:** Licencia **CC BY 4.0** (Attribution 4.0 International), libre para uso analítico con atribución.
3. **OpenStreetMap:** © colaboradores de OpenStreetMap, licencia **ODbL** (Open Database License); exige atribución, que se hace en la app y en `scripts/fetch_geo_data.py`.
4. **IGN / MITMA:** Licencia de datos abiertos geográficos con fines de representación e investigación (fuente alternativa de trazado oficial, no usada en esta versión).

### 🔒 Minimización y Anonimización (Cumplimiento RGPD)
Siguiendo el principio de **minimización de datos personales** exigido en el máster:
* **Cero datos personales:** El dataset de la DGT es filtrado en la extracción para descartar cualquier identificador personal (nombres de conductores, matrículas, edades o número de atestado).
* **Anonimización espacial:** Los eventos se agregan espacialmente a nivel de tramo carretero y franja horaria. Ninguna persona física o vehículo individual es identificable en ninguna de las capas de datos (`Bronze`, `Silver` o `Gold`).

---

## 4. Del Dato Bruto al Dato Utilizable (Flujo Medallón)

El flujo de procesamiento de datos se estructura en tres capas inmutables y de responsabilidad aislada:

```text
[ Fuentes Externas ]
   │  (DGT CSV + Open-Meteo JSON)
   ▼
┌─────────────────────────────────────────────────────────┐
│ 🥉 CAPA BRONZE (Raw Data Inmutable)                      │
│ - Copia fiel de los archivos descargados/APIs           │
│ - Almacenamiento: data/bronze/                          │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────┐
│ 🥈 CAPA SILVER (Limpieza y Conciliación)                │
│ - Tipado estricto (Fechas ISO, floats, ints)            │
│ - Imputación de nulos y corrección de duplicados        │
│ - Generación de banderas: nieve, niebla, lluvia, noche  │
│ - Join espacio-temporal (Tramo + Clima + Fecha)         │
│ - Almacenamiento: data/silver/                          │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────┐
│ 🥇 CAPA GOLD (Model-Ready Dataset)                      │
│ - Consolidación del trinomio (Tramo, Clima, Noche)      │
│ - Cálculo del Target: Vulnerabilidad (Alto, Medio, Bajo)│
│ - Almacenamiento: data/gold/                            │
└─────────────────────────────────────────────────────────┘
```

### 📋 Descripción Detallada de Capas

1. **🥉 Capa Bronze (Raw):**
   * **Objetivo:** Garantizar la trazabilidad y reproducibilidad del proyecto.
   * **Contenido:** Contiene el fichero original de siniestros `data/bronze/dgt_burgos_raw.csv` y los JSON tal cual son devueltos por la API de Open-Meteo en `data/bronze/openmeteo_burgos_raw.json`. No se aplica ninguna modificación ni limpieza sobre esta capa.

2. **🥈 Capa Silver (Clean & Enriched):**
   * **Objetivo:** Unificar esquemas, tipar columnas y cruzar meteorología con la red viaria.
   * **Transformaciones:**
     * Conversión de cadenas de texto a timestamps ISO 8601 (`YYYY-MM-DD HH:MM:SS`).
     * Normalización de variables meteorológicas a indicadores booleanos de negocio:
       * `lluvia_activa`: Precipitación $> 0.2$ mm/h.
       * `nieve_activa`: Precipitación de nieve $> 0.0$ cm/h.
       * `niebla_activa`: Visibilidad $< 1000$ metros.
       * `es_nocturno`: Franja horaria fuera del rango de luz solar orto-ocaso.
     * Cruzado espacio-temporal asignando a cada accidente el registro meteorológico exacto de su tramo y hora.

3. **🥇 Capa Gold (Model-Ready):**
   * **Objetivo:** Servir como única fuente de verdad para la fase de Machine Learning y la UI de Streamlit.
   * **Estructura de la Tabla Gold (`data/gold/vulnerabilidad_tramos_burgos.csv`):**

| Columna | Tipo de Dato | Descripción |
| :--- | :--- | :--- |
| `id_tramo` | `String` | Identificador único del tramo (ej. `A1_PK215_225`) |
| `carretera` | `String` | Denominación de la vía (`A-1`, `AP-1`, `N-120`, `N-232`, `N-627`) |
| `condicion_clima` | `String` | Categoría atmosférica (`Nieve`, `Niebla`, `Lluvia`, `Despejado`) |
| `es_nocturno` | `Integer` | Indicador de franja nocturna (`1` = Noche, `0` = Día) |
| `total_accidentes` | `Integer` | Número histórico de siniestros acumulados en el tramo |
| `densidad_siniestros` | `Float` | Accidentes por kilómetro en esa condición |
| **`nivel_vulnerabilidad`** | `String` | **Variable Target:** **`Alto`**, **`Medio`**, **`Bajo`** |

> ⚠️ **Regla de Aislamiento MLOps:** Las transformaciones de modelado como *Split Train/Test*, *StandardScaler* u *One-Hot Encoding* se realizan exclusivamente en los scripts de entrenamiento (`src/features/` y `src/models/`), manteniendo la capa Gold limpia e independiente de algoritmos específicos.

---

## 5. Riesgos y Limitaciones del Conjunto de Datos

1. **Desequilibrio de Clases:** La gran mayoría de franjas horarias y tramos no presentan siniestros o se clasifican con vulnerabilidad `Baja`. Este desequilibrio será abordado durante la fase de Machine Learning mediante técnicas de ponderación de clases (`class_weight='balanced'`) y métricas orientadas a negocio (Recall y F1-score por clase).
2. **Resolución Espacial de la Meteorología:** La API de Open-Meteo proporciona datos basados en rejillas de interpolación meteorológica. Aunque la precisión es alta, microclimas muy localizados en desfiladeros o puertos de montaña pueden presentar pequeñas desviaciones respecto a la calzada.
3. **Resiliencia y Autonomía del Proyecto:** Al descargar e inmutabilizar las respuestas de la API en la capa **Bronze**, el proyecto es 100% autónomo y reproducible localmente aunque la API de Open-Meteo experimentara caídas temporales de servicio.
