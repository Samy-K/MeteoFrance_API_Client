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
    with pytest.raises(
        ValueError,
        match="Aucune des colonnes demandées n’est présente",
    ):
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
    before = subset_manager.data.copy(deep=True)
    subset_manager.save_subset_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2020,
        end_year=2020,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    out = tmp_path / "DONNEES_HORAIRES_99999001_STATION-TEST_2020-2020.csv"
    assert out.is_file()
    text = out.read_text(encoding="utf-8")
    lines = text.splitlines()
    meta = [ln for ln in lines if ln.startswith("#")]
    assert meta, "Expected #-prefixed station metadata lines"
    assert any("Identifiant" in ln and "99999001" in ln for ln in meta)
    assert any("Nom" in ln and "STATION-TEST" in ln for ln in meta)
    assert any("Date_debut" in ln for ln in meta)
    assert any("Date_fin" in ln for ln in meta)
    assert not any("StartDate" in ln or "EndDate" in ln for ln in meta)
    assert not any("#Name" in ln for ln in meta)
    # Data header follows metadata comments — French export columns.
    first_data_line = next(ln for ln in lines if not ln.startswith("#"))
    assert first_data_line.startswith("Date_heure")
    assert "Temperature_air_C" in first_data_line
    assert "Precipitations_horaires_mm" in first_data_line
    assert "DATE," not in first_data_line and not first_data_line.startswith("DATE")
    body = pd.read_csv(out, comment="#")
    assert len(body) == len(subset_manager.data)
    assert "Temperature_air_C" in body.columns
    assert "T" not in body.columns
    # Numeric values and timestamps unchanged on the export projection.
    assert body["Temperature_air_C"].iloc[0] == pytest.approx(
        float(before["T"].iloc[0])
    )
    assert pd.Timestamp(body["Date_heure"].iloc[0]) == before["DATE"].iloc[0]
    # Internal dataset not mutated by export.
    pd.testing.assert_frame_equal(subset_manager.data, before)


def test_save_subset_as_csv_translates_flags_without_mutating_source(
    subset_manager: DatasetManager, station_info: pd.DataFrame, tmp_path: Path
) -> None:
    n = len(subset_manager.data)
    flags_t = pd.Series([""] * n, index=subset_manager.data.index)
    flags_t.iloc[0] = "ABSURD|CONTEXTUAL"
    flags_t.iloc[1] = "MISSING"
    flags_ff = pd.Series([""] * n, index=subset_manager.data.index)
    flags_ff.iloc[2] = "JUMP"
    subset_manager.add_quality_flags(
        {"T": {"flags": flags_t}, "FF": {"flags": flags_ff}}
    )
    columns_before = list(subset_manager.data.columns)
    flag_t_before = subset_manager.data["FLAG_T"].copy()
    flag_ff_before = subset_manager.data["FLAG_FF"].copy()

    subset_manager.save_subset_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2020,
        end_year=2020,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    out = tmp_path / "DONNEES_HORAIRES_99999001_STATION-TEST_2020-2020.csv"
    body = pd.read_csv(out, comment="#")
    assert "Qualite_Temperature_air" in body.columns
    assert "Qualite_Vitesse_vent" in body.columns
    assert "FLAG_T" not in body.columns
    assert body["Qualite_Temperature_air"].iloc[0] == (
        "HORS_BORNES|ANOMALIE_CONTEXTUELLE"
    )
    assert body["Qualite_Temperature_air"].iloc[1] == "MANQUANT"
    assert body["Qualite_Vitesse_vent"].iloc[2] == "VARIATION_BRUTALE"
    # Internal columns and flag codes unchanged.
    assert list(subset_manager.data.columns) == columns_before
    assert subset_manager.data["FLAG_T"].iloc[0] == "ABSURD|CONTEXTUAL"
    assert subset_manager.data["FLAG_T"].iloc[1] == "MISSING"
    assert subset_manager.data["FLAG_FF"].iloc[2] == "JUMP"
    pd.testing.assert_series_equal(subset_manager.data["FLAG_T"], flag_t_before)
    pd.testing.assert_series_equal(subset_manager.data["FLAG_FF"], flag_ff_before)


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


# ---------------------------------------------------------------------------
# Daily CSV export (PR-3)
# ---------------------------------------------------------------------------


def _synthetic_48h(*, with_radiation: bool = True) -> DatasetManager:
    """Build 48 continuous hourly observations (2 UTC days)."""
    timestamps = pd.date_range("2026-01-01", periods=48, freq="h")
    data: dict = {
        "DATE": timestamps,
        "T": [10.0] * 24 + [12.0] * 24,
        "RR1": [1.0] * 24 + [float("nan")] * 24,
        "FF": [5.0] * 48,
        "DD": [350.0, 10.0] * 24,
        "FLAG_T": [""] * 48,
    }
    data["FLAG_T"][0] = "MISSING"
    data["FLAG_T"][1] = "ABSURD"
    data["FLAG_T"][2] = "CONTEXTUAL"
    if with_radiation:
        data["GLO"] = [100.0] * 48
        data["DIR"] = [50.0] * 48
        data["DIF"] = [50.0] * 48
        data["INFRAR"] = [300.0] * 48
    return DatasetManager(pd.DataFrame(data))


def test_save_daily_as_csv_creates_file_with_two_days(
    station_info: pd.DataFrame, tmp_path: Path
) -> None:
    manager = _synthetic_48h()
    manager.save_daily_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2026,
        end_year=2026,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    out = tmp_path / "DONNEES_JOURNALIERES_99999001_STATION-TEST_2026-2026.csv"
    assert out.is_file()
    body = pd.read_csv(out, comment="#")
    assert len(body) == 2


