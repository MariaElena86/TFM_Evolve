from pathlib import Path

import pandas as pd
import yaml


def _find_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / "config" / "files_config.yml").exists():
            return candidate
    return Path.cwd()


ROOT = _find_root(Path(__file__).resolve().parent)
DEFAULT_CONFIG = ROOT / "config" / "files_config.yml"


def load_files(year: int | str, config_path=DEFAULT_CONFIG) -> pd.DataFrame:
    """Lee la configuración de provincia y el año especificado, 
    filtra los accidentes y devuelve un DataFrame.
    """
    config_path = Path(config_path)
    if not config_path.is_absolute():
        rooted = ROOT / config_path
        config_path = rooted if rooted.exists() else Path.cwd() / config_path

    if not config_path.exists():
        raise FileNotFoundError(
            f"No se encontró la configuración: {config_path}\n"
            f"Raíz del proyecto detectada: {ROOT}"
        )

    # Leer configuración
    with open(config_path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    raw_dir = (ROOT / config["paths"]["raw"]).resolve()
    provincia = config["province"]["name"]
    cod_provincia = config["province"]["code"]

    # Buscar el documento correspondiente al año solicitado
    year_str = str(year)
    doc_encontrado = None
    for documento in config["files"]["accidentes"]:
        if str(documento["name"]) == year_str:
            doc_encontrado = documento
            break

    if not doc_encontrado:
        raise ValueError(f"No se encontró configuración para el año {year} en {config_path}")

    # Construir ruta del fichero
    fichero = raw_dir / doc_encontrado["file"]
    if not fichero.exists():
        raise FileNotFoundError(f"Archivo no encontrado: {fichero}")

    # Leer Excel (siempre la primera hoja)
    try:
        df = pd.read_excel(
            fichero,
            sheet_name=0
        )
    except ValueError as e:
        if "could not read properties" in str(e):
            raise ValueError(
                f"El fichero Excel '{fichero.name}' tiene un error en sus metadatos "
                "internos (XML corrupto). "
                "Prueba a abrirlo y guardarlo de nuevo en Excel para corregirlo."
            ) from e
        raise

    print(f"Dimensiones originales: {df.shape}")

    # Detectar columna de provincia según las columnas disponibles
    if "COD_PROVINCIA" in df.columns:
        col_prov = "COD_PROVINCIA"
    elif "PROVINCIA_1F" in df.columns:
        col_prov = "PROVINCIA_1F"
    else:
        raise KeyError(
            f"{fichero.name} no tiene ninguna columna de provincia reconocida "
            "('COD_PROVINCIA' o 'PROVINCIA_1F'). "
            f"Columnas disponibles: {list(df.columns)}"
        )

    # Filtrar provincia
    df_filtrado = df[df[col_prov] == cod_provincia].copy()
    if df_filtrado.empty:
        print(f"Aviso: 0 filas para {provincia} (código {cod_provincia})")

    return df_filtrado


def save_file(df: pd.DataFrame, year: int | str, config_path=DEFAULT_CONFIG) -> Path:
    """Guarda un DataFrame procesado en la capa Bronze utilizando 
    la configuración de provincia y el año especificado.
    """
    config_path = Path(config_path)
    if not config_path.is_absolute():
        rooted = ROOT / config_path
        config_path = rooted if rooted.exists() else Path.cwd() / config_path

    if not config_path.exists():
        raise FileNotFoundError(
            f"No se encontró la configuración: {config_path}\n"
            f"Raíz del proyecto detectada: {ROOT}"
        )

    # Leer configuración
    with open(config_path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    bronze_dir = (ROOT / config["paths"]["bronze"]).resolve()
    bronze_dir.mkdir(parents=True, exist_ok=True)

    provincia = config["province"]["name"]
    year_str = str(year)

    doc_encontrado = None
    for documento in config["files"]["accidentes"]:
        if str(documento["name"]) == year_str:
            doc_encontrado = documento
            break

    if not doc_encontrado:
        raise ValueError(f"No se encontró configuración para el año {year} en {config_path}")

    nombre_salida = doc_encontrado["output"].format(
        province=provincia,
        year=year_str
    )
    destino = bronze_dir / nombre_salida

    df.to_csv(destino, index=False)
    print(f"Guardado en: {destino}")
    return destino
