from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pandas as pd

#: Contrato Gold del caso de uso: una fila por tramo de la red de Burgos.
GOLD_COLUMNS = {
    "tramo_id",
    "carretera",
    "tipo_via",
    "titularidad_via",
    "total_accidentes",
    "promedio_anual_acc",
    "pct_nocturno",
    "pct_cinegetico",
    "pct_corzo",
    "pct_jabali",
    "pct_meses_criticos",
    "total_victimas",
    "pct_victimas",
    "score_vulnerabilidad",
    "vulnerabilidad",
}

TARGET_COLUMN = "vulnerabilidad"
ID_COLUMN = "tramo_id"
CLASSES = ("Alto", "Medio", "Bajo")
#: Proporciones que, por definición, deben vivir en el intervalo [0, 1].
RATIO_COLUMNS = (
    "pct_nocturno",
    "pct_cinegetico",
    "pct_corzo",
    "pct_jabali",
    "pct_meses_criticos",
    "pct_victimas",
)
#: Contadores que no pueden ser negativos.
COUNT_COLUMNS = ("total_accidentes", "promedio_anual_acc", "total_victimas")


#: Extensiones de texto cuyo hash se calcula sobre finales de línea normalizados
#: a LF, para que el resultado sea idéntico en Windows (CRLF) y en Linux (LF).
TEXT_EXTENSIONS = {".csv"}


def sha256_file(path: Path) -> str:
    """SHA-256 del fichero.

    Los CSV se han normalizado antes de hashear: Git convierte CRLF→LF al
    versionar, de modo que hashear los bytes tal cual haría fallar la
    integridad del manifiesto según la plataforma desde la que se ejecute.
    """
    payload = path.read_bytes()
    if path.suffix.lower() in TEXT_EXTENSIONS:
        payload = payload.replace(b"\r\n", b"\n")
    return hashlib.sha256(payload).hexdigest()


def extract_bronze(source: str | Path, destination: str | Path) -> Path:
    """Copia el fichero de origen de forma inmutable y verifica colisiones."""
    source_path = Path(source)
    if not source_path.is_file():
        raise FileNotFoundError(f"No existe la fuente de datos: {source_path}")

    bronze_dir = Path(destination)
    bronze_dir.mkdir(parents=True, exist_ok=True)
    target = bronze_dir / source_path.name
    if target.exists():
        if sha256_file(target) != sha256_file(source_path):
            raise FileExistsError(
                f"Bronze es inmutable y {target} ya existe con otro contenido; "
                "ingiera la nueva versión en una ruta versionada."
            )
        return target

    shutil.copy2(source_path, target)
    return target


def transform_silver(source: str | Path, destination: str | Path) -> Path:
    """Normaliza nombres, elimina filas totalmente vacías y duplicados exactos."""
    source_path = Path(source)
    frame = pd.read_csv(source_path)
    frame.columns = [str(column).strip().lower() for column in frame.columns]
    frame = frame.dropna(how="all").drop_duplicates()

    target_dir = Path(destination)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{source_path.stem}_clean.csv"
    frame.to_csv(target, index=False)
    return target


def validate_gold(frame: pd.DataFrame) -> None:
    """Valida esquema, unicidad, rangos e integridad del dataset Gold."""
    missing = GOLD_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Gold no cumple el contrato; faltan columnas: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Gold no puede estar vacío")

    if frame[ID_COLUMN].isna().any():
        raise ValueError(f"{ID_COLUMN} contiene valores nulos")
    duplicated = frame.loc[frame[ID_COLUMN].duplicated(), ID_COLUMN].unique()
    if len(duplicated):
        raise ValueError(f"{ID_COLUMN} debe ser único; duplicados: {sorted(duplicated)[:5]}")

    if frame[TARGET_COLUMN].isna().any():
        raise ValueError(f"{TARGET_COLUMN} contiene valores nulos")
    unexpected = set(frame[TARGET_COLUMN].dropna().astype(str)) - set(CLASSES)
    if unexpected:
        raise ValueError(f"Clases de vulnerabilidad no reconocidas: {sorted(unexpected)}")
    if set(frame[TARGET_COLUMN].astype(str)) != set(CLASSES):
        ausentes = sorted(set(CLASSES) - set(frame[TARGET_COLUMN].astype(str)))
        raise ValueError(f"Gold debe contener las tres clases; faltan: {ausentes}")

    out_of_range = [
        column
        for column in RATIO_COLUMNS
        if ((frame[column] < 0) | (frame[column] > 1)).any()
    ]
    if out_of_range:
        raise ValueError(f"Proporciones fuera de [0, 1]: {sorted(out_of_range)}")

    negatives = [column for column in COUNT_COLUMNS if (frame[column] < 0).any()]
    if negatives:
        raise ValueError(f"Contadores negativos no permitidos: {sorted(negatives)}")


def load_gold(source: str | Path, destination: str | Path) -> Path:
    """Valida y publica a Gold un dataset integrado; no calcula features de modelado."""
    source_path = Path(source)
    frame = pd.read_csv(source_path)
    validate_gold(frame)

    target_dir = Path(destination)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "accidentalidad_burgos_gold.csv"
    frame.to_csv(target, index=False)
    return target
