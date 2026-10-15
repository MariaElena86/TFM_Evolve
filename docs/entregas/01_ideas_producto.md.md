# Idea 1 — StockWise AI: Predicción de demanda para pequeños comercios

## Problema que resuelve

Muchos pequeños comercios tienen dificultades para planificar sus compras, lo que puede provocar exceso de productos o falta de existencias. StockWise AI utilizará datos históricos de ventas para predecir la demanda futura y ayudar a los negocios a tomar mejores decisiones de compra.

## Motivación para realizar el proyecto

El proyecto busca aplicar los conocimientos del máster a un problema real del mercado. Permitirá utilizar Python, bases de datos, estadística, Machine Learning, Power BI e IA generativa para desarrollar una herramienta que mejore la planificación comercial.

## ¿A quién impacta?

- Pequeños comercios y tiendas especializadas.
- Responsables de compras y aprovisionamiento.
- Empresas de distribución.
- Responsables de negocio que necesitan mejorar la planificación de ventas.

## ¿Qué datos necesitaríamos?

- Historial de ventas por producto y fecha.
- Cantidades vendidas y precios.
- Información sobre productos y categorías.
- Datos de inventario disponible para analizar roturas de stock.
- Plazos de entrega y costes de almacenamiento para optimizar las reposiciones.

## ¿Existen estos datos? Aquí aparece el principal reto

Sí, existen conjuntos de datos públicos y gratuitos, como **Online Retail II**, disponible en el repositorio UCI, que contiene más de un millón de registros de transacciones minoristas.

Estos datos permiten analizar las ventas históricas, identificar tendencias y desarrollar modelos de predicción de demanda.

Sin embargo, no incluyen información completa sobre inventario, plazos de entrega ni costes de almacenamiento. Por ello, estas funcionalidades adicionales requerirían datos complementarios o simulaciones.

Fuente: https://archive.ics.uci.edu/dataset/502/online+retail+ii

## ¿Qué tipo de solución se desarrollaría?

Se desarrollaría una **aplicación de análisis y predicción de ventas**, acompañada de un cuadro de mando interactivo en Power BI.

La herramienta permitiría al usuario consultar las ventas históricas, visualizar las previsiones de demanda por producto y detectar referencias cuyas ventas podrían aumentar o disminuir.

Además, incorporaría un asistente de IA generativa capaz de explicar los resultados en lenguaje sencillo y elaborar informes con recomendaciones para planificar las compras.

En una segunda fase, se podría añadir un módulo de simulación de inventario para comparar diferentes estrategias de reposición y estimar sus posibles costes y beneficios.

## ¿Por qué tiene valor?

- **Mejor toma de decisiones:** anticipar qué productos pueden tener mayor demanda.
- **Ahorro de tiempo:** automatizar el análisis de ventas y la elaboración de informes.
- **Reducción potencial de costes:** mejorar la planificación de compras y evitar excesos de productos.
- **Mejor planificación:** anticipar cambios en las ventas.
- **Automatización:** generar alertas e informes mediante IA generativa.

El proyecto permitirá construir un prototipo basado en datos reales y evaluar su utilidad mediante métricas de predicción y simulaciones de distintas estrategias de compra.
--------------------------------------------------------------------------------------------------------------------

# Idea 2 — EnergyPilot AI: Predicción y optimización del consumo energético

### Problema que resuelve
Los hogares y las empresas consumen electricidad en diferentes horarios, pero no siempre conocen sus patrones de consumo ni cuándo se producen aumentos anómalos. Esto dificulta identificar oportunidades de ahorro y planificar el uso de la energía.

### Motivación para realizar el proyecto
Aplicar los conocimientos del máster para desarrollar una herramienta que ayude a comprender y mejorar el consumo energético, contribuyendo al ahorro económico y a la sostenibilidad.

### ¿A quién impacta?
Pequeñas empresas, responsables de edificios, gestores energéticos y organizaciones que buscan reducir su consumo eléctrico.

### ¿Qué datos necesitaríamos?
- Consumo eléctrico histórico por fecha y hora.
- Temperatura y condiciones meteorológicas.
- Precios de la electricidad.
- Calendario, día de la semana y estacionalidad.

### ¿Existen estos datos?
Sí. Existen conjuntos de datos públicos y gratuitos, como *Appliances Energy Prediction* de UCI, que contiene 19.735 registros de consumo energético y variables ambientales de una vivienda. También existe Open Power System Data, con series temporales de consumo eléctrico y precios para distintos países europeos. <Cite refs={["turn250340search2","turn250340search1"]}/>

