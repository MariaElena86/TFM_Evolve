# Guía para grabar el vídeo (5 minutos)

Guía operativa de grabación. El qué decir está en [`GUION_video_5min.md`](GUION_video_5min.md);
esta guía es el **cómo grabarlo**. Orden recomendado: **4 tomas separadas** (no grabar
todo seguido) y luego unir. Es más fácil repetir una escena fallida que rehacer cinco minutos.

| Toma | Contenido | Duración |
| :--- | :--- | :--- |
| T1 | Contexto (PPT: portada, problema, solución, para quién) | 1:15 |
| T2 | Demo escenas 1 y 2 (panel + mapa) | 1:30 |
| T3 | Demo escenas 3 y 4 (ranking + simulador) | 1:30 |
| T4 | Cierre (PPT: limitaciones, mejoras, próximos pasos, cierre) | 0:45 |
| | **Total** | **5:00** |

---

## 1 · Preparación (15 minutos antes)

### Entorno

```powershell
docker compose up -d
docker compose ps        # api y app deben figurar "healthy"
```

- Abrir **`http://localhost:8501`** en Chrome/Edge, ventana **maximizada** (16:9).
- Recargar con `Ctrl+Shift+R` para que arranque de cero y con los **filtros por defecto**
  (toda la red: 622 tramos, 7.660 accidentes, 42 víctimas, 212 en rojo).
- Comprobar que la app está en **tema claro** (Windows: Ajustes → Personalización →
  Tema → Claro) y que no hay barra de favoritos/descargas visible.
- **No** mostrar: terminal, código, csv, credenciales, ni la pestaña del repositorio.

### Sonido y pantalla

- Micrófono probado: grabar 10 s, escuchar el resultado (que no haya eco ni ruido de ventilador).
- Silenciar notificaciones (Windows → No molestar) y cerrar chats/correo.
- Cronómetro a la vista (el del móvil sirve) para respetar **1:15** y **4:15**.
- Ratonero: puntero visible, sin clics fantasma. Si usas zoom de pantalla, que sea suave.

### Herramienta de grabación (opciones)

| Opción | Para qué sirve | Nota |
| :--- | :--- | :--- |
| **OBS Studio** (recomendado) | Pantalla + webcam en esquina, grabar por tomas | Escena «PPT» y escena «App» preconfiguradas |
| Xbox/Game Bar (`Win+G`) | Grabar una ventana concreta | Mínimo, sin webcam |
| PowerPoint → Exportar vídeo | Solo si el vídeo fuera de diapositivas | Aquí hace falta la app en vivo |

Configuración de salida: **MP4, 1920×1080, 30 fps, audio AAC 128–192 kbps**.

---

## 2 · Grabación toma a toma

### T1 · Contexto — 0:00 a 1:15 (PPT)

1. Poner la diapositiva **1 (portada)** en pantalla completa (`F5`).
2. Decir el gancho (guion 0:00–0:20).
3. Avanzar a **2 (el problema)**, **3 (la solución)** y **4 (para quién)**.
4. Al terminar «sin instalar nada…» → **corte**. No pasa nada si te sobran 5 s.

### T2 · Escenas 1 y 2 — 1:15 a 2:45 (app en vivo)

1. Cambiar a la ventana de la app (`Alt+Tab`) y **decir en voz alta** «esta es la pantalla
   de entrada» antes de tocar nada.
2. **Escena 1 (45 s):** señalar con el ratón las tarjetas (622 → 7.660 → 42 → 212) y luego
   *bajar un filtro de «Titularidad»* (p. ej. quitar «Municipal») para que las cifras cambien
   delante de la cámara. **Esperar a que se redibujen** (~1 s) antes de seguir hablando.
3. **Escena 2 (45 s):** bajar al mapa, elegir en «Carretera del mapa real»
   **«N-234»** y dejar que se centre. Explicar rojo/ámbar/verde mientras el puntero recorre
   los puntos.
4. Corte limpio (no grabar el desplazamiento largo hasta el ranking).

### T3 · Escenas 3 y 4 — 2:45 a 4:15 (app en vivo)

1. **Escena 3 (45 s):** sección «Ranking de tramos críticos». Señalar la primera fila
   (N-234 · km 460-470) y el botón de descarga. **No** entrar en el desplegable de columnas.
2. **Escena 4 (45 s):** sección «Mapa esquemático de la red». Con el tramo ya seleccionado:
   - subir el slider **«Proporción nocturna»** de ~0,63 a ~0,90,
   - pulsar **«Evaluar vulnerabilidad»**,
   - **señalar con el ratón el cambio de clase** antes de continuar (ese es el momento).
3. Corte. Si la API tarda, repetir la escena entera (son45 s).

### T4 · Cierre — 4:15 a 5:00 (PPT)

1. Volver al PPT: **9 (limitaciones)**, **10 (mejoras)**, **11 (próximos pasos)**,
   **12 (cierre)**.
2. Decir la última frase mirando a la cámara, no a la pantalla.
3. Dejar **2 s de silencio** al final para poder cortar.

---

## 3 · Edición (30–40 minutos)

- [ ] Unir las4 tomas en el orden T1–T4; recortar los silencios largos y los tartamudeos.
- [ ] Añadir **transición de corte** (sin efectos llamativos) entre contexto y demo.
- [ ] Zoom de edición (2×) solo en dos momentos: el filtro que cambia las cifras (escena 1)
      y el slider + «Evaluar vulnerabilidad» (escena 4).
- [ ] **Subtítulos** en las frases clave (los KPIs, «rojo/ámbar/verde», «cambia de clase»).
- [ ] Normalizar el audio a **-14 LUFS** y comprobar que no satura.
- [ ] Añadir logo/URL en una esquina durante los últimos 20 s.
- [ ] Duración final: **4:55–5:05**. Si pasa de5:05, recortar la escena 1 (es la más
      redundante con la diapositiva 4).

---

## 4 · Comprobación antes de publicar

- [ ] Se entiende **sin sonido** solo con la imagen y los subtítulos.
- [ ] Ningún dato personal, credencial ni ventana privada en pantalla.
- [ ] Las cifras de la voz coinciden con las de pantalla
      (622 · 7.660 · 42 · 212 · 123 accidentes del N-234).
- [ ] Termina con limitaciones, mejoras y próximos pasos (como exige el enunciado).
- [ ] Exportado en **1080p MP4** y reproducido una vez de principio a fin.

## Respaldo

Si la app falla durante la grabación, las capturas de `img/` (panel, mapa, ranking,
evaluador) están en el PPT: se pueden montar en edición en lugar de la app en vivo.
