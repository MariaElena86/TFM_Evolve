import os
from datetime import date, time

import requests
import streamlit as st

st.set_page_config(page_title="AcciGuard Burgos", page_icon="🚧", layout="wide")
st.title("AcciGuard Burgos")
st.caption("Apoyo a la priorización preventiva; no sustituye el criterio del Centro de Control.")

api_url = os.getenv("API_URL", "http://api:8000")
with st.form("road-condition"):
    segment_id = st.text_input("Identificador del tramo")
    col1, col2 = st.columns(2)
    with col1:
        event_date = st.date_input("Fecha", value=date.today())
        phenomenon = st.selectbox("Fenómeno", ["Nieve", "Niebla", "Lluvia"])
        visibility = st.number_input("Visibilidad (m)", min_value=0.0, value=5000.0)
    with col2:
        event_time = st.time_input("Hora local", value=time(12, 0))
        precipitation = st.number_input("Precipitación (mm/h)", min_value=0.0, value=0.0)
        temperature = st.number_input("Temperatura (°C)", value=10.0)
    submitted = st.form_submit_button("Evaluar vulnerabilidad")

if submitted:
    payload = {
        "segment_id": segment_id,
        "event_datetime": f"{event_date.isoformat()}T{event_time.isoformat()}",
        "weather_phenomenon": phenomenon,
        "visibility_m": visibility,
        "precipitation_mm": precipitation,
        "temperature_c": temperature,
    }
    try:
        response = requests.post(f"{api_url}/predict", json=payload, timeout=15)
        response.raise_for_status()
        result = response.json()
        st.subheader(f"Vulnerabilidad: {result['vulnerability_class']}")
        st.json(result["probabilities"])
    except requests.RequestException as error:
        st.error(f"No se pudo obtener la predicción: {error}")
