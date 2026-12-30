import json
import os
from pathlib import Path

import altair as alt
import folium
import pandas as pd
import requests
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="AcciGuard Burgos", page_icon="🚧", layout="wide")
st.title("AcciGuard Burgos")
st.caption("Apoyo a la priorización preventiva; no sustituye el criterio del Centro de Control.")

# Estilo de las tarjetas KPI (widgets st.metric): fondo sutil, borde
# redondeado, filete de acento superior y sombra suave. Afecta a los dos
# únicos grupos de métricas de la página: los indicadores de la red y las
# cifras de contexto del ranking.
st.markdown(
    """
    <style>
    [data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e3e8ef;
        border-top: 3px solid #3b82f6;
        border-radius: 12px;
        padding: 14px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
        min-height: 118px;
    }
    [data-testid="stMetricLabel"] {
        color: #5b6b82;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.03em;
        text-transform: uppercase;
    }
    [data-testid="stMetricValue"] {
        color: #10233f;
        font-size: 1.8rem;
        font-weight: 700;
    }
    [data-testid="stMetricDelta"] {
        font-size: 0.8rem;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Por defecto, el host local: Streamlit lanzado fuera de Docker no resuelve el
# nombre `api`. docker-compose.yml sobrescribe API_URL con `http://api:8000`
# (el servicio `api` dentro de la red de compose).
api_url = os.getenv("API_URL", "http://localhost:8000")
gold_path = Path(os.getenv("GOLD_PATH", "data/gold/accidentalidad_burgos_gold.csv"))

RATIO_FIELDS = [
    ("pct_nocturno", "Proporción nocturna"),
    ("pct_cinegetico", "Proporción cinegética"),
    ("pct_corzo", "Proporción corzo"),
    ("pct_jabali", "Proporción jabalí"),
    ("pct_meses_criticos", "Proporción meses críticos"),
    ("pct_victimas", "Proporción con víctimas"),
]
COUNT_FIELDS = [
    ("total_accidentes", "Accidentes 2023-2025"),
    ("promedio_anual_acc", "Accidentes / año"),
    ("total_victimas", "Víctimas"),
]
# Columnas del Gold que alimentan los filtros del panel lateral (si existen).
FILTER_FIELDS = [
    ("vulnerabilidad", "Vulnerabilidad"),
    ("tipo_via", "Tipo de vía"),
    ("titularidad_via", "Titularidad"),
]
# Vista explícita del ranking: columna del Gold -> etiqueta mostrada, en el
# orden en que aparecen las columnas de la tabla.
RANKING_LABELS = {
    "carretera": "Carretera",
    "tipo_via": "Tipo de vía",
    "vulnerabilidad": "Clase",
    "score_vulnerabilidad": "Score (0-1)",
    "total_accidentes": "Accidentes 2023-2025",
    "pct_nocturno": "% nocturno",
}


def fmt_es(value: float, decimals: int = 0) -> str:
    """Número en formato español: miles con punto, decimal con coma.

    `fmt_es(1234)` -> '1.234'; `fmt_es(1234.5, 1)` -> '1.234,5'. Se usa en
    los KPIs para que las cifras se lean como en el resto de la interfaz.
    """
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "\u0001").replace(".", ",").replace("\u0001", ".")


@st.cache_data
def load_segments(path: Path = gold_path) -> pd.DataFrame | None:
    """Carga el Gold versionado para precargar los agregados de cada tramo.

    Cacheada (la ruta va como argumento para que entre en la clave de caché):
    cada rerun reutiliza el CSV en vez de releerlo de disco.
    """
    if not path.is_file():
        return None
    try:
        frame = pd.read_csv(path)
    except (OSError, pd.errors.ParserError):
        return None
    required = {"tramo_id", *(field for field, _ in COUNT_FIELDS), *(f for f, _ in RATIO_FIELDS)}
    if not required.issubset(frame.columns):
        return None
    return frame


def tramo_label(frame: pd.DataFrame) -> pd.Series:
    """Etiqueta legible de cada tramo: 'BU120_KM000_010' -> 'BU-120 · km 0-10'.

    Combina el código de carretera (ya con guion en el Gold) con los kilómetros
    parseados del propio `tramo_id`, para que la tabla y los desplegables se
    lean como un localizador de carretera y no como un identificador técnico.
    """
    kms = frame["tramo_id"].str.extract(r"_KM(\d+)_(\d+)$").astype("float")
    return (
        frame["carretera"].astype(str)
        + " · km "
        + kms[0].astype("Int64").astype(str)
        + "-"
        + kms[1].astype("Int64").astype(str)
    )


# Datos del mapa real (OpenStreetMap): se generan con scripts/fetch_geo_data.py
# y se versionan en data/geo/. GEO_PATH permite apuntar a otra copia.
GEO_DIR = Path(os.getenv("GEO_PATH", "data/geo"))
CLASE_COLOR = {"Alto": "#c62828", "Medio": "#f9a825", "Bajo": "#2e7d32"}


@st.cache_data
def load_geo(geo_dir: Path = GEO_DIR) -> tuple[dict[str, dict], list[dict]]:
    """Coordenadas de los tramos y trazados de carretera (OpenStreetMap).

    Cacheada (el directorio va como argumento para que entre en la clave de
    caché): el GeoJSON pesa varios MB y repasarlo en cada rerun alargaba de
    forma notable cualquier interacción con la interfaz.

    `coordenadas_tramos.json` mapea tramo_id -> {lat, lon, carretera} y
    `carreteras.geojson` es una FeatureCollection de LineString con el trazado
    de cada vía. Si falta cualquiera de los dos, la app sigue funcionando sin
    mapa real (se muestra un aviso en su lugar).
    """
    try:
        coords = json.loads((geo_dir / "coordenadas_tramos.json").read_text(encoding="utf-8"))
        ways = json.loads((geo_dir / "carreteras.geojson").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}, []
    if not isinstance(coords, dict) or not isinstance(ways, dict):
        return {}, []
    coords = {
        tramo: punto
        for tramo, punto in coords.items()
        if isinstance(punto, dict) and {"lat", "lon"} <= set(punto)
    }
    features = [
        feature
        for feature in ways.get("features", [])
        if isinstance(feature, dict) and feature.get("geometry")
    ]
    return coords, features


def preparar_mapa(frame: pd.DataFrame) -> pd.DataFrame:
    """Añade los kilómetros de cada tramo (parseados del `tramo_id`) y su etiqueta.

    'N234_KM460_470' -> km_inicio=460, km_fin=470 y Tramo='N-234 · km 460-470'.
    Los tramos cuyo id no sigue el patrón quedan fuera de las vistas de mapa.
    """
    kms = frame["tramo_id"].str.extract(r"_KM(\d+)_(\d+)$").astype("float")
    out = frame.assign(km_inicio=kms[0], km_fin=kms[1]).dropna(
        subset=["km_inicio", "km_fin"]
    )
    if not out.empty:
        out = out.assign(Tramo=tramo_label(out))
    return out


# Límites de la provincia para acotar el mapa (min_lat, min_lon, max_lat,
# max_lon): con `max_bounds` + `min_zoom=8` la vista no puede salirse de
# Burgos, así que no se piden tiles de OpenStreetMap de otras zonas.
PROVINCIA_BOUNDS = (41.5, -4.5, 43.5, -1.2)


@st.cache_data
def construir_mapa_real(
    puntos: tuple[tuple, ...], refs_visibles: tuple[str, ...]
) -> tuple[folium.Map, int]:
    """Construye el mapa real de OpenStreetMap de los tramos visibles.

    Cacheada: cada rerun (filtros, sliders del evaluador, selectboxes...) en
    vez de rehacer el mapa reutiliza el ya construido. Los argumentos son
    tuplas ligeras (id, clase, score, accidentes y etiqueta de cada punto), de
    modo que la clave de caché es barata de calcular frente a reconstruir y
    serializar el mapa completo.

    Dos ajustes de carga: `prefer_canvas` dibuja los puntos en canvas (menos
    DOM que SVG con cientos de marcadores) y la vista va acotada a la
    provincia con `max_bounds` (viscosidad total) y `min_zoom=8`.

    Devuelve el mapa y el número de tramos situados (los que tienen
    coordenada en `data/geo/`).
    """
    coords, ways = load_geo()
    situados = [punto for punto in puntos if punto[0] in coords]
    lats = [coords[punto[0]]["lat"] for punto in situados]
    lons = [coords[punto[0]]["lon"] for punto in situados]
    mapa = folium.Map(
        location=[sum(lats) / len(lats), sum(lons) / len(lons)],
        zoom_start=9,
        control_scale=True,
        prefer_canvas=True,
        min_zoom=8,
        min_lat=PROVINCIA_BOUNDS[0],
        min_lon=PROVINCIA_BOUNDS[1],
        max_lat=PROVINCIA_BOUNDS[2],
        max_lon=PROVINCIA_BOUNDS[3],
        max_bounds=True,
        maxBoundsViscosity=1.0,
    )
    # Trazado real de las carreteras visibles (línea gris de fondo)
    for feature in ways:
        ref = (feature.get("properties") or {}).get("ref")
        if ref not in refs_visibles:
            continue
        coordinates = feature["geometry"].get("coordinates") or []
        if len(coordinates) < 2:
            continue
        folium.PolyLine(
            coordinates, color="#78909c", weight=4, opacity=0.6, tooltip=ref
        ).add_to(mapa)
    # Un punto por tramo, coloreado por clase y con tooltip legible
    for tramo_id, clase, score, accidentes, etiqueta in situados:
        punto = coords[tramo_id]
        folium.CircleMarker(
            location=[punto["lat"], punto["lon"]],
            radius=6,
            color=CLASE_COLOR.get(clase, "#455a64"),
            fill=True,
            fill_opacity=0.9,
            weight=1,
            tooltip=folium.Tooltip(
                f"<b>{etiqueta}</b><br>"
                f"Clase: {clase} · "
                f"score {score:.3f}<br>"
                f"Accidentes: {accidentes}"
            ),
        ).add_to(mapa)
    mapa.fit_bounds(
        [[min(lats), min(lons)], [max(lats), max(lons)]],
        padding=(24, 24),
        max_zoom=12,
    )
    return mapa, len(situados)


def apply_filters(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Filtra el Gold con los widgets del panel lateral (A2).

    Devuelve el subconjunto seleccionado y las opciones usadas, para poder
    mostrar un resumen ("N de M tramos") y avisar si el filtro vacía todo.
    """
    st.sidebar.header("Filtros de la red")
    selection: dict[str, list] = {}
    for field, label in FILTER_FIELDS:
        if field not in frame.columns:
            continue
        options = sorted(frame[field].dropna().unique().tolist())
        selection[field] = st.sidebar.multiselect(label, options, default=options)
    search = st.sidebar.text_input(
        "Buscar tramo o carretera",
        value="",
        help="Filtra por coincidencia parcial (ej. N-234 o TR-015).",
    ).strip()

    mask = pd.Series(True, index=frame.index)
    for field, chosen in selection.items():
        mask &= frame[field].isin(chosen)
    if search:
        mask &= (
            frame["tramo_id"].astype(str).str.contains(search, case=False, na=False)
            | frame["carretera"].astype(str).str.contains(search, case=False, na=False)
        )
    filtered = frame[mask]
    st.sidebar.caption(f"**{len(filtered)}** de {len(frame)} tramos")
    return filtered, selection


segments = load_segments()
filtered: pd.DataFrame | None = None

if segments is not None:
    filtered, _ = apply_filters(segments)
    if filtered.empty:
        st.warning(
            "Ningún tramo cumple los filtros del panel lateral; se permite la evaluación manual."
        )
        filtered = None

# --- KPIs de negocio (parte superior de la interfaz) -------------------------
# Se recalculan con los filtros del panel lateral: describen siempre la vista
# actual de la red sobre los agregados 2023-2025 del Gold versionado.
if filtered is not None:
    st.subheader("Indicadores de la red")
    st.caption(
        "Principales cifras de negocio de la vista actual (respeta los filtros "
        "del panel lateral), calculadas sobre los agregados 2023-2025 del Gold "
        "versionado."
    )
    total_acc = int(filtered["total_accidentes"].sum())
    total_vic = int(filtered["total_victimas"].sum())
    acc_anual = float(filtered["promedio_anual_acc"].sum())
    # `vulnerabilidad` es opcional en el Gold (load_segments no la exige).
    criticos = (
        int((filtered["vulnerabilidad"] == "Alto").sum())
        if "vulnerabilidad" in filtered.columns
        else 0
    )
    nocturno = (
        float((filtered["pct_nocturno"] * filtered["total_accidentes"]).sum() / total_acc)
        if total_acc
        else 0.0
    )
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric(
        "Tramos",
        fmt_es(len(filtered)),
        delta=f"{len(filtered) / len(segments):.0%} de la red",
        delta_color="off",
        help="Tramos que pasan los filtros del panel lateral, sobre el total de la red.",
    )
    k2.metric(
        "Accidentes 2023-2025",
        fmt_es(total_acc),
        help="Accidentes acumulados de todos los tramos de la vista.",
    )
    k3.metric(
        "Víctimas",
        fmt_es(total_vic),
        help="Víctimas (heridos + fallecidos) acumuladas en la vista.",
    )
    k4.metric(
        "Accidentes / año",
        fmt_es(acc_anual, decimals=1),
        help="Media anual de accidentes de los tramos de la vista (2023-2025).",
    )
    k5.metric(
        "Tramos críticos (Alto)",
        fmt_es(criticos),
        delta=f"{criticos / len(filtered):.0%} de la vista",
        delta_color="off",
        help="Tramos con clase de vulnerabilidad Alta en la vista actual.",
    )
    k6.metric(
        "% accidentes nocturnos",
        f"{nocturno:.0%}",
        help="Proporción de accidentes nocturnos, ponderada por accidentes de cada tramo.",
    )

# --- Mapa real sobre OpenStreetMap (trazados OSM + hitos km interpolados) ----
# Un punto por tramo coloreado por clase, sobre el trazado real de la vía.
# Los datos se generan con scripts/fetch_geo_data.py y viven en data/geo/.
if filtered is not None:
    geo_coords, _ = load_geo()
    if not geo_coords:
        st.info(
            "Mapa real no disponible: faltan los datos de `data/geo/`. "
            "Se generan con `python scripts/fetch_geo_data.py` (OpenStreetMap)."
        )
    else:
        st.subheader("Mapa real de la red (OpenStreetMap)")
        st.caption(
            "Un punto por tramo coloreado por su clase de vulnerabilidad, situado "
            "sobre el trazado real de la vía (OpenStreetMap). Elige una carretera "
            "concreta o recorre el top-20 por volumen de accidentes."
        )
        vista_todo = preparar_mapa(filtered)
        # Sólo los tramos de carreteras con hitos kilométricos en OpenStreetMap
        # pueden situarse en el mapa; el resto se pinta en el esquemático.
        vista_geo = vista_todo[vista_todo["tramo_id"].isin(geo_coords)]
        if vista_geo.empty:
            st.info(
                "Ningún tramo del filtro actual tiene coordenada en `data/geo/` "
                "(no todas las carreteras tienen hitos kilométricos en "
                "OpenStreetMap). Usa el mapa esquemático de abajo o cambia el filtro."
            )
        else:
            road_options = ["Top 20 por volumen de accidentes", *sorted(vista_geo["carretera"])]
            road_sel = st.selectbox(
                "Carretera del mapa real", options=road_options, key="mapa_real_carretera"
            )
            if road_sel == road_options[0]:
                # Top-20 sobre toda la vista: se dibujan también los trazados de
                # las carreteras principales que todavía no tienen punto situado.
                refs_visibles = set(
                    vista_todo.groupby("carretera")["total_accidentes"]
                    .sum()
                    .sort_values(ascending=False)
                    .head(20)
                    .index
                )
            else:
                refs_visibles = {road_sel}
            vista_geo = vista_geo[vista_geo["carretera"].isin(refs_visibles)]

            puntos = [
                (row.tramo_id, row.vulnerabilidad, row.score_vulnerabilidad,
                 int(row.total_accidentes), row.Tramo)
                for row in vista_geo.itertuples()
            ]
            if not puntos:
                st.info("Ningún tramo de la vista actual tiene coordenadas en data/geo.")
            else:
                mapa_real, pintados = construir_mapa_real(
                    tuple(puntos), tuple(sorted(refs_visibles))
                )
                st.markdown(
                    f'<span style="color:{CLASE_COLOR["Alto"]}">●</span> Alto&nbsp;&nbsp;&nbsp;'
                    f'<span style="color:{CLASE_COLOR["Medio"]}">●</span> Medio&nbsp;&nbsp;&nbsp;'
                    f'<span style="color:{CLASE_COLOR["Bajo"]}">●</span> Bajo'
                    "&nbsp;&nbsp;·&nbsp;&nbsp;línea gris: trazado de la vía (OSM)",
                    unsafe_allow_html=True,
                )
                # returned_objects=[]: el zoom/pan NO devuelve estado a
                # Streamlit, así que no se lanza un rerun completo (que
                # reconstruía el mapa entero) en cada interacción.
                st_folium(
                    mapa_real,
                    height=520,
                    use_container_width=True,
                    key="mapa_real",
                    returned_objects=[],
                )
                st.caption(
                    f"{pintados} de "
                    f"{len(vista_todo[vista_todo['carretera'].isin(refs_visibles)])} "
                    "tramos de la vista situados en el mapa · la posición de cada "
                    "tramo es una interpolación aproximada entre hitos kilométricos de "
                    "OpenStreetMap · trazados © colaboradores de OpenStreetMap (ODbL) · "
                    "regenerar con `python scripts/fetch_geo_data.py`."
                )

# --- A1: ranking de tramos críticos (justo debajo del mapa real) -------------
# Tabla explícita: etiquetas en español, score con 3 decimales, proporción
# nocturna como porcentaje y tres cifras de contexto sobre la vista actual.
if filtered is not None:
    st.subheader("Ranking de tramos críticos")
    st.caption(
        "Tramos ordenados por su **score de vulnerabilidad** (de 0 a 1; cuanto "
        "mayor, más crítico) según los agregados 2023-2025 del Gold versionado. "
        "Filtra desde la barra lateral o cambia el número de filas."
    )
    top_n = st.selectbox(
        "Tramos a mostrar",
        options=[10, 25, 50, 100],
        index=0,
        help="Ordenados por score_vulnerabilidad (de mayor a menor).",
    )
    ranking = filtered.sort_values(
        ["score_vulnerabilidad", "total_accidentes"], ascending=[False, False]
    ).head(top_n)
    # Tres cifras de contexto para leer la tabla de un vistazo
    kpi_tramos, kpi_accidentes, kpi_score = st.columns(3)
    kpi_tramos.metric("Tramos en la vista", len(ranking))
    kpi_accidentes.metric(
        "Accidentes acumulados", int(ranking["total_accidentes"].sum())
    )
    kpi_score.metric("Score máximo", f"{ranking['score_vulnerabilidad'].max():.3f}")
    # La primera columna es el localizador legible (BU-120 · km 0-10); el resto
    # se renombra a etiquetas explícitas de cara a quien no conozca el Gold.
    rank_view = (
        ranking.assign(Tramo=tramo_label(ranking))
        .rename(columns=RANKING_LABELS)
        [["Tramo", *RANKING_LABELS.values()]]
    )
    st.dataframe(
        rank_view.reset_index(drop=True),
        hide_index=True,
        column_config={
            "Tramo": st.column_config.TextColumn(
                "Tramo",
                help="Localizador legible: carretera · km inicio-fin (ej. N-234 · km 460-470).",
            ),
            "Score (0-1)": st.column_config.NumberColumn(
                "Score (0-1)",
                format="%.3f",
                help="Índice de vulnerabilidad de 0 a 1 (terciles del notebook 03); "
                "a mayor score, más crítico el tramo.",
            ),
            "Accidentes 2023-2025": st.column_config.NumberColumn(
                "Accidentes 2023-2025", format="%d"
            ),
            "% nocturno": st.column_config.NumberColumn(
                "% nocturno",
                format="percent",
                help="Proporción de accidentes ocurridos en horario nocturno.",
            ),
            "Clase": st.column_config.TextColumn(
                "Clase",
                help="Alto (rojo), Medio (ámbar), Bajo (verde): la misma "
                "codificación de colores que en los dos mapas.",
            ),
        },
    )
    with st.expander("Gráfica de barras del ranking (top 20)"):
        barras = (
            alt.Chart(rank_view.head(20))
            .mark_bar()
            .encode(
                x=alt.X(
                    "Score (0-1):Q",
                    title="score de vulnerabilidad",
                    scale=alt.Scale(zero=True),
                ),
                y=alt.Y("Tramo:N", title=None, sort="-x"),
                color=alt.Color(
                    "Clase:N",
                    title="Clase",
                    scale=alt.Scale(
                        domain=["Bajo", "Medio", "Alto"],
                        range=["#2e7d32", "#f9a825", "#c62828"],
                    ),
                ),
                tooltip=[
                    alt.Tooltip("Tramo", title="Tramo"),
                    alt.Tooltip("Clase", title="Clase"),
                    alt.Tooltip("Score (0-1):Q", title="Score", format=".3f"),
                    alt.Tooltip("Accidentes 2023-2025:Q", title="Accidentes"),
                    alt.Tooltip("% nocturno:Q", title="% nocturno", format=".0%"),
                ],
            )
            .properties(height=max(180, min(len(rank_view), 20) * 26))
        )
        st.altair_chart(barras, width="stretch")
        st.caption(
            f"Top 20 del ranking; la tabla muestra los {top_n} filas seleccionadas."
        )
    st.caption(
        "El score va de 0 a 1 y se calculó en el notebook 03 (índice por terciles "
        "sobre los agregados 2023-2025)."
    )

# --- A3: mapa esquemático de la red (Altair, sin dependencias nuevas) -------
# Cada carretera es una línea horizontal; cada tramo un segmento entre sus km
# (parseados del tramo_id, p. ej. N234_KM460_470 → 460-470) coloreado por clase.
if filtered is not None:
    st.subheader("Mapa esquemático de la red")
    mapa = preparar_mapa(filtered)
    if mapa.empty:
        st.info("Ningún tramo del filtro actual tiene kilómetro parseable.")
    else:
        road_options = ["Top 20 por volumen de accidentes", *sorted(mapa["carretera"].unique())]
        road_sel = st.selectbox("Carretera del mapa", options=road_options, key="mapa_carretera")
        if road_sel == road_options[0]:
            top = (
                mapa.groupby("carretera")["total_accidentes"]
                .sum()
                .sort_values(ascending=False)
                .head(20)
                .index
            )
            view = mapa[mapa["carretera"].isin(top)]
        else:
            view = mapa[mapa["carretera"] == road_sel]
        # Orden de las carreteras: de mayor a menor score medio
        order = (
            view.groupby("carretera")["score_vulnerabilidad"]
            .mean()
            .sort_values(ascending=False)
            .index.tolist()
        )
        chart = (
            alt.Chart(view)
            .mark_bar()
            .encode(
                x=alt.X("km_inicio:Q", title="kilómetro", scale=alt.Scale(zero=True)),
                x2="km_fin:Q",
                y=alt.Y("carretera:N", title=None, sort=order),
                color=alt.Color(
                    "vulnerabilidad:N",
                    title="Vulnerabilidad",
                    scale=alt.Scale(
                        domain=["Bajo", "Medio", "Alto"],
                        range=["#2e7d32", "#f9a825", "#c62828"],
                    ),
                ),
                tooltip=[
                    alt.Tooltip("Tramo", title="Tramo"),
                    alt.Tooltip("km_inicio:Q", title="Desde km"),
                    alt.Tooltip("km_fin:Q", title="Hasta km"),
                    alt.Tooltip("vulnerabilidad", title="Clase"),
                    alt.Tooltip("score_vulnerabilidad:Q", title="Score", format=".3f"),
                    alt.Tooltip("total_accidentes:Q", title="Accidentes"),
                ],
            )
            .properties(height=max(160, len(order) * 26))
        )
        st.altair_chart(chart)
        st.caption(
            f"{len(view)} tramos en {len(order)} carreteras · respeta los filtros del panel "
            "lateral · complementa el mapa real de OpenStreetMap con las 348 carreteras "
            "de la red (sólo las principales tienen trazado descargado)."
        )

# --- Evaluador puntual: precarga el tramo elegido desde el Gold -------------
defaults: dict[str, float] = {}
selected_tramo = None

if filtered is not None:
    label_map = dict(zip(filtered["tramo_id"], tramo_label(filtered)))
    selected_tramo = st.selectbox(
        "Tramo de la red",
        options=filtered["tramo_id"].tolist(),
        format_func=lambda tid: label_map.get(tid, tid),
        index=0,
        help="Precarga los agregados del tramo desde el Gold versionado (respeta los filtros).",
    )
    row = segments.loc[segments["tramo_id"] == selected_tramo].iloc[0]
    defaults = {field: float(row[field]) for field, _ in [*COUNT_FIELDS, *RATIO_FIELDS]}
elif segments is None:
    st.info(
        "No se encontró `data/gold/accidentalidad_burgos_gold.csv`; "
        "introduce los agregados del tramo a mano."
    )

tramo_id = st.text_input("Identificador del tramo", value=selected_tramo or "TR-000")

count_columns = st.columns(len(COUNT_FIELDS))
values: dict[str, float] = {}
for column, (field, label) in zip(count_columns, COUNT_FIELDS):
    default = defaults.get(field, 0.0)
    values[field] = column.number_input(
        label,
        min_value=0.0,
        value=default,
        key=f"{field}_{selected_tramo or 'manual'}",
    )

ratio_columns = st.columns(len(RATIO_FIELDS))
for column, (field, label) in zip(ratio_columns, RATIO_FIELDS):
    default = defaults.get(field, 0.0)
    values[field] = column.slider(
        label,
        min_value=0.0,
        max_value=1.0,
        value=min(max(default, 0.0), 1.0),
        key=f"{field}_{selected_tramo or 'manual'}",
    )

payload = {"tramo_id": tramo_id, **values}

if st.button("Evaluar vulnerabilidad", type="primary"):
    try:
        response = requests.post(f"{api_url}/predict", json=payload, timeout=15)
        response.raise_for_status()
        result = response.json()
        st.subheader(f"Vulnerabilidad: {result['vulnerability_class']}")
        st.caption(f"Modelo: `{result['model_uri']}`")
        st.bar_chart(pd.Series(result["probabilities"], name="probabilidad"))
        with st.expander("Respuesta completa"):
            st.json(result)
    except requests.RequestException as error:
        st.error(f"No se pudo obtener la predicción: {error}")

with st.expander("Payload enviado a la API"):
    st.json(payload)
