# Guion del vídeo (5 minutos) — AcciGuard Burgos

> ### 📋 Ficha del encargo — NO se dice en vídeo
>
> Este bloque es la pauta para **quien graba**, no texto hablado. En el vídeo no se
> nombra el objetivo ni se hablan las reglas: la venta se hace **mostrando la
> aplicación y explicando qué hace y para qué sirve**, nunca anunciándola.
>
> - **Objetivo:** que el interesado salga sabiendo qué problema resuelve la
>   aplicación, quién la usa y qué gana con ella.
> - **Reglas:** nada de código, bases de datos, tablas de datos ni memoria escrita.
>   Solo lo que ve el usuario. Todo el peso está en la demo (75 %).
>
> **Cómo leer este guion:** lo único que se pronuncia está entre «...». Dentro de
> las comillas, lo que está en **negrita** es énfasis al hablar. Fuera de las
> comillas, *(cursiva entre paréntesis)* es una acción que hacer y lo demás
> (títulos, **Diapositiva:**, **En pantalla:**) son indicaciones tuyas o del editor.

| Bloque | Tiempo | % |
| :--- | :--- | --- |
| Gancho + contexto (problema, solución, quién lo usa, beneficio) | 0:00 – 1:15 | 25 % |
| Demostración en la app (4 escenas) | 1:15 – 4:15 | 60 % |
| Limitaciones, mejoras, próximos pasos y cierre | 4:15 – 5:00 | 15 % |

*Demostración + cierre = 75 % del tiempo, tal como pide el enunciado.*

**Material (tuyo, no se menciona en el vídeo):** app levantada (`docker compose up app`) y
`docs/presentacion/AcciGuard_Burgos_presentacion.pptx` para las diapositivas de apertura
y cierre. Capturas de respaldo en `docs/presentacion/img/`.

---

## 0:00 – 0:20 · Gancho (portada)

**Diapositiva:** portada con el nombre del producto.

> «**622 tramos de carretera vigilados. 7.660 accidentes en tres años.** Y
> recursos para actuar solo en unos pocos. **¿Por dónde empezamos?** Por donde
> más accidentes hay, diríamos… hasta que los datos demuestran que **a veces nos
> equivocamos**. AcciGuard Burgos resuelve esa pregunta: **dónde intervenir
> primero.**»

*(Pausa breve tras «¿Por dónde empezamos?»: es el momento de que el
interesado se haga la pregunta él también.)*

---

## 0:20 – 1:15 · Contexto (25 %)

**Diapositiva:** el problema.

> «La provincia tiene más de **seiscientos tramos** evaluados y recursos limitados:
> no se puede intervenir en todos a la vez. Hoy la priorización se construye con
> hojas de cálculo, experiencia de las cuadrillas y reuniones que se alargan.
> Cada decisión es difícil de defender delante de un presupuesto.»

**Diapositiva:** la solución en una frase.

> «AcciGuard toma los accidentes de los últimos tres años, los traduce en un
> **mapa de riesgo tramo a tramo** y entrega una **lista ordenada** por dónde
> conviene empezar. Nada más abrirlo en el navegador.»

**Diapositiva:** para quién y qué gana.

> «Lo usa quien decide y quien ejecuta: el **Centro de Control de Burgos**, la
> **Diputación** y los equipos de **mantenimiento de vía**. Tres beneficios
> concretos: decisiones **objetivas y defendibles** ante el presupuesto; una
> revisión que pasa de **horas a minutos**; y **sin instalar nada**, se abre en
> el navegador de cualquier ordenador.»

---

## 1:15 – 4:15 · Demostración (60 %; con el cierre suma el 75 %)

> *Indicación técnica (no se dice): aquí cambias a compartir pantalla con la app en
> vivo. Las diapositivas del PPT con capturas sirven de apoyo si algo falla.*

### Escena 1 — El panel · 1:15 – 2:00 (45 s)

**En pantalla:** panel principal con las tarjetas KPI y el panel lateral de filtros.

