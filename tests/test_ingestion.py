from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from acciguard.data.ingestion import load_files, save_file

PROVINCE_CODE = 9


def make_raw_excel(raw_dir: Path, year: str) -> Path:
    """Excel sintético con las columnas que consume `load_files` (`PROVINCIA_1F`).

    Los ficheros de `data/raw` no se versionan (`.gitignore`), así que el test
    debe generar su propia fuente para poder ejecutarse en CI.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / f"ACC_ANIMALES_{year}.xlsx"
    pd.DataFrame(
        {
            "PROVINCIA_1F": [PROVINCE_CODE] * 5 + [47],
            "PROV_DESC": ["Burgos"] * 5 + ["Valladolid"],
            "FECHA": ["2023-01-14 20:30"] * 5 + ["2023-03-02 08:15"],
        }
    ).to_excel(path, index=False)
    return path


def write_config(tmp_path: Path, bronze_dir: Path, year: str = "2023") -> Path:
    """Configuración apuntando a un Raw sintético en `tmp_path` y a un Bronze temporal."""
    raw_dir = tmp_path / "raw"
    make_raw_excel(raw_dir, year)
    config = tmp_path / "files_config.yml"
    config.write_text(
        "paths:\n"
        f'  raw: "{raw_dir.as_posix()}"\n'
        f'  bronze: "{bronze_dir.as_posix()}"\n'
        "province:\n"
        '  name: "burgos"\n'
        f"  code: {PROVINCE_CODE}\n"
        "files:\n"
        "  accidentes:\n"
        f'    - name: "{year}"\n'
        f'      file: "ACC_ANIMALES_{year}.xlsx"\n'
        '      output: "ACC_ANIMALES_{province}_{year}_raw.csv"\n'
        "      sheet_name: 0\n",
        encoding="utf-8",
    )
    return config


def test_load_files_filters_only_the_configured_province(tmp_path: Path):
    config = write_config(tmp_path, tmp_path / "bronze")

    frame = load_files("2023", config_path=config)

    assert not frame.empty
    assert set(frame["PROVINCIA_1F"].unique()) == {PROVINCE_CODE}


def test_save_file_writes_the_bronze_artifact(tmp_path: Path):
    bronze_dir = tmp_path / "bronze"
    config = write_config(tmp_path, bronze_dir)
    frame = load_files("2023", config_path=config)

    output = save_file(frame.head(5), "2023", config_path=config)

    assert output.parent == bronze_dir.resolve()
    assert output.name == "ACC_ANIMALES_burgos_2023_raw.csv"
    assert len(pd.read_csv(output)) == 5


def test_load_files_rejects_an_unconfigured_year(tmp_path: Path):
    config = write_config(tmp_path, tmp_path / "bronze", year="2023")
    with pytest.raises(ValueError, match="2019"):
        load_files("2019", config_path=config)


def test_missing_config_raises_a_clear_error(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="configuración"):
        load_files("2023", config_path=tmp_path / "no_existe.yml")
