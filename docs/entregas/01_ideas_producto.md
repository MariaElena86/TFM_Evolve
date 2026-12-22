# Idea 1 - AcciGuard Burgos: Clasificación de Vulnerabilidad Vial ante Condiciones Meteorológicas Específicas

## Problema que resuelve

La información sobre accidentalidad vial y condiciones meteorológicas existe en fuentes públicas, pero normalmente se analiza por separado. Esto dificulta identificar qué tramos de carretera son más vulnerables ante fenómenos específicos como la nieve, la niebla, la lluvia o la conducción nocturna.

Mediante la integración y análisis de datos históricos de accidentes y meteorología, el proyecto busca clasificar los tramos de las principales carreteras de Burgos según su nivel de vulnerabilidad, generando conocimiento útil para el análisis de la seguridad vial y la identificación de zonas especialmente sensibles a determinadas condiciones ambientales.

---

## Motivación para realizar el proyecto
El proyecto aborda una problemática de interés social relacionada con la seguridad vial, contribuyendo a una mejor comprensión de cómo las condiciones meteorológicas influyen en la vulnerabilidad de determinados tramos de carretera. Desde el punto de vista técnico, permite aplicar conocimientos clave del Máster en Ciencia de Datos e Inteligencia Artificial, incluyendo integración y análisis de datos, ingeniería de variables, análisis geoespacial, Machine Learning supervisado, interpretabilidad de modelos y visualización de información. Los resultados podrían ser de utilidad para organismos de gestión del tráfico, servicios de conservación de carreteras, administraciones públicas e investigadores especializados en movilidad y seguridad vial. Además, la propuesta permite poner en práctica competencias fundamentales del máster mediante un caso de estudio real apoyado en fuentes de datos públicas y abiertas, como los registros históricos de accidentalidad de la DGT y los datos meteorológicos de Open-Meteo.
---

## A quién impacta

Los principales beneficiarios potenciales serían:

- Técnicos y analistas de organismos relacionados con la gestión del tráfico.
- Responsables de conservación y mantenimiento de carreteras.
- Administraciones públicas vinculadas a la seguridad vial.
- Investigadores del ámbito de la movilidad y el transporte.

De forma indirecta, también podrían beneficiarse los usuarios de las carreteras mediante una mejor comprensión de los factores que incrementan la vulnerabilidad de determinados tramos.

---

## Por qué tiene valor
El proyecto permite identificar y clasificar los tramos de carretera más vulnerables ante condiciones meteorológicas específicas, facilitando la detección de riesgos, la priorización de actuaciones preventivas y la planificación de intervenciones sobre la red viaria. Además, automatiza el análisis conjunto de datos históricos de accidentalidad y meteorología, generando conocimiento útil y fácilmente interpretable mediante mapas y clasificaciones que apoyan la toma de decisiones basada en datos

---

## Enfoque de Machine Learning y MVP

### Tipo de problema: 
Clasificación multiclase supervisada.

### Variable objetivo: 
Nivel de vulnerabilidad (Alta, Media, Baja)

### Variables de entrada
- Tipo de carretera.
- Historial de accidentalidad.
- Condición meteorológica (nieve, niebla, lluvia).
- Frecuencia de fenómenos adversos.
- Estacionalidad.
- Franja horaria (diurna/nocturna).
- Variables geográficas del tramo.

### Delimitar el ámbito geográfico:
Provincia de Burgos.
Carreteras principales (A-1, AP-1, N-120, N-232, N-627, etc.).

### Definir la unidad de análisis:

Tramo de carretera.
Condición meteorológica.
Franja temporal (día/noche).


### Algoritmos candidatos
- Regresión Logística Multinomial.
- Árboles de Decisión.
- Random Forest.

### Producto Mínimo Viable (MVP)
Aplicación web desarrollada en Streamlit que permita:

- Visualizar las principales carreteras de la provincia de Burgos en un mapa interactivo.
- Filtrar por condición meteorológica (nieve, niebla o lluvia).
- Analizar diferencias entre condiciones diurnas y nocturnas.
- Consultar la clasificación de vulnerabilidad de cada tramo.
- Mostrar un ranking de los tramos más vulnerables.
- Interpretar qué variables tienen mayor influencia en la clasificación generada por el modelo.

> **Estado del MVP:** entregados el mapa interactivo de las principales
> carreteras (OpenStreetMap), la clasificación de vulnerabilidad por tramo,
> el ranking y la consulta puntual con los agregados del tramo. Quedan como
> mejora futura el filtro por condición meteorológica y un módulo específico
> de interpretabilidad (la proporción nocturna ya aparece en el ranking).