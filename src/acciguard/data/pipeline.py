from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pandas as pd

GOLD_COLUMNS = {
    "segment_id",
    "event_datetime",
    "weather_phenomenon",
    "visibility_m",
    "precipitation_mm",
    "temperature_c",
    "traffic_volume",
    "accident_count",
    "vulnerability_class",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
    missing = GOLD_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Gold no cumple el contrato; faltan columnas: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Gold no puede estar vacío")
    if frame["vulnerability_class"].isna().any():
        raise ValueError("vulnerability_class contiene valores nulos")
    unexpected = set(frame["vulnerability_class"].dropna().astype(str)) - {
        "Alto",
        "Medio",
        "Bajo",
    }
    if unexpected:
        raise ValueError(f"Clases de vulnerabilidad no reconocidas: {sorted(unexpected)}")


def load_gold(source: str | Path, destination: str | Path) -> Path:
    """Valida y publica el dataset integrado; no calcula features de modelado."""
    source_path = Path(source)
    frame = pd.read_csv(source_path)
    validate_gold(frame)

    target_dir = Path(destination)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "acciguard_training.csv"
    frame.to_csv(target, index=False)
    return target