> «Esta es la pantalla de entrada. En un solo vistazo: **622 tramos** vigilados
> —los mismos del principio—, **7.660 accidentes** en tres años, **42 personas
> fallecidas** y **212 tramos en rojo**, el 34 % de la red. Y lo mejor: si aquí a
> la izquierda filtro por tipo de vía o por titularidad —por ejemplo, solo
> carreteras estatales—, **todas las cifras se recalculan al instante**. Nunca
> más buscar en un Excel.»

*(Acción: quitar un filtro de "Titularidad" y dejar que las tarjetas cambien.)*

### Escena 2 — El mapa · 2:00 – 2:45 (45 s)

**En pantalla:** sección «Mapa real de la red».

> «El mapa es la parte que más gusta. Cada punto es un tramo **en su sitio
> exacto**, sobre el trazado real de la carretera: **rojo** donde hay que
> intervenir, **ámbar** donde conviene vigilar, **verde** donde no hay señales.
> Elige una carretera concreta —mira, la N-234— y el mapa se queda solo con ella.
> En cinco segundos ves el estado de una vía completa.»

*(Acción: elegir "N-234" en el desplegable «Carretera del mapa real».)*

### Escena 3 — El ranking · 2:45 – 3:30 (45 s)

**En pantalla:** sección «Ranking de tramos críticos».

> «Y esta es la lista de la que sale el plan de actuación: **los tramos más
> críticos, ordenados**, con su carretera, su tipo de vía y cuántos accidentes
> acumulan. El primero de la lista, el N-234 kilómetro 460 a 470, concentra 123
> accidentes en tres años. Si mañana hay que justificar una partida, **esta
> tabla es el argumento**. Y se descarga en un clic.»

*(Acción: señalar la primera fila y el botón de descarga.)*

### Escena 4 — El simulador · 3:30 – 4:15 (45 s)

**En pantalla:** sección «Mapa esquemático de la red» con el evaluador.

> «Por último, el que más diferencia al producto: **puedes simular antes de
> invertir**. Eliges un tramo, mueves sus indicadores —por ejemplo, qué
> pasaría si aumentan los accidentes nocturnos— y pulsas *Evaluar
> vulnerabilidad*: el tramo cambia de clase al momento. Es la herramienta para
> responder la pregunta *¿merece la pena este tramo?* **antes** de gastar un
> euro.»

*(Acción: subir «Proporción nocturna» y pulsar «Evaluar vulnerabilidad»,
señalando el cambio de clase.)*

---

## 4:15 – 5:00 · Limitaciones, mejoras y próximos pasos

**Diapositiva:** limitaciones (se dice en voz alta, con confianza).

> «Siendo honestos: trabajamos con datos oficiales de la DGT de **2023 a 2025**
> y sobre la provincia de **Burgos**. Es un **apoyo a la decisión**, no sustituye
> el criterio del Centro de Control —por eso lo dice la propia pantalla desde el
> primer segundo.»

**Diapositiva:** mejoras futuras.

> «El siguiente salto está previsto: **meteorología y tráfico en vivo** para
> explicar el porqué de cada tramo, **previsión de los próximos meses** y
> **alertas automáticas** cuando un tramo empeora.»

**Diapositiva:** próximos pasos.

> «Próximos pasos, en tres puntos: **piloto de un trimestre** con un equipo
> real, **formación de media hora** para el Centro de Control e **integración**
> con el sistema de la Diputación.»

**Diapositiva:** cierre.

> «La pregunta no es si los datos ya los tenéis. La pregunta es **por dónde
> empezáis mañana**. ¿Probamos con una carretera vuestra?»

---

## Checklist antes de grabar

- [ ] App levantada y con la API en verde (`docker compose ps`, servicio `api` healthy).
- [ ] Filtros del panel en estado por defecto (toda la red seleccionada).
- [ ] Capturas de respaldo en `docs/presentacion/img/` por si la app falla en directo.
- [ ] Ningún dato personal ni credencial en pantalla (la app solo muestra agregados).
- [ ] Cronómetro a la vista: contexto termina a **1:15**, demo a **4:15**.
