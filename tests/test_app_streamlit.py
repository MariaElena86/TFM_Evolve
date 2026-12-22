"""Tests de la app Streamlit: mapa real, ranking, filtros, mapa esquemático y evaluador.

Usa el framework `streamlit.testing.v1.AppTest`, que ejecuta el script real
como lo haría el navegador (sin levantar servidor ni llamar a la API).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("streamlit")

from streamlit.testing.v1 import AppTest  # noqa: E402

APP = "app/main_streamlit.py"
GOLD = "data/gold/accidentalidad_burgos_gold.csv"
GEO_COORDS = "data/geo/coordenadas_tramos.json"
GEO_WAYS = "data/geo/carreteras.geojson"

# AppTest resuelve las rutas relativas contra ESTE fichero (tests/), no contra el
# cwd, así que se anclan en la raíz del repo para funcionar igual en local y en CI.
REPO_ROOT = Path(__file__).resolve().parent.parent


def fmt_labels(frame: pd.DataFrame) -> set[str]:
    """Réplica del `format_func` del desplegable: 'BU-120 · km 0-10'.

    AppTest expone las opciones ya formateadas, así que las expectativas se
    construyen con el mismo criterio que la app.
    """
    kms = frame["tramo_id"].str.extract(r"_KM(\d+)_(\d+)$").astype("float")
    labels = (
        frame["carretera"].astype(str)
        + " · km "
        + kms[0].astype("Int64").astype(str)
        + "-"
        + kms[1].astype("Int64").astype(str)
    )
    return set(labels)


@pytest.fixture
def app() -> AppTest:
    """Ejecuta la app completa contra el Gold versionado.

    El timeout es generoso (180 s): el mapa real (folium) hace que cada
    arranque tarde unos segundos, y en contenedores con pocos cores libres
    una ejecución puntual puede alargarse bastante más que la media (~10 s).
    """
    at = AppTest.from_file(str(REPO_ROOT / APP), default_timeout=180)
    at.run()
    assert not at.exception, f"La app falló al arrancar: {at.exception}"
    return at


def tramo_box(at: AppTest):
    """Selector del evaluador, buscado por etiqueta (los índices cambian al añadir secciones)."""
    return next(box for box in at.selectbox if box.label == "Tramo de la red")


def test_arranca_y_muestra_ranking_y_evaluador(app: AppTest) -> None:
    """La app pinta los KPIs, luego el mapa real, el ranking y el evaluador."""
    # Orden de la página: KPIs arriba, mapa real, ranking y esquemático al final.
    assert app.subheader[0].value == "Indicadores de la red"
    assert app.subheader[1].value == "Mapa real de la red (OpenStreetMap)"
    assert app.subheader[2].value == "Ranking de tramos críticos"
    assert app.subheader[3].value == "Mapa esquemático de la red"
    assert len(app.dataframe) == 1  # la tabla del ranking
    # Selectboxes en el cuerpo: el mapa real, el top-N, el mapa y el evaluador.
    assert [box.label for box in app.selectbox] == [
        "Carretera del mapa real",
        "Tramos a mostrar",
        "Carretera del mapa",
        "Tramo de la red",
    ]
    # El evaluador conserva sus campos de entrada (3 conteos + 6 proporciones).
    assert len(app.number_input) == 3
    assert len(app.slider) == 6
    assert app.button[0].label == "Evaluar vulnerabilidad"


def test_kpis_de_negocio_en_la_cima(app: AppTest) -> None:
    """Los KPIs de negocio van primero y suman lo que toca del Gold filtrado."""
    gold = pd.read_csv(REPO_ROOT / GOLD)
    kpis = {m.label: m for m in app.metric}

    # Las seis cifras de negocio, en el orden en que se pintan.
    assert [m.label for m in app.metric[:6]] == [
        "Tramos",
        "Accidentes 2023-2025",
        "Víctimas",
        "Accidentes / año",
        "Tramos críticos (Alto)",
        "% accidentes nocturnos",
    ]
    # Sin filtros, los totales coinciden con el Gold completo.
    assert kpis["Tramos"].value == "622"
    assert kpis["Accidentes 2023-2025"].value == f"{gold['total_accidentes'].sum():,}".replace(
        ",", "."
    )
    assert kpis["Víctimas"].value == f"{gold['total_victimas'].sum():,}".replace(",", ".")
    assert kpis["Tramos críticos (Alto)"].value == str((gold["vulnerabilidad"] == "Alto").sum())
    # El % nocturno es una ponderación por accidentes, siempre entre 0 y 100 %.
    assert kpis["% accidentes nocturnos"].value.endswith("%")

    # Con filtro sólo 'Alto', los KPIs se recalculan sobre esa vista.
    app.sidebar.multiselect[0].set_value(["Alto"])
    app.run()
    assert not app.exception
    kpis = {m.label: m for m in app.metric}
    alto = gold[gold["vulnerabilidad"] == "Alto"]
    assert kpis["Tramos"].value == str(len(alto))
    assert kpis["Tramos críticos (Alto)"].value == str(len(alto))


def test_ranking_ordenado_por_score_descendente(app: AppTest) -> None:
    """El top-N sale ordenado de mayor a menor score_vulnerabilidad."""
    ranking = app.dataframe[0].value
    scores = ranking["Score (0-1)"].tolist()
    assert scores == sorted(scores, reverse=True)
    assert len(ranking) == 10  # por defecto se muestran 10
    # Las cifras de contexto del ranking: van tras las 6 de negocio.
    assert [m.label for m in app.metric[6:]] == [
        "Tramos en la vista",
        "Accidentes acumulados",
        "Score máximo",
    ]


def test_labels_de_tramo_legibles(app: AppTest) -> None:
    """La tabla muestra el localizador (BU-120 · km 0-10), no el id técnico."""
    ranking = app.dataframe[0].value
    assert ranking.columns[0] == "Tramo"
    labels = ranking["Tramo"]
    assert labels.str.match(r".+ · km \d+-\d+").all()
    assert not labels.str.contains("_KM").any()


def test_filtro_por_vulnerabilidad_restringe_los_tramos(app: AppTest) -> None:
    """Al elegir sólo 'Alto' el desplegable sólo ofrece tramos Alto."""
    gold = pd.read_csv(REPO_ROOT / GOLD)
    assert len(tramo_box(app).options) == len(gold)

    app.sidebar.multiselect[0].set_value(["Alto"])
    app.run()
    assert not app.exception

    visibles = set(tramo_box(app).options)
    alto = gold[gold["vulnerabilidad"] == "Alto"]
    assert visibles and visibles == fmt_labels(alto)


def test_busqueda_filtra_por_carretera(app: AppTest) -> None:
    """El buscador del panel lateral restringe a la carretera indicada."""
    gold = pd.read_csv(REPO_ROOT / GOLD)
    app.sidebar.text_input[0].set_value("N-234")
    app.run()
    assert not app.exception

    visibles = set(tramo_box(app).options)
    # El filtro es por coincidencia parcial: "N-234" engancha también "N-234A".
    esperados = gold.loc[gold["carretera"].str.contains("N-234")]
    assert visibles == fmt_labels(esperados)


def test_mapa_esquematico_presente_y_filtrable(app: AppTest) -> None:
    """El mapa muestra su selector por defecto y respeta los filtros laterales."""
    road_box = next(b for b in app.selectbox if b.label == "Carretera del mapa")
    assert road_box.options[0] == "Top 20 por volumen de accidentes"
    n_antes = len(road_box.options)

    app.sidebar.multiselect[0].set_value(["Alto"])  # sólo tramos Alto
    app.run()
    assert not app.exception

    road_box = next(b for b in app.selectbox if b.label == "Carretera del mapa")
    assert 1 < len(road_box.options) <= n_antes


def test_mapa_real_presente_y_filtrable(app: AppTest) -> None:
    """El mapa real tiene su propio selector y también respeta los filtros."""
    road_box = next(b for b in app.selectbox if b.label == "Carretera del mapa real")
    assert road_box.options[0] == "Top 20 por volumen de accidentes"
    n_antes = len(road_box.options)

    app.sidebar.multiselect[0].set_value(["Alto"])
    app.run()
    assert not app.exception

    road_box = next(b for b in app.selectbox if b.label == "Carretera del mapa real")
    assert 1 < len(road_box.options) <= n_antes


def test_datos_geo_del_mapa_real_versionados() -> None:
    """data/geo/ versiona coordenadas de tramos y trazados de carretera (OSM)."""
    coords = json.loads((REPO_ROOT / GEO_COORDS).read_text(encoding="utf-8"))
    ways = json.loads((REPO_ROOT / GEO_WAYS).read_text(encoding="utf-8"))

    gold = pd.read_csv(REPO_ROOT / GOLD)
    top20 = (
        gold.groupby("carretera")["total_accidentes"]
        .sum()
        .sort_values(ascending=False)
        .head(20)
        .index
    )
    tramos_top = gold[gold["carretera"].isin(top20)]

    # Cobertura mínima: los hitos kilométricos de OpenStreetMap no cubren toda
    # la red, así que se exige un tercio de los tramos de las principales
    # carreteras (el resto se pinta en el mapa esquemático).
    assert len(coords) >= int(0.3 * len(tramos_top))
    assert all({"lat", "lon"} <= set(c) for c in coords.values())
    # Las coordenadas apuntan a tramos reales del Gold y reparten en varias vías.
    assert set(coords) <= set(gold["tramo_id"])
    assert len({c["carretera"] for c in coords.values()}) >= 5

    refs = {
        (f.get("properties") or {}).get("ref")
        for f in ways.get("features", [])
        if f.get("geometry")
    }
    assert len(refs) >= 10
    assert all(ref for ref in refs)


def test_filtros_vacios_muestran_aviso(app: AppTest) -> None:
    """Si el filtro no deja ningún tramo, se avisa y se pasa a modo manual."""
    app.sidebar.multiselect[0].set_value([])  # ninguna vulnerabilidad
    app.run()
    assert not app.exception
    assert len(app.warning) == 1
    assert "Ningún tramo cumple los filtros" in app.warning[0].value
    # Sin tramos filtrados no hay ranking ni desplegable: sólo el evaluador manual.
    assert len(app.selectbox) == 0
    assert len(app.text_input) >= 1  # el identificador manual sigue disponible
