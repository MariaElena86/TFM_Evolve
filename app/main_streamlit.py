import os
from pathlib import Path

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


segments = load_segments()
defaults: dict[str, float] = {}
selected_tramo = None

if segments is not None:
    selected_tramo = st.selectbox(
        "Tramo de la red",
        options=segments["tramo_id"].tolist(),
        index=0,
        help="Precarga los agregados del tramo desde el Gold versionado.",
    )
    row = segments.loc[segments["tramo_id"] == selected_tramo].iloc[0]
    defaults = {field: float(row[field]) for field, _ in [*COUNT_FIELDS, *RATIO_FIELDS]}
else:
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