def test_save_daily_as_csv_metadata_and_header(
    station_info: pd.DataFrame, tmp_path: Path
) -> None:
    manager = _synthetic_48h()
    manager.save_daily_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2026,
        end_year=2026,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    out = tmp_path / "DONNEES_JOURNALIERES_99999001_STATION-TEST_2026-2026.csv"
    text = out.read_text(encoding="utf-8")
    lines = text.splitlines()
    meta = [ln for ln in lines if ln.startswith("#")]
    assert any("Identifiant" in ln for ln in meta)
    assert any("Nom" in ln for ln in meta)
    assert any("Granularite" in ln and "Journaliere" in ln for ln in meta)
    assert any("Fuseau_horaire" in ln and "UTC" in ln for ln in meta)
    assert any("Heures_attendues_par_jour" in ln for ln in meta)

    header = next(ln for ln in lines if not ln.startswith("#"))
    for expected in (
        "Date",
        "Heures_attendues",
        "Heures_presentes",
        "Completude_pct",
        "Temperature_moyenne_C",
        "Temperature_minimale_C",
        "Temperature_maximale_C",
        "Precipitations_cumul_mm",
    ):
        assert expected in header

    body = pd.read_csv(out, comment="#")
    assert list(body["Date"]) == ["2026-01-01", "2026-01-02"]


def test_save_daily_as_csv_precipitation_nan_policy(
    station_info: pd.DataFrame, tmp_path: Path
) -> None:
    manager = _synthetic_48h()
    manager.save_daily_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2026,
        end_year=2026,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    body = pd.read_csv(
        tmp_path / "DONNEES_JOURNALIERES_99999001_STATION-TEST_2026-2026.csv",
        comment="#",
    )
    assert body["Precipitations_cumul_mm"].iloc[0] == pytest.approx(24.0)
    assert pd.isna(body["Precipitations_cumul_mm"].iloc[1])


def test_save_daily_as_csv_circular_wind_direction(
    station_info: pd.DataFrame, tmp_path: Path
) -> None:
    manager = _synthetic_48h()
    manager.save_daily_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2026,
        end_year=2026,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    body = pd.read_csv(
        tmp_path / "DONNEES_JOURNALIERES_99999001_STATION-TEST_2026-2026.csv",
        comment="#",
    )
    # Day 1: alternating 350° / 10° → circular mean ≈ 0°
    assert body["Direction_vent_moyenne_deg"].iloc[0] == pytest.approx(0.0, abs=1e-6)


def test_save_daily_as_csv_does_not_mutate_hourly(
    station_info: pd.DataFrame, tmp_path: Path
) -> None:
    manager = _synthetic_48h()
    before_hourly = manager.data.copy(deep=True)
    manager.save_daily_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2026,
        end_year=2026,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    pd.testing.assert_frame_equal(manager.data, before_hourly)


def test_save_daily_as_csv_noaa_without_radiation(
    station_info: pd.DataFrame, tmp_path: Path
) -> None:
    manager = _synthetic_48h(with_radiation=False)
    manager.save_daily_as_csv(
        station_name="99999001_STATION-TEST",
        start_year=2026,
        end_year=2026,
        station_info=station_info,
        output_dir=str(tmp_path),
    )
    out = tmp_path / "DONNEES_JOURNALIERES_99999001_STATION-TEST_2026-2026.csv"
    header = next(
        ln for ln in out.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")
    )
    assert "Rayonnement_global" not in header
    assert "Rayonnement_direct" not in header
    assert "Rayonnement_diffus" not in header
    assert "Rayonnement_infrarouge" not in header
    body = pd.read_csv(out, comment="#")
    assert len(body) == 2
    assert "Temperature_moyenne_C" in body.columns
    assert "Precipitations_cumul_mm" in body.columns


def test_generate_reports_calls_daily_csv_in_order(
    station_info: pd.DataFrame,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Confirm pipeline order without network or Qt thread."""
    from src.gui.download_worker import DownloadWorker

    manager = _synthetic_48h()
    calls: list[str] = []

    def fake_quality(dataset, station_info_arg, output_dir=None):
        calls.append("quality")
        n = len(dataset.data)
        return {"T": {"flags": pd.Series([""] * n)}}

    def fake_flags(self, all_checks):
        calls.append("flags")

    def fake_hourly(self, *args, **kwargs):
        calls.append("hourly_csv")

    def fake_daily(self, *args, **kwargs):
        calls.append("daily_csv")

    def fake_factsheet(dataset, station_info_arg, output_dir=None):
        calls.append("factsheet")

    monkeypatch.setattr(
        "src.gui.download_worker.generate_quality_pdf", fake_quality
    )
    monkeypatch.setattr(DatasetManager, "add_quality_flags", fake_flags)
    monkeypatch.setattr(DatasetManager, "save_subset_as_csv", fake_hourly)
    monkeypatch.setattr(DatasetManager, "save_daily_as_csv", fake_daily)
    monkeypatch.setattr(
        "src.gui.download_worker.generate_factsheet_pdf", fake_factsheet
    )

    worker = DownloadWorker(
        source="mf",
        station="99999001",
        station_info=station_info,
        start_year=2026,
        end_year=2026,
    )
    worker._generate_reports(manager, str(tmp_path))
    assert calls == ["quality", "flags", "hourly_csv", "daily_csv", "factsheet"]
