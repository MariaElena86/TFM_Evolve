"""Captura pantallas reales de la app para las diapositivas de la presentacion.

Lanza la app en un Chrome headless con depuracion remota en el host y guarda
recortes de cada seccion (cabecera + KPIs, mapa, ranking y evaluador) en
`docs/presentacion/img/`.

Uso:
    1. En el host:
       chrome --headless=new --remote-debugging-port=9333 --remote-allow-origins=* ^
              --remote-debugging-address=0.0.0.0 --user-data-dir=<tmp> about:blank
    2. Aqui:
       docker exec tfm_evolve-jupyter-1 python docs/presentacion/capturas_app.py
"""

from __future__ import annotations

import base64
import json
import socket
import time
from pathlib import Path

import requests
import websocket

# Chrome rechaza peticiones con Host que no sea IP ni `localhost`, así que se
# resuelve la IP del host de Docker en lugar de usar `host.docker.internal`.
CDP_HOST = socket.gethostbyname("host.docker.internal")
CDP = f"http://{CDP_HOST}:9333"
APP = "http://localhost:8501"
OUT = Path(__file__).resolve().parent / "img"
WIDTH = 1440
SCALE = 2  # capturas en 2x para que las diapositivas queden nítidas

READINESS = """
(() => {
  const metrics = document.querySelectorAll('[data-testid="stMetric"]').length;
  const rows = document.querySelectorAll('[role="row"]').length;
  let tiles = 0;
  const ifr = document.querySelector('iframe');
  try { tiles = ifr.contentDocument.querySelectorAll('.leaflet-tile').length; } catch (e) {}
  return JSON.stringify({metrics, rows, tiles, text: document.body.innerText.length});
})()
"""

MEASURE = """
(() => {
  window.scrollTo(0, 0);
  // Streamlit scrollea contenedores internos: se ponen a cero para poder
  // medir posiciones en coordenadas de documento.
  for (const el of document.querySelectorAll('main, section, div')) {
    if (el.scrollHeight > el.clientHeight + 100 && el.clientHeight > 300) el.scrollTop = 0;
  }
  const heads = {};
  for (const h of document.querySelectorAll('h1, h2, h3')) {
    const t = h.textContent.trim();
    if (!(t in heads)) {
      const r = h.getBoundingClientRect();
      heads[t] = Math.round(r.top + window.scrollY);
    }
  }
  const main = document.querySelector('[data-testid="stMain"]') || document.querySelector('main');
  const mr = main.getBoundingClientRect();
  const sb = document.querySelector('[data-testid="stSidebar"]');
  return JSON.stringify({
    heads,
    mainX: Math.round(mr.left + window.scrollX),
    mainW: Math.round(mr.width),
    sidebar: sb ? Math.round(sb.getBoundingClientRect().width) : 0,
    docH: document.documentElement.scrollHeight,
    bodyH: document.body.scrollHeight,
  });
})()
"""


class Cliente:
    def __init__(self, ws_url: str) -> None:
        self.ws = websocket.create_connection(ws_url, timeout=60)
        self._id = 0

    def call(self, method: str, **params):
        self._id += 1
        self.ws.send(json.dumps({"id": self._id, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def eval(self, expression: str):
        res = self.call("Runtime.evaluate", expression=expression, returnByValue=True)
        return res.get("result", {}).get("value")

    def close(self) -> None:
        try:
            self.ws.close()
        except Exception:  # noqa: BLE001
            pass


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    target = requests.put(f"{CDP}/json/new?{APP}", timeout=15).json()
    ws_url = target["webSocketDebuggerUrl"].replace("127.0.0.1", CDP_HOST)
    print("target:", target.get("id"), "->", ws_url)

    cdp = Cliente(ws_url)
    cdp.call("Page.enable")
    cdp.call("Runtime.enable")
    # Tema claro (el headless heredaría el oscuro del sistema operativo)
    cdp.call(
        "Emulation.setEmulatedMedia",
        features=[{"name": "prefers-color-scheme", "value": "light"}],
    )
    # Viewport alto: así Streamlit pinta todas las secciones de una vez y los
    # recortes por coordenadas salen completos.
    cdp.call(
        "Emulation.setDeviceMetricsOverride",
        width=WIDTH,
        height=3400,
        deviceScaleFactor=SCALE,
        mobile=False,
    )
    cdp.call("Page.navigate", url=APP)

    # Espera a que la app termine de pintar (KPIs, tabla, mapa con tiles)
    estado = {}
    for _ in range(90):
        time.sleep(2)
        try:
            estado = json.loads(cdp.eval(READINESS) or "{}")
        except Exception:  # noqa: BLE001
            continue
        if (
            estado.get("metrics", 0) >= 6
            and estado.get("rows", 0) >= 10
            and estado.get("tiles", 0) > 0
            and estado.get("text", 0) > 2000
        ):
            break
    print("estado de la pagina:", estado)

    info = json.loads(cdp.eval(MEASURE))
    heads = info["heads"]
    print(json.dumps(info, ensure_ascii=False, indent=1))

    def head(*claves: str) -> int:
        for clave in claves:
            for texto, y in heads.items():
                if clave.lower() in texto.lower():
                    return y
        raise KeyError(claves)

    y_kpi = head("Indicadores")
    y_mapa = head("Mapa real")
    y_rank = head("Ranking")
    y_eval = head("Mapa esquem")
    main_x = info["mainX"]
    main_w = info["mainW"]

    # Ajusta el viewport a la altura real del contenido y vuelve a medir
    alto = y_eval + 1400
    if alto > 3400:
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            width=WIDTH,
            height=alto,
            deviceScaleFactor=SCALE,
            mobile=False,
        )
        time.sleep(5)
        info = json.loads(cdp.eval(MEASURE))
        heads = info["heads"]
        y_kpi, y_mapa = head("Indicadores"), head("Mapa real")
        y_rank, y_eval = head("Ranking"), head("Mapa esquem")
        main_x, main_w = info["mainX"], info["mainW"]

    secciones = {
        # cabecera + filtros + tarjetas KPI: la "portada" del producto
        "01_panel_kpi": (0, 0, WIDTH, y_mapa - 40),
        "02_mapa_real": (main_x, y_mapa - 40, main_w, y_rank - y_mapa + 40),
        "03_ranking": (main_x, y_rank - 40, main_w, y_eval - y_rank + 40),
        "04_evaluador": (main_x, y_eval - 40, main_w, 1340),
    }

    for nombre, (x, y, w, h) in secciones.items():
        if h <= 0:
            continue
        res = cdp.call(
            "Page.captureScreenshot",
            format="png",
            captureBeyondViewport=True,
            fromSurface=True,
            clip={"x": x, "y": y, "width": w, "height": h, "scale": 1},
        )
        ruta = OUT / f"{nombre}.png"
        ruta.write_bytes(base64.b64decode(res["data"]))
        print(f"{ruta}  ({w}x{h} css)")

    cdp.call("Page.close")
    cdp.close()


if __name__ == "__main__":
    main()
