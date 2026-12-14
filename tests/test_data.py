from pathlib import Path

import pandas as pd
import pytest

from acciguard.data.pipeline import extract_bronze, load_gold, transform_silver


def test_bronze_is_immutable(tmp_path: Path):
    source = tmp_path / "source.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    bronze = extract_bronze(source, tmp_path / "bronze")
    assert extract_bronze(source, tmp_path / "bronze") == bronze

    source.write_text("a\n2\n", encoding="utf-8")
    with pytest.raises(FileExistsError, match="inmutable"):
        extract_bronze(source, tmp_path / "bronze")


def test_silver_deduplicates_and_gold_checks_contract(tmp_path: Path):
    source = tmp_path / "events.csv"
    pd.DataFrame(
        [
            {
                "segment_id": "A1",
                "event_datetime": "2024-01-01T22:00:00",
                "weather_phenomenon": "Nieve",
                "visibility_m": 100,
                "precipitation_mm": 4,
                "temperature_c": -2,
                "traffic_volume": 1000,
                "accident_count": 1,
                "vulnerability_class": "Alto",
            }
        ]
        * 2
    ).to_csv(source, index=False)
    silver = transform_silver(source, tmp_path / "silver")
    assert len(pd.read_csv(silver)) == 1
    gold = load_gold(silver, tmp_path / "gold")
    assert gold.name == "acciguard_training.csv"