Fuentes:
- https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction
- https://data.open-power-system-data.org/time_series/

### ¿Qué tipo de solución se desarrollaría?
Una aplicación que prediga el consumo energético, detecte patrones anómalos y muestre oportunidades potenciales de ahorro. Incluiría un dashboard en Power BI y un asistente de IA generativa que explique los patrones detectados y proponga medidas de eficiencia.

### ¿Por qué tiene valor?
- **Ahorro económico:** identificar periodos de consumo elevado.
- **Eficiencia energética:** detectar patrones que merecen revisión.
- **Sostenibilidad:** contribuir a reducir el consumo innecesario.
- **Mejor planificación:** anticipar la demanda energética.
- **Automatización:** generar informes y recomendaciones mediante IA.


------------------------------------------------------------------------------------------------------------------
# **IDEA 3 – Sistema de predicción del abandono universitario**

**Problema que resuelve:**
Muchas universidades detectan demasiado tarde a los estudiantes con riesgo de abandonar sus estudios. Esto dificulta actuar a tiempo y ofrecer el apoyo necesario. Mediante el análisis de datos académicos y de comportamiento, el proyecto busca identificar a estos estudiantes de forma temprana para facilitar acciones que mejoren su permanencia.
**Motivación:**
El abandono universitario tiene un impacto negativo tanto para los estudiantes como para las universidades. Este proyecto permite aplicar técnicas de Ciencia de Datos e Inteligencia Artificial a un problema real y con impacto social. Además, existen datos públicos que hacen viable su desarrollo.

**A quién impacta**
* Universidades.
* Tutores y profesores.
* Departamentos de orientación.
* Estudiantes con riesgo de abandono.
**Por qué tiene valor:**
* Ayuda a detectar estudiantes en riesgo antes de que abandonen.
* Mejora la toma de decisiones de la universidad.
* Permite planificar acciones de apoyo de forma más eficaz.
* Contribuye a reducir el abandono y mejorar el éxito académico.

## Solucion 1. Orientador de carreras universitarias para estudiantes
Objetivo: Desarrollar una herramienta que ayude a un estudiante a elegir la carrera universitaria más adecuada según su perfil académico, intereses y aptitudes.

¿Qué datos necesitarías?
Calificaciones de Bachillerato o Secundaria.
Notas de acceso a la universidad.
Asignaturas en las que obtiene mejores resultados.
Tests de aptitudes o intereses vocacionales.
Datos de estudiantes anteriores:
carrera elegida
rendimiento en la universidad
abandono o finalización
Inserción laboral por carrera.

### ¿Existen estos datos? Aquí aparece el principal problema.
Los datos completos de estudiantes no suelen ser públicos por motivos de privacidad.
Sí existen datos abiertos sobre:
notas de corte
oferta de plazas
tasas de graduación
inserción laboral
rendimiento por titulaciones
pero no es fácil encontrar un conjunto de datos que relacione las notas y aptitudes de miles de estudiantes con la carrera que finalmente les fue mejor.
### Conclusión: La idea es muy interesante, pero puede ser complicada si dependes únicamente de datos abiertos.

## Solución 2. Análisis de bajas y cambios de carrera
Objetivo: Analizar qué factores provocan que un estudiante abandone una titulación o solicite un traslado a otra carrera, permitiendo a la universidad mejorar la planificación y, en universidades privadas, estimar el impacto económico.

¿Qué datos necesitarías?
Matrículas por curso.
Número de bajas.
Cambios de titulación.
Curso en el que abandonan.
Edad.
Sexo.
Nota de acceso.
Rama de conocimiento.
Becas.
Rendimiento académico.
Número de créditos aprobados.
Titulación de destino.

### ¿Existen estos datos?
Aquí hay muchas más posibilidades.
En España existen datos abiertos de:
Ministerio de Ciencia, Innovación y Universidades.
Sistema Integrado de Información Universitaria (SIIU).
INE.
Portales Open Data de algunas universidades.
Aunque normalmente los datos son agregados, sí permiten estudiar:
abandono por titulaciones
permanencia
rendimiento
graduación
movilidad
matrícula

Con ello podrías:
identificar las titulaciones con mayor riesgo de abandono;
detectar en qué curso se producen más bajas;
analizar los factores asociados al cambio de carrera;
estimar la evolución futura de las matrículas;
ayudar a planificar recursos docentes y, en universidades privadas, apoyar la planificación económica.




