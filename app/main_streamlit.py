import os
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="AcciGuard Burgos", page_icon="🚧", layout="wide")
st.title("AcciGuard Burgos")
st.caption("Apoyo a la priorización preventiva; no sustituye el criterio del Centro de Control.")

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
RANKING_COLUMNS = [
    "tramo_id",
    "carretera",
    "tipo_via",
    "vulnerabilidad",
    "score_vulnerabilidad",
    "total_accidentes",
    "pct_nocturno",
]


def load_segments() -> pd.DataFrame | None:
    """Carga el Gold versionado para precargar los agregados de cada tramo."""
    if not gold_path.is_file():
        return None
    try:
        frame = pd.read_csv(gold_path)
    except (OSError, pd.errors.ParserError):
        return None
    required = {"tramo_id", *(field for field, _ in COUNT_FIELDS), *(f for f, _ in RATIO_FIELDS)}
    if not required.issubset(frame.columns):
        return None
    return frame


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

# --- A1: ranking de tramos críticos (se ordena por el score del Gold) -------
if filtered is not None:
    st.subheader("Ranking de tramos críticos")
    top_n = st.selectbox(
        "Tramos a mostrar",
        options=[10, 25, 50, 100],
        index=0,
        help="Ordenados por score_vulnerabilidad (de mayor a menor).",
    )
    ranking = filtered.sort_values(
        ["score_vulnerabilidad", "total_accidentes"], ascending=[False, False]
    ).head(top_n)
    st.dataframe(
        ranking[RANKING_COLUMNS].reset_index(drop=True),
        hide_index=True,
    )
    st.bar_chart(ranking.set_index("tramo_id")["score_vulnerabilidad"])
    st.caption(
        "El score va de 0 a 1 y se calculó en el notebook 03 (índice por terciles "
        "sobre los agregados 2023-2025)."
    )

# --- A3: mapa esquemático de la red (Altair, sin dependencias nuevas) -------
# Cada carretera es una línea horizontal; cada tramo un segmento entre sus km
# (parseados del tramo_id, p. ej. N234_KM460_470 → 460-470) coloreado por clase.
if filtered is not None:
    st.subheader("Mapa esquemático de la red")
    kms = filtered["tramo_id"].str.extract(r"_KM(\d+)_(\d+)$")
    mapa = filtered.assign(km_inicio=kms[0], km_fin=kms[1]).dropna(
        subset=["km_inicio", "km_fin"]
    )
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
                    alt.Tooltip("tramo_id", title="Tramo"),
                    alt.Tooltip("carretera", title="Carretera"),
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
            "lateral · la cartografía geográfica real (trazados IGN) queda como mejora futura."
        )

# --- Evaluador puntual: precarga el tramo elegido desde el Gold -------------
defaults: dict[str, float] = {}
selected_tramo = None

if filtered is not None:
    selected_tramo = st.selectbox(
        "Tramo de la red",
        options=filtered["tramo_id"].tolist(),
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
