# AcciGuard Burgos: Clasificacion de Vulnerabilidad Vial ante Colisiones con Animales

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
      [ Gold (Model-Ready) ] ──> Dataset agregado por (Tramo, Condicion) con calculo del indice de vulnerabilidad (Suma Ponderada)
                │
                ├──> [ MLflow Experiment Tracking ]
                ├──> [ FastAPI Service Backend ]
                └──> [ Streamlit Interactive Dashboard ]
```

---

## 5. Estructura del Repositorio

```text
.
├── .github/workflows/       # Pipelines de CI/CD (pytest, linting)
├── config/                  # Archivos YAML de configuracion (rutas, provincias, parametros)
├── data/                    # Almacenamiento Medallon (Bronze, Silver, Gold) [ignorado en Git]
├── docs/entregas/           # Entregables oficiales del Master
│   ├── 01_ideas_producto.md
│   ├── 02_datos_y_preparacion.md
│   └── 03_machine_learning.md
├── notebooks/               # Cuadernos Jupyter para EDA y experimentacion
│   ├── 00_ingesta_raw_a_bronze.ipynb
│   ├── 01_eda_bronze.ipynb
│   ├── 02_transformacion_silver.ipynb
│   ├── 03_features_gold.ipynb
│   └── 04_modelado_ml.ipynb
├── src/                     # Codigo fuente modular en Python
│   ├── data/                # Ingesta y ETL Medallon
│   ├── features/            # Feature engineering y calculo del Target
│   ├── models/              # Entrenamiento y evaluacion de modelos
│   └── utils/               # Conectores y logging
├── app/                     # Interfaces de usuario y API (Streamlit UI y FastAPI Backend)
├── tests/                   # Pruebas unitarias e integracion con Pytest
├── Dockerfile               # Configuracion del contenedor de la aplicacion
├── docker-compose.yml       # Orquestacion de servicios (Streamlit, FastAPI, MLflow)
├── requirements.txt         # Dependencias de Python
└── README.md                # Documentacion principal del proyecto
```

---

## 6. Guia de Instalacion y Ejecucion

### Opcion A: Despliegue con Docker Compose (Recomendado)

```bash
# 1. Clonar el repositorio
git clone <URL_REPOSITORIO>
cd acciguard-burgos

# 2. Configurar variables de entorno
cp .env.example .env

# 3. Construir y levantar los contenedores
docker-compose up --build
```

**Acceso a los Servicios:**
* Streamlit Frontend: http://localhost:8501
* FastAPI Backend: http://localhost:8000/docs
* MLflow Tracking Server: http://localhost:5000

---

### Opcion B: Ejecucion Local en Python

```bash
# 1. Crear y activar entorno virtual
python -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar la suite de pruebas
pytest tests/

# 4. Iniciar la aplicacion Streamlit
streamlit run app/main_streamlit.py
```

---

## 7. Licencia y Autoria

* **Proyecto:** Trabajo Final de Master (TFM) - Master en Ciencia de Datos e Inteligencia Artificial.
* **Licencia:** Licencia Abierta MIT.
