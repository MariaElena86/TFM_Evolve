"""Genera la presentación de ventas de AcciGuard Burgos (16:9,12 diapositivas).

Salida: `docs/presentacion/AcciGuard_Burgos_presentacion.pptx`
Uso:    python docs/presentacion/genera_pptx.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent
IMG = BASE / "img"
SALIDA = BASE / "AcciGuard_Burgos_presentacion.pptx"

# Paleta
NAVY = RGBColor(14, 42, 71)
BLUE = RGBColor(37, 99, 235)
RED = RGBColor(220, 38, 38)
AMBER = RGBColor(245, 158, 11)
GREEN = RGBColor(22, 163, 74)
GRAY = RGBColor(71, 85, 105)
LIGHT = RGBColor(248, 250, 252)
WHITE = RGBColor(255, 255, 255)
FONT = "Segoe UI"

ANCHO, ALTO = Inches(13.333), Inches(7.5)


def nueva(prs: Presentation, fondo=LIGHT):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, ANCHO, ALTO, fondo)
    return slide


def rect(slide, x, y, w, h, color):
    forma = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    forma.fill.solid()
    forma.fill.fore_color.rgb = color
    forma.line.fill.background()
    forma.shadow.inherit = False
    return forma


def texto(slide, x, y, w, h, lineas, size=18, color=GRAY, bold=False,
          align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15):
    """lineas: str o lista de (txt, size, color, bold)."""
    caja = slide.shapes.add_textbox(x, y, w, h)
    tf = caja.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    if isinstance(lineas, str):
        lineas = [(lineas, size, color, bold)]
    for i, item in enumerate(lineas):
        txt, sz, col, bd = (item + (None,) * 4)[:4]
        sz = sz or size
        col = col if col is not None else color
        bd = bold if bd is None else bd
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(6)
        run = p.add_run()
        run.text = txt
        run.font.size = Pt(sz)
        run.font.bold = bd
        run.font.name = FONT
        run.font.color.rgb = col
    return caja


def titulo(slide, principal, subtitulo=None, claro=False):
    color = WHITE if claro else NAVY
    rect(slide, Inches(0.55), Inches(0.5), Inches(0.14), Inches(0.62), BLUE)
    texto(slide, Inches(0.85), Inches(0.42), Inches(11.9), Inches(0.8),
          principal, size=30, color=color, bold=True)
    if subtitulo:
        texto(slide, Inches(0.87), Inches(1.12), Inches(11.9), Inches(0.5),
              subtitulo, size=15, color=RGBColor(148, 163, 184) if claro else GRAY)


def pie(slide, n):
    texto(slide, Inches(0.55), Inches(7.02), Inches(9), Inches(0.35),
          "AcciGuard Burgos · demo de producto", size=10,
          color=RGBColor(148, 163, 184))
    texto(slide, Inches(12.4), Inches(7.02), Inches(0.5), Inches(0.35),
          str(n), size=10, color=RGBColor(148, 163, 184), align=PP_ALIGN.RIGHT)


def notas(slide, texto_notas):
    """Escribe en el recuadro 'Click to add notes' (notas del orador)."""
    slide.notes_slide.notes_text_frame.text = texto_notas


def foto(slide, nombre, x, y, max_w, max_h, borde=True):
    """Coloca la imagen conservando su proporción, centrada en la caja."""
    ruta = IMG / nombre
    w, h = Image.open(ruta).size
    escala = min(max_w / w, max_h / h)
    pw, ph = int(w * escala), int(h * escala)
    px = x + int((max_w - pw) / 2)
    py = y + int((max_h - ph) / 2)
    if borde:
        marco = rect(slide, px - Inches(0.04), py - Inches(0.04),
                     pw + Inches(0.08), ph + Inches(0.08), WHITE)
        marco.line.color.rgb = RGBColor(226, 232, 240)
        marco.line.width = Pt(1)
    slide.shapes.add_picture(str(ruta), px, py, width=pw, height=ph)


def vinetas(slide, x, y, w, items, size=17, color=GRAY):
    lineas = [(f"•  {item}", size, color, False) for item in items]
    return texto(slide, x, y, w, Inches(0.5 * len(items) + 1), lineas, spacing=1.25)


def construir() -> Path:
    prs = Presentation()
    prs.slide_width, prs.slide_height = ANCHO, ALTO

    # 1 · Portada
    s = nueva(prs, NAVY)
    rect(s, 0, Inches(6.6), ANCHO, Inches(0.9), BLUE)
    texto(s, Inches(1), Inches(2.3), Inches(11.3), Inches(1.4),
          "AcciGuard Burgos", size=54, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    texto(s, Inches(1.5), Inches(3.6), Inches(10.3), Inches(1),
          "Priorizar dónde intervenir en la red de carreteras de la provincia",
          size=24, color=RGBColor(147, 197, 253), align=PP_ALIGN.CENTER)
    texto(s, Inches(1), Inches(6.75), Inches(11.3), Inches(0.5),
          "Demo de producto · 5 minutos", size=14, color=WHITE,
          align=PP_ALIGN.CENTER)
    notas(s, "0:00-0:20 · GANCHO\n"
             "«¿Por dónde empezáis si solo podéis intervenir en unos pocos de los "
             "622 tramos de carretera de Burgos? La respuesta de siempre es "
             "'por donde hay más accidentes'… y a veces nos equivocamos. Os enseño "
             "AcciGuard Burgos: la aplicación que resuelve esa pregunta con datos.»\n"
             "(Pausa breve tras 'y a veces nos equivocamos': deja que se lo pregunte.)")

    # 2 · El problema
    s = nueva(prs)
    titulo(s, "El problema", "Mucha carretera, recursos limitados y pocas horas para decidir")
    texto(s, Inches(0.9), Inches(2.1), Inches(4.2), Inches(2.2),
          [("622", 72, BLUE, True),
           ("tramos de carretera evaluados en la provincia", 16, GRAY, False)],
          align=PP_ALIGN.CENTER)
    vinetas(s, Inches(5.5), Inches(2.4), Inches(7.2), [
        "No se puede intervenir en todos a la vez.",
        "Hoy se decide con hojas de cálculo y reuniones que se alargan.",
        "Y cada decisión es difícil de defender ante un presupuesto.",
    ], size=19)
    pie(s, 2)
    notas(s, "0:20-0:45 · EL PROBLEMA\n"
             "«Y ojo, que la decisión no es fácil. Ahora mismo se sigue decidiendo "
             "con hojas de cálculo, con la memoria de las cuadrillas y en reuniones "
             "que se alargan. Y llega el momento de defender una partida en el "
             "presupuesto… y faltan argumentos: ¿por qué este tramo y no el de al lado?»")

    # 3 · La solución
    s = nueva(prs)
    titulo(s, "La solución en una frase")
    cajas = [
        ("Tres años de accidentes", "lo que ya ha pasado en la red", BLUE),
        ("Mapa de riesgo por tramo", "cada tramo, en su sitio y con su color", NAVY),
        ("Lista ordenada por criticidad", "por dónde conviene empezar", GREEN),
    ]
    for i, (t1, t2, col) in enumerate(cajas):
        x = Inches(0.7 + i * 4.25)
        caja = rect(s, x, Inches(2.9), Inches(3.7), Inches(2.4), WHITE)
        caja.line.color.rgb = RGBColor(226, 232, 240)
        caja.line.width = Pt(1.25)
        rect(s, x, Inches(2.9), Inches(3.7), Inches(0.16), col)
        texto(s, x + Inches(0.25), Inches(3.4), Inches(3.2), Inches(1.6),
              [(t1, 20, NAVY, True), (t2, 15, GRAY, False)], align=PP_ALIGN.CENTER)
        if i < 2:
            texto(s, x + Inches(3.75), Inches(3.7), Inches(0.5), Inches(0.8),
                  "→", size=34, color=RGBColor(148, 163, 184), align=PP_ALIGN.CENTER)
    pie(s, 3)
    notas(s, "0:45-1:00 · LA SOLUCIÓN\n"
             "«Por eso construimos AcciGuard Burgos. Coge los accidentes de los "
             "últimos tres años, los convierte en un mapa de riesgo de cada tramo y "
             "os devuelve la lista ordenada por dónde empezar.»")

    # 4 · Para quién y qué gana
    s = nueva(prs)
    titulo(s, "Para quién es y qué gana", "Un producto para quien decide y para quien ejecuta")
    bloques = [
        ("QUIÉN LO USA", NAVY, [
            "Centro de Control de Burgos",
            "Diputación Provincial",
            "Equipos de mantenimiento de vía",
        ]),
        ("QUÉ GANA", BLUE, [
            "Decisiones objetivas y defendibles ante el presupuesto",
            "Una revisión que pasa de horas a minutos",
            "Sin instalar nada: se abre en el navegador",
        ]),
    ]
    for i, (cab, col, items) in enumerate(bloques):
        x = Inches(0.7 + i * 6.3)
        caja = rect(s, x, Inches(2.2), Inches(5.8), Inches(3.6), WHITE)
        caja.line.color.rgb = RGBColor(226, 232, 240)
        caja.line.width = Pt(1.25)
        rect(s, x, Inches(2.2), Inches(5.8), Inches(0.55), col)
        texto(s, x + Inches(0.3), Inches(2.26), Inches(5.2), Inches(0.5),
              cab, size=15, color=WHITE, bold=True)
        vinetas(s, x + Inches(0.35), Inches(3.1), Inches(5.1), items, size=17)
    pie(s, 4)
    notas(s, "1:00-1:15 · PARA QUIÉN Y QUÉ GANA\n"
             "«¿Y quién lo usa? Quien decide y quien ejecuta: Centro de Control, "
             "Diputación y mantenimiento de vía. ¿Qué gana cada uno? Un criterio "
             "objetivo que se puede defender, decidir en minutos lo que antes costaba "
             "horas… y todo sin instalar nada.»\n"
             "(Fin del contexto: a 1:15 cambias a compartir la aplicación en vivo.)")

    # 5-8 · Demostración
    demo = [
        ("01_panel_kpi.png", "Demo 1 · El panel",
         "Todo el estado de la red en una pantalla",
         ["622 tramos, 7.660 accidentes y 42 víctimas en tres años.",
          "212 tramos en rojo: el 34 % de la red necesita atención.",
          "Filtros por tipo de vía y titularidad: las cifras se recalculan al instante."]),
        ("02_mapa_real.png", "Demo 2 · El mapa",
         "El riesgo, en el sitio exacto de la carretera",
         ["Cada punto es un tramo sobre el trazado real de la vía.",
          "Rojo: intervenir · Ámbar: vigilar · Verde: sin señales.",
          "Eliges una carretera y el mapa se queda solo con ella."]),
        ("03_ranking.png", "Demo 3 · El ranking",
         "La lista de la que sale el plan de actuación",
         ["Los tramos más críticos, ordenados, con su detalle.",
          "El primero acumula 123 accidentes en tres años.",
          "Argumento listo para el presupuesto y descargable en un clic."]),
        ("04_evaluador.png", "Demo 4 · El simulador",
         "Simular antes de invertir",
         ["Eliges un tramo y mueves sus indicadores.",
          "Pulsas «Evaluar vulnerabilidad» y el tramo cambia de clase al momento.",
          "Responde a «¿merece la pena?» antes de gastar un euro."]),
    ]
    notas_demo = [
        # 5 · Panel (1:15-2:00)
        "1:15-2:00 · ESCENA 1: EL PANEL (en vivo, no en esta diapositiva)\n"
        "«Vamos a verlo en marcha. Esta es la pantalla de entrada y en un solo "
        "vistazo tenéis todo: los 622 tramos —los mismos del principio—, 7.660 "
        "accidentes en tres años, 42 personas fallecidas y 212 tramos en rojo: el "
        "34 % de la red. Y ahora fijaos: si dejo en el panel solo las carreteras "
        "estatales… mirad cómo se recalcula todo al instante. Se acabó buscar en un "
        "Excel.»\n"
        "(Acción: dejar solo «Estatal» en Titularidad y esperar a que se redibujen "
        "las tarjetas antes de seguir.)",
        # 6 · Mapa (2:00-2:45)
        "2:00-2:45 · ESCENA 2: EL MAPA (en vivo, no en esta diapositiva)\n"
        "«Ahora, la parte más visual: el mapa. Cada punto es un tramo en su sitio "
        "exacto, sobre el trazado real de la carretera: rojo donde hay que "
        "intervenir, ámbar donde conviene vigilar, verde donde todo está en orden. "
        "Os enseño: elijo la N-234 y el mapa se queda solo con ella. En cinco "
        "segundos veis el estado de una vía entera.»\n"
        "(Acción: elegir «N-234» en Carretera del mapa real y dejar que se centre.)",
        # 7 · Ranking (2:45-3:30)
        "2:45-3:30 · ESCENA 3: EL RANKING (en vivo, no en esta diapositiva)\n"
        "«Y esta es la lista de la que sale el plan: los tramos más críticos, "
        "ordenados, con su carretera y con los accidentes de cada uno. Mirad el "
        "primero: N-234, kilómetro 460 a 470… 123 accidentes en tres años. Si hay "
        "que justificar una partida presupuestaria, esta es la respuesta. Y se "
        "descarga en un clic.»\n"
        "(Acción: señalar la primera fila con el ratón y, al final, el botón de "
        "descarga. No abrir el desplegable de columnas.)",
        # 8 · Simulador (3:30-4:15)
        "3:30-4:15 · ESCENA 4: EL SIMULADOR (en vivo, no en esta diapositiva)\n"
        "«Y ahora, la función que más nos diferencia: el simulador. Elegís un "
        "tramo, subís la proporción de accidentes nocturnos y pulsáis Evaluar "
        "vulnerabilidad… y fijaos: el tramo cambia de clase al momento. Así se "
        "responde ¿merece la pena este tramo? antes de gastar un solo euro.»\n"
        "(Acción: subir «Proporción nocturna» y pulsar «Evaluar vulnerabilidad»; "
        "señalar el cambio de clase antes de continuar. Si la API tarda, repetir "
        "la escena entera.)",
    ]
    for i, (img, t, sub, items) in enumerate(demo, start=5):
        s = nueva(prs)
        titulo(s, t, sub)
        if img.startswith("01"):
            vinetas(s, Inches(0.9), Inches(1.9), Inches(11.5), items, size=16)
            foto(s, img, Inches(0.7), Inches(3.5), Inches(11.9), Inches(3.3))
        else:
            alto_caja = Inches(4.9)
            vinetas(s, Inches(0.9), Inches(2.3), Inches(5.0), items, size=17)
            foto(s, img, Inches(6.3), Inches(1.9), Inches(6.5), alto_caja)
        pie(s, i)
        notas(s, notas_demo[i - 5])

    # 9 · Limitaciones
    s = nueva(prs)
    titulo(s, "Lo que hoy no hace (y lo decimos claro)", "Honestidad como parte del producto")
    vinetas(s, Inches(1.1), Inches(2.4), Inches(11), [
        "Trabaja con datos oficiales de la DGT de 2023 a 2025.",
        "Ámbito actual: la provincia de Burgos.",
        "Es un apoyo a la decisión: no sustituye el criterio del Centro de Control.",
        "No sustituye el conocimiento de las cuadrillas sobre el terreno.",
    ], size=19)
    pie(s, 9)
    notas(s, "4:15-4:30 · LIMITACIONES (se dice en voz alta, con confianza)\n"
             "«Antes de acabar, siendo honestos: los datos son oficiales, de la "
             "DGT, y van de 2023 a 2025; el ámbito es la provincia de Burgos. Y "
             "ojo: esto es un apoyo a la decisión, no sustituye el criterio del "
             "Centro de Control.»")

    # 10 · Mejoras futuras
    s = nueva(prs)
    titulo(s, "El siguiente salto", "Mejoras ya previstas")
    tarjetas = [
        ("Meteorología y tráfico en vivo",
         "Explicar el porqué de cada tramo, no solo el cuándo.", BLUE),
        ("Previsión de los próximos meses",
         "Anticiparse a la temporada de riesgo en lugar de reaccionar.", NAVY),
        ("Alertas automáticas", "Aviso cuando un tramo empeora, sin mirar la pantalla.", GREEN),
    ]
    for i, (t1, t2, col) in enumerate(tarjetas):
        x = Inches(0.7 + i * 4.25)
        caja = rect(s, x, Inches(2.5), Inches(3.7), Inches(2.6), WHITE)
        caja.line.color.rgb = RGBColor(226, 232, 240)
        caja.line.width = Pt(1.25)
        rect(s, x, Inches(2.5), Inches(0.16), Inches(2.6), col)
        texto(s, x + Inches(0.4), Inches(2.9), Inches(3.1), Inches(1.9),
              [(t1, 19, NAVY, True), (t2, 15, GRAY, False)])
    pie(s, 10)
    notas(s, "4:30-4:42 · MEJORAS FUTURAS\n"
             "«Lo que viene: meteorología y tráfico en vivo, previsión de los "
             "próximos meses… y alertas automáticas cuando un tramo empeora.»")

    # 11 · Próximos pasos
    s = nueva(prs)
    titulo(s, "Próximos pasos", "Tres puntos, sin fricción")
    pasos = [
        ("1", "Piloto de un trimestre", "Con un equipo real del Centro de Control."),
        ("2", "Formación de media hora", "Suficiente para que el equipo trabaje solo."),
        ("3", "Integración", "Con el sistema de la Diputación, sin duplicar datos."),
    ]
    for i, (num, t1, t2) in enumerate(pasos):
        y = Inches(2.3 + i * 1.5)
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1.0), y, Inches(0.9), Inches(0.9))
        circ.fill.solid()
        circ.fill.fore_color.rgb = BLUE
        circ.line.fill.background()
        tf = circ.text_frame
        tf.text = num
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.runs[0].font.size = Pt(26)
        p.runs[0].font.bold = True
        p.runs[0].font.name = FONT
        p.runs[0].font.color.rgb = WHITE
        texto(s, Inches(2.3), y - Inches(0.05), Inches(9.5), Inches(1.2),
              [(t1, 22, NAVY, True), (t2, 16, GRAY, False)])
    pie(s, 11)
    notas(s, "4:42-4:52 · PRÓXIMOS PASOS\n"
             "«Y los próximos pasos, en tres puntos: un piloto de un trimestre, "
             "media hora de formación… e integración con el sistema de la "
             "Diputación.»")

    # 12 · Cierre
    s = nueva(prs, NAVY)
    rect(s, 0, Inches(6.6), ANCHO, Inches(0.9), BLUE)
    texto(s, Inches(1), Inches(2.4), Inches(11.3), Inches(1.2),
          "La pregunta no es si ya tenéis los datos.",
          size=30, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    texto(s, Inches(1), Inches(3.5), Inches(11.3), Inches(1.2),
          "Es por dónde empezáis mañana.",
          size=40, color=RGBColor(147, 197, 253), bold=True, align=PP_ALIGN.CENTER)
    texto(s, Inches(1), Inches(5.0), Inches(11.3), Inches(0.7),
          "¿Probamos con una carretera vuestra?", size=22, color=WHITE,
          align=PP_ALIGN.CENTER)
    texto(s, Inches(1), Inches(6.75), Inches(11.3), Inches(0.5),
          "AcciGuard Burgos · demo de producto", size=14, color=WHITE,
          align=PP_ALIGN.CENTER)
    notas(s, "4:52-5:00 · CIERRE\n"
             "«Así que la pregunta no es si ya tenéis los datos: es por dónde "
             "empezáis mañana. ¿Probamos con una carretera vuestra?»\n"
             "(Mira a la cámara en la última frase y deja 2 s de silencio antes "
             "de cortar.)")

    prs.save(SALIDA)
    return SALIDA


if __name__ == "__main__":
    ruta = construir()
    print(f"Presentación generada: {ruta} ({ruta.stat().st_size // 1024} KB)")
