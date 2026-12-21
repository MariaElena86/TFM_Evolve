from pathlib import Path

import pandas as pd
import pytest

from acciguard.data.pipeline import (
    GOLD_COLUMNS,
    TARGET_COLUMN,
    extract_bronze,
    load_gold,
    sha256_file,
    transform_silver,
    validate_gold,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLD_DATASET = REPO_ROOT / "data" / "gold" / "accidentalidad_burgos_gold.csv"
MANIFEST = REPO_ROOT / "data" / "manifest.sha256"


def test_bronze_is_immutable(tmp_path: Path):
    source = tmp_path / "source.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    bronze = extract_bronze(source, tmp_path / "bronze")
    assert extract_bronze(source, tmp_path / "bronze") == bronze

    source.write_text("a\n2\n", encoding="utf-8")
    with pytest.raises(FileExistsError, match="inmutable"):
        extract_bronze(source, tmp_path / "bronze")


def test_silver_deduplicates_and_gold_checks_contract(tmp_path: Path, gold_frame: pd.DataFrame):
    source = tmp_path / "events.csv"
    pd.concat([gold_frame, gold_frame]).to_csv(source, index=False)
    silver = transform_silver(source, tmp_path / "silver")
    assert len(pd.read_csv(silver)) == len(gold_frame)

    gold = load_gold(silver, tmp_path / "gold")
    assert gold.name == "accidentalidad_burgos_gold.csv"
    published = pd.read_csv(gold)
    assert set(published.columns) == set(GOLD_COLUMNS)
    assert published[TARGET_COLUMN].notna().all()


def test_gold_contract_rejects_duplicate_segments(gold_frame: pd.DataFrame):
    broken = pd.concat([gold_frame, gold_frame.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="único"):
        validate_gold(broken)


def test_gold_contract_rejects_ratios_out_of_range(gold_frame: pd.DataFrame):
    broken = gold_frame.copy()
    broken.loc[0, "pct_nocturno"] = 1.5
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        validate_gold(broken)


def test_gold_contract_rejects_missing_class(gold_frame: pd.DataFrame):
    broken = gold_frame[gold_frame[TARGET_COLUMN] != "Alto"]
    with pytest.raises(ValueError, match="tres clases"):
        validate_gold(broken)


def test_gold_contract_rejects_negative_counters(gold_frame: pd.DataFrame):
    broken = gold_frame.copy()
    broken.loc[0, "total_victimas"] = -1
    with pytest.raises(ValueError, match="negativos"):
        validate_gold(broken)


def test_versioned_gold_dataset_is_present_and_valid():
    """Snapshot versionado: esquema, shape y rangos del Gold publicado."""
    assert GOLD_DATASET.is_file(), (
        "Falta data/gold/accidentalidad_burgos_gold.csv versionado en el repositorio"
    )
    frame = pd.read_csv(GOLD_DATASET)
    validate_gold(frame)
    assert set(frame.columns) == set(GOLD_COLUMNS)
    assert len(frame) == 622
    assert frame["tramo_id"].is_unique
    assert frame[TARGET_COLUMN].value_counts().to_dict() == {
        "Alto": 212,
        "Medio": 205,
        "Bajo": 205,
    }
    assert frame.isnull().sum().sum() == 0


def test_manifest_matches_versioned_data():
    """Integridad del versionado: los datos presentes coinciden con su hash.

    El manifiesto cubre todas las capas; sólo ``data/gold`` está versionado en
    Git, así que los ficheros ausentes (recuperables de la fuente DGT) se
    declaran como tales y los presentes se exigen idénticos al catálogo.
    """
    assert MANIFEST.is_file(), "Falta data/manifest.sha256"
    entries = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        digest, _, relative = line.partition("  ")
        entries[relative] = digest

    assert entries, "El manifiesto está vacío"
    assert "data/gold/accidentalidad_burgos_gold.csv" in entries, (
        "El Gold versionado debe figurar en el catálogo de integridad"
    )

    mismatches = []
    for relative, expected in entries.items():
        path = REPO_ROOT / relative
        if not path.is_file():
            continue
        if sha256_file(path) != expected:
            mismatches.append(f"hash distinto: {relative}")
    assert not mismatches, f"Datos alterados respecto al manifiesto: {mismatches}"

    gold_digest = sha256_file(GOLD_DATASET)
    assert entries["data/gold/accidentalidad_burgos_gold.csv"] == gold_digest


def test_generated_gold_is_reproducible(tmp_path: Path):
    """Regenerar Gold desde una fuente validada produce exactamente el mismo dataset."""
    if not GOLD_DATASET.is_file():
        pytest.skip("Gold versionado no disponible")
    regenerated_path = load_gold(GOLD_DATASET, tmp_path)
    regenerated = pd.read_csv(regenerated_path)
    published = pd.read_csv(GOLD_DATASET)
    pd.testing.assert_frame_equal(regenerated, published)


def test_smoke_fixture_matches_gold_contract():
    fixture = pd.read_csv(REPO_ROOT / "tests" / "fixtures" / "acciguard_smoke.csv")
    validate_gold(fixture)
    assert set(fixture.columns) == GOLD_COLUMNS
