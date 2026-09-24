"""Regression tests for DatasetManager (offline, no business-logic changes)."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data_handler import DatasetManager

_DEFAULT_SUBSET_COLUMNS = [
    "DATE",
    "PSTAT",
    "T",
    "UABS",
    "U",
    "TD",
    "GLO",
    "DIR",
    "DIF",
    "N",
    "INFRAR",
    "DD",
    "FF",
    "RR1",
]


def test_create_subset_keeps_available_columns(dataset_manager: DatasetManager) -> None:
    original_columns = list(dataset_manager.data.columns)
    subset = dataset_manager.create_subset()
    assert list(subset.data.columns) == _DEFAULT_SUBSET_COLUMNS
    # Source columns unchanged (no unexpected mutation of column set).
    assert list(dataset_manager.data.columns) == original_columns


def test_create_subset_parses_date(dataset_manager: DatasetManager) -> None:
    subset = dataset_manager.create_subset()
    assert pd.api.types.is_datetime64_any_dtype(subset.data["DATE"])
    assert subset.data["DATE"].iloc[0] == pd.Timestamp("2020-01-01 00:00:00")


def test_create_subset_does_not_mutate_source_values(
    dataset_manager: DatasetManager,
) -> None:
    before = dataset_manager.data.copy(deep=True)
    _ = dataset_manager.create_subset()
    pd.testing.assert_frame_equal(dataset_manager.data, before)


def test_create_subset_skips_absent_column(
    dataset_manager: DatasetManager, caplog: pytest.LogCaptureFixture
) -> None:
    columns = ["DATE", "T", "COLUMN_DOES_NOT_EXIST"]
    with caplog.at_level("WARNING"):
        subset = dataset_manager.create_subset(columns=columns)
    assert "COLUMN_DOES_NOT_EXIST" in caplog.text
    assert list(subset.data.columns) == ["DATE", "T"]
    assert pd.api.types.is_datetime64_any_dtype(subset.data["DATE"])


def test_create_subset_raises_when_no_requested_columns_exist(
    dataset_manager: DatasetManager,
) -> None:
    with pytest.raises(ValueError, match="No requested columns are present"):
        dataset_manager.create_subset(columns=["FOO", "BAR"])


def test_check_quality_missing_percentage() -> None:
    df = pd.DataFrame(
        {
            "A": [1.0, np.nan, 3.0, 4.0],
            "B": [1.0, 2.0, 3.0, 4.0],
        }
    )
    mgr = DatasetManager(df)
    pct = mgr.check_quality()
    assert pct["A"] == pytest.approx(25.0)
    assert pct["B"] == pytest.approx(0.0)


def test_list_parameters(dataset_manager: DatasetManager) -> None:
    assert dataset_manager.list_parameters() == list(dataset_manager.data.columns)


def test_basic_statistics_smoke(subset_manager: DatasetManager) -> None:
    stats = subset_manager.basic_statistics()
    assert isinstance(stats, pd.DataFrame)
    assert "T" in stats.columns
    assert "mean" in stats.index


def test_add_quality_flags(subset_manager: DatasetManager) -> None:
    n = len(subset_manager.data)
    flags_t = pd.Series([""] * n, index=subset_manager.data.index)
    flags_t.iloc[0] = "MISSING"
    flags_rr1 = pd.Series([""] * n, index=subset_manager.data.index)
    flags_rr1.iloc[1] = "ABSURD"
    all_checks = {
        "T": {"flags": flags_t},
        "RR1": {"flags": flags_rr1},
    }
    subset_manager.add_quality_flags(all_checks)
    assert "FLAG_T" in subset_manager.data.columns
    assert "FLAG_RR1" in subset_manager.data.columns
    assert subset_manager.data["FLAG_T"].iloc[0] == "MISSING"
    assert subset_manager.data["FLAG_RR1"].iloc[1] == "ABSURD"


def test_save_subset_as_csv(
    subset_manager: DatasetManager, station_info: pd.DataFrame, tmp_path: Path
) -> None:
    subset_manager.save_subset_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2020,
        end_year=2020,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    out = tmp_path / "RAW_DATA_99999001_STATION-TEST_2020-2020.csv"
    assert out.is_file()
    text = out.read_text(encoding="utf-8")
    lines = text.splitlines()
    meta = [ln for ln in lines if ln.startswith("#")]
    assert meta, "Expected #-prefixed station metadata lines"
    assert any("ID" in ln and "99999001" in ln for ln in meta)
    assert any("Name" in ln and "STATION-TEST" in ln for ln in meta)
    # Data header follows metadata comments.
    first_data_line = next(ln for ln in lines if not ln.startswith("#"))
    assert first_data_line.startswith("DATE")
    body = pd.read_csv(out, comment="#")
    assert len(body) == len(subset_manager.data)
    assert "T" in body.columns


def test_delete_temporary_csvs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    order_ids = ["abc123", "def456"]
    for oid in order_ids:
        path = Path(f"command_{oid}_RAW_DATA.csv")
        path.write_text("DATE;T\n2020010100;1.0\n", encoding="utf-8")
        assert path.is_file()
    # Unrelated file must not be deleted.
    keep = Path("keep_me.csv")
    keep.write_text("x", encoding="utf-8")

    DatasetManager.delete_temporary_csvs(order_ids)

    for oid in order_ids:
        assert not Path(f"command_{oid}_RAW_DATA.csv").exists()
    assert keep.is_file()
    # Missing files are silently skipped.
    DatasetManager.delete_temporary_csvs(["does-not-exist"])
