"""Genera data/bronze/diccionario_datos_acc_animales.csv consolidando todas
las hojas del diccionario de datos Diccionario_Tabla_Acc_Animales-2025.xlsx."""
from pathlib import Path

import pandas as pd

ROOT = Path.cwd()
SRC = ROOT / "data/raw/Diccionario_Tabla_Acc_Animales-2025.xlsx"
OUT = ROOT / "data/bronze/diccionario_datos_acc_animales.csv"

xl = pd.ExcelFile(SRC)
filas = []

# --- Hojas de descripción de campos (Valor | Nombre campo | Descripción) ---
# Las filas de descripción sin "Nombre campo" continúan el texto del anterior.
for sh, tipo in [("INDICADORES", "INDICADOR"), ("TOTALIZADORES", "TOTALIZADOR")]:
    df = xl.parse(sh, header=None)
    actual = None
    for _, row in df.iloc[2:].iterrows():
        valor, campo, desc = row[0], row[1], row[2]
        if pd.notna(campo):
            actual = {
                "hoja_origen": sh,
                "tipo": tipo,
                "variable": str(campo).strip(),
                "valor": "" if pd.isna(valor) else str(valor).strip(),
                "etiqueta": "" if pd.isna(desc) else str(desc).strip(),
            }
            filas.append(actual)
        elif pd.notna(desc) and actual is not None:
            actual["etiqueta"] += " " + str(desc).strip()

# --- Hojas de dominio (Valor | Etiqueta) ---
dominios = [
    "MES_1F", "CCAA_1F", "PROVINCIA_1F", "COD_MUNICIPIO", "CARRETERA",
    "SENTIDO_1F", "TIPO_VIA_3F", "TITULARIDAD_VIA_2F", "TIPO_ANIMAL_1F",
    "TIPO_ANIMAL_2F",
]
for sh in dominios:
    df = xl.parse(sh, header=None)
    for _, row in df.iloc[2:].iterrows():
        valor, etiqueta = row[0], row[1]
        if pd.isna(valor) and pd.isna(etiqueta):
            continue
        if str(valor).strip() == "Valor":  # cabecera duplicada (COD_MUNICIPIO)
            continue
        filas.append({
            "hoja_origen": sh,
            "tipo": "DOMINIO",
            "variable": sh,
            "valor": "" if pd.isna(valor) else str(valor).strip(),
            "etiqueta": "" if pd.isna(etiqueta) else str(etiqueta).strip(),
        })

# --- Hoja KM (especificación de formato) ---
df = xl.parse("KM", header=None)
for _, row in df.iterrows():
    if str(row[0]).strip() == "Formato":
        filas.append({
            "hoja_origen": "KM",
            "tipo": "FORMATO",
            "variable": "KM",
            "valor": str(row[1]).strip(),
            "etiqueta": "Formato numérico del campo KM (coordenada kilométrica)",
        })

resultado = pd.DataFrame(
    filas, columns=["hoja_origen", "tipo", "variable", "valor", "etiqueta"]
)
OUT.parent.mkdir(parents=True, exist_ok=True)
resultado.to_csv(OUT, index=False, encoding="utf-8")

print(f"Filas generadas: {len(resultado)} -> {OUT}")
print()
print(resultado.groupby(["hoja_origen", "tipo"]).size().to_string())
