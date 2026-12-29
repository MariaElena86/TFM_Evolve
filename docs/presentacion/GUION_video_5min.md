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
> **Cómo leer este guion:** lo único que se pronuncia está entre «...»: es la
> **locución**, léela en voz alta tal cual, con naturalidad, como si se lo
> contaras a alguien delante de ti. Lo marcado **En pantalla:** es lo que haces
> mientras hablas (clic, espera, cambio de diapositiva). Los títulos y las marcas
> de tiempo son tuyos, no se dicen.

| Bloque | Tiempo | % |
| :--- | :--- | :--- |
| Gancho + contexto (problema, solución, quién lo usa, beneficio) | 0:00 – 1:15 | 25 % |
| Demostración en la app (4 escenas) | 1:15 – 4:15 | 60 % |
| Limitaciones, mejoras, próximos pasos y cierre | 4:15 – 5:00 | 15 % |

*Demostración + cierre = 75 % del tiempo, tal como pide el enunciado.*

**Material (tuyo, no se menciona en el vídeo):** app levantada (`docker compose up app`) y
`docs/presentacion/AcciGuard_Burgos_presentacion.pptx` para las diapositivas de apertura
y cierre. Capturas de respaldo en `docs/presentacion/img/`.

---

## 0:00 – 0:20 · Gancho (portada)

**En pantalla:** PPT en pantalla completa, diapositiva 1.

> «¿Por dónde empezáis si solo podéis intervenir en unos pocos de los **622
> tramos de carretera de Burgos**? La respuesta de siempre es *“por donde hay
> más accidentes”*… y a veces nos equivocamos. Os enseño **AcciGuard Burgos**:
> la aplicación que resuelve esa pregunta con datos.»

*(Pausa breve tras «y a veces nos equivocamos»: deja que se lo pregunte.)*

---

## 0:20 – 1:15 · Contexto (25 %)

### Diapositiva: el problema · *0:20 – 0:45*

> «Y ojo, que la decisión no es fácil. Ahora mismo se sigue decidiendo con
> **hojas de cálculo**, con la memoria de las cuadrillas y en reuniones que se
> alargan. Y llega el momento de defender una partida en el presupuesto… y
> faltan argumentos: **¿por qué este tramo y no el de al lado?**»

### Diapositiva: la solución · *0:45 – 1:00*

> «Por eso construimos **AcciGuard Burgos**. Coge los accidentes de los últimos
> tres años, los convierte en un **mapa de riesgo de cada tramo** y os devuelve
> la **lista ordenada por dónde empezar**.»

### Diapositiva: para quién y qué gana · *1:00 – 1:15*

> «¿Y quién lo usa? Quien decide y quien ejecuta: **Centro de Control**,
> **Diputación** y **mantenimiento de vía**. ¿Qué gana cada uno? Un criterio
> objetivo que se puede defender, decidir en **minutos lo que antes costaba
> horas**… y todo **sin instalar nada**.»

---

## 1:15 – 4:15 · Demostración (60 %; con el cierre suma el 75 %)

> *En pantalla (no se dice): aquí cambias a compartir la aplicación en vivo. El PPT
> con capturas sirve de respaldo si algo falla.*

### Escena 1 — El panel · *1:15 – 2:00*

**En pantalla:** panel principal. Di el primer párrafo y, en «…dejo en el panel solo
las carreteras estatales», deja **solo «Estatal»** en *Titularidad* y espera a que se
redibujen las tarjetas.

> «Vamos a verlo en marcha. Esta es la pantalla de entrada y en un solo vistazo
> tenéis todo: los **622 tramos** —los mismos del principio—, **7.660
> accidentes** en tres años, **42 personas fallecidas** y **212 tramos en rojo**:
> el 34 % de la red. Y ahora fijaos: si dejo en el panel solo las carreteras
> estatales… **mirad cómo se recalcula todo al instante**. Se acabó buscar en un
> Excel.»

### Escena 2 — El mapa · *2:00 – 2:45*

**En pantalla:** sección del mapa. En «Os enseño: elijo la N-234», elige **N-234** en
*Carretera del mapa real* y deja que se centre.

> «Ahora, la parte más visual: el mapa. Cada punto es un tramo **en su sitio
> exacto**, sobre el trazado real de la carretera: **rojo** donde hay que
> intervenir, **ámbar** donde conviene vigilar, **verde** donde todo está en
> orden. Os enseño: elijo la N-234 y el mapa se queda solo con ella. En cinco
> segundos veis el estado de una vía entera.»

### Escena 3 — El ranking · *2:45 – 3:30*

**En pantalla:** sección del ranking. Señala con el ratón la primera fila y, al final,
el botón de descarga.

> «Y esta es la lista de la que sale el plan: **los tramos más críticos,
> ordenados**, con su carretera y con los accidentes de cada uno. Mirad el
> primero: N-234, kilómetro 460 a 470… **123 accidentes** en tres años. Si hay
> que justificar una partida presupuestaria, **esta es la respuesta**. Y se
> descarga en un clic.»

### Escena 4 — El simulador · *3:30 – 4:15*

**En pantalla:** evaluador. Sube *Proporción nocturna* al pulsar «subís la proporción»
y pulsa **Evaluar vulnerabilidad** al decir «pulsáis»; señala el cambio de clase.

> «Y ahora, **la función que más nos diferencia**: el simulador. Elegís un tramo,
> subís la proporción de accidentes nocturnos y pulsáis *Evaluar vulnerabilidad*…
> y fijaos: **el tramo cambia de clase al momento**. Así se responde *¿merece la
> pena este tramo?* **antes de gastar un solo euro**.»

---

## 4:15 – 5:00 · Limitaciones, mejoras y próximos pasos

### Diapositiva: limitaciones · *4:15 – 4:30*

> «Antes de acabar, siendo honestos: los datos son **oficiales, de la DGT**, y van
> de **2023 a 2025**; el ámbito es la provincia de **Burgos**. Y ojo: esto es un
> **apoyo a la decisión**, no sustituye el criterio del Centro de Control.»

### Diapositiva: mejoras futuras · *4:30 – 4:42*

> «Lo que viene: **meteorología y tráfico en vivo**, **previsión de los próximos
> meses**… y **alertas automáticas** cuando un tramo empeora.»

### Diapositiva: próximos pasos · *4:42 – 4:52*

> «Y los próximos pasos, en tres puntos: un **piloto de un trimestre**, **media
> hora de formación**… e **integración** con el sistema de la Diputación.»

### Diapositiva: cierre · *4:52 – 5:00*

> «Así que la pregunta no es si ya tenéis los datos: es **por dónde empezáis
> mañana**. ¿Probamos con una carretera vuestra?»

*(Mira a la cámara en la última frase y deja2 s de silencio antes de cortar.)*

---

## Checklist antes de grabar

- [ ] App levantada y con la API en verde (`docker compose ps`, servicio `api` healthy).
- [ ] Filtros del panel en estado por defecto (toda la red seleccionada).
- [ ] Capturas de respaldo en `docs/presentacion/img/` por si la app falla en directo.
- [ ] Ningún dato personal ni credencial en pantalla (la app solo muestra agregados).
- [ ] Cronómetro a la vista: contexto termina a **1:15**, demo a **4:15**.
- [ ] Locución leída en voz alta al menos una vez antes de grabar (mide el tiempo real).
