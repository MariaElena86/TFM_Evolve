"""Descarga geometrías de OpenStreetMap (Overpass) para el mapa real de la app.

Genera dos ficheros versionados en `data/geo/`:

- `carreteras.geojson`   : trazado (LineString) de las carreteras principales
                           de Burgos, tal y como están digitalizadas en OSM.
- `coordenadas_tramos.json` : lat/lon de cada tramo del Gold, interpolando su
                           punto kilométrico entre los hitos km de OSM
                           (`highway=milestone` + `distance` = pk).

El trazado y los hitos son datos de OpenStreetMap (© colaboradores de OSM,
licencia ODbL). La posición de cada tramo es una **interpolación aproximada**
entre hitos: se documenta como tal en la app.

Uso:
    python scripts/fetch_geo_data.py                 # top 20 carreteras por accidentes
    python scripts/fetch_geo_data.py --top 30
    python scripts/fetch_geo_data.py --refs N-232 CL-629   # recompletar trazados
    python scripts/fetch_geo_data.py --solo-coordenadas    # sólo recalcula pk -> lat/lon
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
GOLD = ROOT / "data" / "gold" / "accidentalidad_burgos_gold.csv"
OUT_DIR = ROOT / "data" / "geo"

MIRRORS = [
    # Orden por disponibilidad observada: kumi responde cuando el oficial está
    # saturado (502 "at capacity"). El orden se recalcula en runtime según los
    # fallos acumulados de cada espejo (ver `_espejo_fallos`).
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
# Bounding box holgada de la provincia de Burgos (algunos tramos tocan el borde)
BBOX = "41.5,-4.6,43.3,-1.4"
HEADERS = {
    "User-Agent": "TFM-Evolve-AcciGuard/1.0 (estudio academico; contacto: MariaElena86)",
    "Accept": "application/json",
}
# Tope de extrapolación: si el pk está a más de N km del hito más cercano no
# se le asigna posición (mejor tramo ausente que una posición inventada)
MAX_EXTRAPOLACION_KM = 10.0
# Si sólo hay un hito para la carretera se tolera la misma distancia
MAX_DESVIO_UNICO_KM = 10.0


# Fallos consecutivos acumulados por espejo: sirven para posponer los caídos
# sin tener que re-descubrirlos en cada consulta.
_espejo_fallos: dict[str, int] = {}


def _orden_espejos() -> list[str]:
    """Espejos ordenados por salud: primero los que menos fallos llevan."""
    return sorted(MIRRORS, key=lambda url: _espejo_fallos.get(url, 0))


def overpass(query: str, timeout: int = 180, reintentos: int = 2) -> dict:
    """Consulta Overpass con espejos, reintentos y validación de JSON.

    Espejos ordenados por salud y esperas cortas: un espejo caído no debe
    costar media hora de reintentos antes de llegar al que responde.
    """
    errores: list[str] = []
    for url in _orden_espejos():
        for metodo in ("post", "get"):
            for intento in range(reintentos):
                try:
                    if metodo == "post":
                        r = requests.post(
                            url, data={"data": query}, headers=HEADERS, timeout=timeout
                        )
                    else:
                        r = requests.get(
                            url, params={"data": query}, headers=HEADERS, timeout=timeout
                        )
                    if r.status_code != 200:
                        errores.append(f"{url}[{metodo}] status {r.status_code}")
                        _espejo_fallos[url] = _espejo_fallos.get(url, 0) + 1
                        time.sleep(2 * (intento + 1))
                        continue
                    try:
                        data = r.json()
                    except ValueError:
                        errores.append(f"{url}[{metodo}] respuesta no JSON")
                        _espejo_fallos[url] = _espejo_fallos.get(url, 0) + 1
                        break
                    _espejo_fallos[url] = 0  # responde bien: vuelve al principio
                    return data
                except requests.RequestException as exc:
                    errores.append(f"{url}[{metodo}] {type(exc).__name__}")
                    _espejo_fallos[url] = _espejo_fallos.get(url, 0) + 1
                    time.sleep(2)
    raise RuntimeError("Overpass no disponible:\n  " + "\n  ".join(errores))


def fetch_milestones(refs: list[str]) -> dict[str, list[tuple[float, float, float]]]:
    """Hitos km de cada carretera: `{ref: [(pk, lat, lon), ...]}` (pk sin repetir).

    Se consulta una carretera a vez (consultas ligeras, con reintentos) en vez
    de todos los hitos de la provincia de golpe: la consulta grande satura
    Overpass y devuelve 502/504.
    """
    anchors: dict[str, list[tuple[float, float, float]]] = {}
    for ref in refs:
        try:
            data = overpass(
                f'[out:json];node["highway"="milestone"]["ref"="{ref}"]({BBOX});out body;',
                reintentos=2,
            )
        except RuntimeError as exc:
            print(f"  ! sin hitos km para {ref}: {str(exc).splitlines()[0]}")
            continue
        vistos: set[float] = set()
        for element in data["elements"]:
            distance = element.get("tags", {}).get("distance")
            if distance is None or "lat" not in element:
                continue
            try:
                pk = float(distance)
            except ValueError:
                continue
            if pk in vistos:  # hitos repetidos (doble sentido) no aportan pk nuevo
                continue
            vistos.add(pk)
            anchors.setdefault(ref, []).append((pk, element["lat"], element["lon"]))
        time.sleep(1)
    for ref in anchors:
        anchors[ref].sort()
    return anchors


def fetch_ways(refs: list[str]) -> tuple[list[dict], list[str]]:
    """Trazados OSM de las carreteras pedidas, una a una para no saturar.

    Devuelve `(trazados, refs_fallidas)`: si una carretera no se puede
    descargar se avisa y se sigue (el resto del mapa se pinta igual).
    """
    ways: list[dict] = []
    fallidas: list[str] = []
    for ref in refs:
        try:
            data = overpass(
                f'[out:json];way["highway"]["ref"="{ref}"]({BBOX});out geom;',
                reintentos=2,
            )
        except RuntimeError as exc:
            print(f"  ! sin trazado para {ref}: {str(exc).splitlines()[0]}")
            fallidas.append(ref)
            continue
        ways.extend(data["elements"])
        print(f"  {ref}: {len(data['elements'])} tramos de vía")
        time.sleep(2)
    return ways, fallidas


def interpolar_pk(
    anchors: list[tuple[float, float, float]], pk: float
) -> tuple[float, float] | None:
    """Lat/lon aproximada de un punto kilométrico interpolado entre hitos.

    Lineal entre los dos hitos que lo flanquean; si cae fuera del tramo cubierto
    se extrapola con el último segmento, con un tope de desvío para no inventar.
    """
    if not anchors:
        return None
    if len(anchors) == 1:
        p0 = anchors[0]
        return (p0[1], p0[2]) if abs(pk - p0[0]) <= MAX_DESVIO_UNICO_KM else None

    for (pk0, lat0, lon0), (pk1, lat1, lon1) in zip(anchors, anchors[1:]):
        if pk0 <= pk <= pk1:
            t = 0.0 if pk1 == pk0 else (pk - pk0) / (pk1 - pk0)
            return (lat0 + t * (lat1 - lat0), lon0 + t * (lon1 - lon0))

    # Fuera del rango cubierto: extrapolar con el primer/último segmento. Doble
    # tope: relativo al segmento (t en [-1, 2]) o absoluto (a menos de
    # MAX_EXTRAPOLACION_KM del hito conocido más cercano), lo que sea más
    # generoso, para cubrir tramos ligeramente fuera de la cadena de hitos sin
    # llegar a inventarse posiciones lejanas.
    if pk < anchors[0][0]:
        (pk0, lat0, lon0), (pk1, lat1, lon1) = anchors[0], anchors[1]
    else:
        (pk0, lat0, lon0), (pk1, lat1, lon1) = anchors[-2], anchors[-1]
    if pk1 == pk0:
        return None
    t = (pk - pk0) / (pk1 - pk0)
    cerca = min(abs(pk - hito[0]) for hito in anchors)
    if not (-1.0 <= t <= 2.0 or cerca <= MAX_EXTRAPOLACION_KM):
        return None
    return (lat0 + t * (lat1 - lat0), lon0 + t * (lon1 - lon0))


def ways_a_features(ways: list[dict]) -> list[dict]:
    """Convierte los ways de Overpass en features `LineString` del GeoJSON."""
    features = []
    for way in ways:
        coordinates = [
            [p["lon"], p["lat"]]
            for p in (way.get("geometry") or [])
            if "lat" in p and "lon" in p
        ]
        if len(coordinates) < 2:
            continue
        features.append({
            "type": "Feature",
            "properties": {"ref": way.get("tags", {}).get("ref", "")},
            "geometry": {"type": "LineString", "coordinates": coordinates},
        })
    return features


def leer_geojson() -> list[dict]:
    """Features del GeoJSON de trazados ya descargado (vacío si no existe)."""
    ruta = OUT_DIR / "carreteras.geojson"
    if not ruta.is_file():
        return []
    try:
        data = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data.get("features", []) if isinstance(data, dict) else []


def escribir_geojson(features: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "carreteras.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
        newline="\n",
    )


def actualizar_trazados(refs: list[str]) -> None:
    """Descarga sólo las carreteras indicadas y las fusiona con el GeoJSON actual.

    Modo de mantenimiento: recompleta trazados que fallaron en una descarga
    completa sin volver a bajar todo lo demás (`--refs N-232 CL-629`).
    Se escribe tras cada carretera, de modo que un corte a mitad de la
    descarga no pierde lo ya conseguido.
    """
    print(f"Trazados a actualizar ({len(refs)}): {', '.join(refs)}")
    for ref in refs:
        ways, fallidas = fetch_ways([ref])
        if fallidas:
            print(f"  segunda pasada de {ref}")
            time.sleep(3)
            ways, fallidas = fetch_ways([ref])
        if fallidas:
            print(f"  ! sin trazado para {ref}: se conserva el actual")
            continue
        existentes = [
            feature
            for feature in leer_geojson()
            if (feature.get("properties") or {}).get("ref") != ref
        ]
        features = existentes + ways_a_features(ways)
        escribir_geojson(features)
        print(f"  {ref}: escrito ({len(features)} features en total)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", type=int, default=20, help="nº de carreteras por accidentes")
    parser.add_argument(
        "--refs",
        nargs="*",
        default=None,
        help="sólo estas carreteras: actualiza sus trazados y los fusiona con el GeoJSON actual",
    )
    parser.add_argument(
        "--solo-coordenadas",
        action="store_true",
        help="recalcula coordenadas_tramos.json a partir de los hitos km, sin tocar los trazados",
    )
    args = parser.parse_args()
    if args.refs:
        actualizar_trazados(args.refs)
        return

    gold = pd.read_csv(GOLD)
    top = (
        gold.groupby("carretera")["total_accidentes"]
        .sum()
        .sort_values(ascending=False)
        .head(args.top)
        .index.tolist()
    )
    print(f"Carreteras objetivo ({len(top)}): {', '.join(top)}")

    print("Descargando hitos km...")
    anchors = fetch_milestones(top)
    print(f"  {sum(len(v) for v in anchors.values())} hitos en {len(anchors)} carreteras")

    ways: list[dict] = []
    if args.solo_coordenadas:
        print("Modo --solo-coordenadas: los trazados descargados no se tocan.")
    else:
        print("Descargando trazados...")
        ways, fallidas = fetch_ways(top)
        if fallidas:
            print(f"  segunda pasada de {len(fallidas)} carreteras: {', '.join(fallidas)}")
            extra, fallidas = fetch_ways(fallidas)
            ways.extend(extra)
            print(f"  sin trazado descargado: {', '.join(fallidas) or 'ninguna'}")
        print(f"  {len(ways)} tramos de vía en total")

    # --- Coordenadas de los tramos del Gold por interpolación de pk ----------
    gold["km_inicio"] = gold["tramo_id"].str.extract(r"_KM(\d+)_(\d+)$")[0].astype(float)
    gold["km_fin"] = gold["tramo_id"].str.extract(r"_KM(\d+)_(\d+)$")[1].astype(float)
    coords: dict[str, dict] = {}
    sin_hito: set[str] = set()
    for row in gold.itertuples():
        if row.carretera not in anchors:
            sin_hito.add(row.carretera)
            continue
        pk = (row.km_inicio + row.km_fin) / 2
        punto = interpolar_pk(anchors[row.carretera], pk)
        if punto is None:
            sin_hito.add(row.carretera)
            continue
        coords[row.tramo_id] = {
            "lat": round(punto[0], 6),
            "lon": round(punto[1], 6),
            "carretera": row.carretera,
        }

    tramos_top = gold[gold["carretera"].isin(top)]
    cubiertos = tramos_top["tramo_id"].isin(coords).sum()
    print(f"Tramos con coordenadas: {cubiertos}/{len(tramos_top)} "
          f"(carreteras sin posición: {sorted(sin_hito)})")

    if not args.solo_coordenadas:
        # --- GeoJSON de trazados --------------------------------------------
        features = ways_a_features(ways)
        escribir_geojson(features)
        print(f"Escrito: data/geo/carreteras.geojson ({len(features)} features)")
    (OUT_DIR / "coordenadas_tramos.json").write_text(
        json.dumps(coords, ensure_ascii=False, indent=1, sort_keys=True),
        encoding="utf-8",
        newline="\n",
    )
    print(f"Escrito: data/geo/coordenadas_tramos.json ({len(coords)} tramos)")


if __name__ == "__main__":
    main()
