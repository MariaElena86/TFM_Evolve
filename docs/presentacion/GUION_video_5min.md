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

> «**622 tramos vigilados. 7.660 accidentes en tres años.** Y recursos para
> actuar solo en unos pocos. **¿Por dónde empezamos?** Por donde más accidentes
> hay, diríamos… hasta que los datos demuestran que **a veces nos equivocamos**.
> AcciGuard Burgos resuelve esa pregunta: **dónde intervenir primero.**»

*(Pausa breve tras «¿Por dónde empezamos?»: es el momento de que el
interesado se haga la pregunta él también.)*

---

## 0:20 – 1:15 · Contexto (25 %)

**Diapositiva:** el problema · *0:20 – 0:45*

> «Y aun así la decisión no es fácil: se sigue decidiendo con **hojas de cálculo**,
> la memoria de las cuadrillas y reuniones que se alargan. Y cuando hay que
> defender una partida, faltan argumentos: **¿por qué este tramo y no el de
> al lado?**»

**Diapositiva:** la solución en una frase · *0:45 – 1:00*

> «AcciGuard Burgos hace ese trabajo solo: toma tres años de accidentes, los
> convierte en un **mapa de riesgo tramo a tramo** y te entrega la **lista
> ordenada por dónde empezar**.»

**Diapositiva:** para quién y qué gana · *1:00 – 1:15*

> «Lo usan quien decide y quien ejecuta: **Centro de Control**, **Diputación** y
> **mantenimiento de vía**. **Qué gana cada uno:** un criterio objetivo que se
> puede defender, decidir en **minutos en lugar de horas** y **sin instalar
> nada**.»

---

## 1:15 – 4:15 · Demostración (60 %; con el cierre suma el 75 %)

> *Indicación técnica (no se dice): aquí cambias a compartir pantalla con la app en
> vivo. Las diapositivas del PPT con capturas sirven de apoyo si algo falla.*

### Escena 1 — El panel · 1:15 – 2:00 (45 s)

**En pantalla:** panel principal con las tarjetas KPI y el panel lateral de filtros.

> «Esta es la pantalla de entrada. En un solo vistazo: **622 tramos** vigilados
> —los mismos del principio—, **7.660 accidentes** en tres años, **42 personas
> fallecidas** y **212 tramos en rojo**: el 34 % de la red. Y lo mejor: si dejo
> **solo las carreteras estatales** en el panel de la izquierda, todas las cifras
> se recalculan al instante. **Nunca más buscar en un Excel.**»

*(Acción: en «Titularidad» dejar solo «Estatal» y esperar a que se redibujen las
tarjetas antes de seguir.)*

### Escena 2 — El mapa · 2:00 – 2:45 (45 s)

**En pantalla:** sección «Mapa real de la red».

> «Esta es la parte más visual. Cada punto es un tramo **en su sitio exacto**,
> sobre el trazado real de la carretera: **rojo** donde hay que intervenir,
> **ámbar** donde conviene vigilar, **verde** donde todo está en orden. Mira,
> elijo la N-234 y el mapa se queda solo con ella: en cinco segundos ves el
> estado de una vía entera.»

*(Acción: elegir "N-234" en el desplegable «Carretera del mapa real».)*

### Escena 3 — El ranking · 2:45 – 3:30 (45 s)

**En pantalla:** sección «Ranking de tramos críticos».

> «Y esta es la lista de la que sale el plan: **los tramos más críticos,
> ordenados**, con su carretera y cuántos accidentes acumulan. El primero, el
> N-234 kilómetro 460 a 470, concentra **123 accidentes** en tres años. Si hay
> que justificar una partida presupuestaria, **esta es la respuesta**. Y se
> descarga en un clic.»

*(Acción: señalar la primera fila y el botón de descarga.)*

### Escena 4 — El simulador · 3:30 – 4:15 (45 s)

**En pantalla:** sección «Mapa esquemático de la red» con el evaluador.

> «Por último, **la función que más nos diferencia**: el **simulador**. Eliges
> un tramo, subes la proporción de accidentes nocturnos y pulsas *Evaluar
> vulnerabilidad*: el tramo **cambia de clase al momento**. La pregunta
> *¿merece la pena este tramo?* se responde **antes de gastar un solo euro**.»

*(Acción: subir «Proporción nocturna» y pulsar «Evaluar vulnerabilidad»,
señalando el cambio de clase.)*

---

## 4:15 – 5:00 · Limitaciones, mejoras y próximos pasos

**Diapositiva:** limitaciones · *4:15 – 4:30*

> «Siendo honestos: datos **oficiales de la DGT**, de **2023 a 2025**, y ámbito,
> la provincia de **Burgos**. Y ojo: es un **apoyo a la decisión**, no sustituye
> el criterio del Centro de Control.»

**Diapositiva:** mejoras futuras · *4:30 – 4:42*

> «Lo que viene: **meteorología y tráfico en vivo**, **previsión de los próximos
> meses** y **alertas automáticas** cuando un tramo empeora.»

**Diapositiva:** próximos pasos · *4:42 – 4:52*

> «Próximos pasos en tres puntos: un **piloto de un trimestre**, **media hora de
> formación** e **integración** con el sistema de la Diputación.»

**Diapositiva:** cierre · *4:52 – 5:00*

> «La pregunta no es si ya tenéis los datos. Es **por dónde empezáis mañana**.
> ¿Probamos con una carretera vuestra?»

*(Mira a la cámara en la última frase y deja2 s de silencio antes de cortar.)*

---

## Checklist antes de grabar

- [ ] App levantada y con la API en verde (`docker compose ps`, servicio `api` healthy).
- [ ] Filtros del panel en estado por defecto (toda la red seleccionada).
- [ ] Capturas de respaldo en `docs/presentacion/img/` por si la app falla en directo.
- [ ] Ningún dato personal ni credencial en pantalla (la app solo muestra agregados).
- [ ] Cronómetro a la vista: contexto termina a **1:15**, demo a **4:15**.
