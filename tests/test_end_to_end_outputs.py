"""End-to-end restitution pipeline on synthetic offline data (PR-7).

Exercises the real orchestration used in production::

    generate_quality_pdf → add_quality_flags → CSV horaire
    → CSV journalier → generate_factsheet_pdf

No network, no credentials, no business-logic reimplementation.
"""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib
import pandas as pd
import pytest

matplotlib.use("Agg")

from src.data_facts_report import generate_factsheet_pdf
from src.data_handler import DatasetManager
from src.data_quality_report import generate_quality_pdf

_RADIATION_COLS = ("GLO", "DIR", "DIF", "INFRAR")
_RADIATION_FR_PREFIXES = (
    "Rayonnement_global_",
    "Rayonnement_direct_",
    "Rayonnement_diffus_",
    "Rayonnement_infrarouge_",
)
_METEO_CANONICAL = [
    "DATE",
    "PSTAT",
    "T",
    "UABS",
    "U",
    "TD",
    "N",
    "DD",
    "FF",
    "RR1",
]


def _station_name(station_info: pd.DataFrame) -> str:
    row = station_info.iloc[0]
    return f"{row['ID']}_{row['Nom']}"


def _run_full_pipeline(
    dataset: DatasetManager,
    station_info: pd.DataFrame,
    output_dir: Path,
    *,
    start_year: int = 2020,
    end_year: int = 2020,
) -> None:
    """Mirror production restitution order without reimplementing logic."""
    os.environ.setdefault("MPLBACKEND", "Agg")
    all_checks = generate_quality_pdf(
        dataset,
        station_info,
        output_dir=str(output_dir),
    )
    dataset.add_quality_flags(all_checks)
    name = _station_name(station_info)
    dataset.save_subset_as_csv(
        station_name=name,
        start_year=start_year,
        end_year=end_year,
        station_info=station_info,
        output_dir=str(output_dir),
    )
    dataset.save_daily_as_csv(
        station_name=name,
        start_year=start_year,
        end_year=end_year,
        station_info=station_info,
        output_dir=str(output_dir),
    )
    generate_factsheet_pdf(
        dataset,
        station_info,
        output_dir=str(output_dir),
    )


def _assert_main_outputs(output_dir: Path, station_key: str) -> None:
    assert (output_dir / f"DONNEES_JOURNALIERES_{station_key}_2020-2020.csv").is_file()
    assert (output_dir / f"DONNEES_HORAIRES_{station_key}_2020-2020.csv").is_file()
    assert (output_dir / "controle_qualite.pdf").is_file()
    assert (output_dir / "fiche_climatologique.pdf").is_file()


def _assert_legacy_names_absent(output_dir: Path) -> None:
    assert not (output_dir / "quality_checks.pdf").exists()
    assert not (output_dir / "factsheet.pdf").exists()
    for path in output_dir.iterdir():
        if path.is_file() and path.suffix.lower() == ".csv":
            name = path.name.upper()
            assert not name.startswith("HOURLY_"), path.name
            assert not name.startswith("DAILY_"), path.name
            assert "QUALITY_CHECKS" not in name
            assert "FACTSHEET" not in name


def _assert_sheets_and_figs(output_dir: Path) -> None:
    sheets = output_dir / "sheets"
    figs = output_dir / "figs"
    assert sheets.is_dir()
    assert figs.is_dir()
    assert list(sheets.glob("*.png")), "expected at least one PNG in sheets/"
    assert list(figs.glob("*.png")), "expected at least one PNG in figs/"
    assert not (output_dir / "figures").exists()


def _canonical_meteo_snapshot(dataset: DatasetManager) -> pd.DataFrame:
    cols = [c for c in _METEO_CANONICAL if c in dataset.data.columns]
    for rad in _RADIATION_COLS:
        if rad in dataset.data.columns:
            cols.append(rad)
    return dataset.data[cols].copy(deep=True)


def test_end_to_end_meteofrance_outputs(
    subset_manager: DatasetManager,
    station_info: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Full MF synthetic profile — four user outputs + figure folders."""
    dataset = DatasetManager(subset_manager.data.copy(deep=True))
    before_meteo = _canonical_meteo_snapshot(dataset)
    columns_before = [c for c in dataset.data.columns if not c.startswith("FLAG_")]

    _run_full_pipeline(dataset, station_info, tmp_path)

    station_key = "99999001_STATION-TEST"
    _assert_main_outputs(tmp_path, station_key)
    _assert_legacy_names_absent(tmp_path)
    _assert_sheets_and_figs(tmp_path)

    # Expected mutation: FLAG_* only. Meteo columns stay canonical/English.
    flag_cols = [c for c in dataset.data.columns if c.startswith("FLAG_")]
    assert flag_cols, "add_quality_flags must attach FLAG_* columns"
    for col in columns_before:
        assert col in dataset.data.columns
        assert not col.startswith("Qualite_")
    pd.testing.assert_frame_equal(
        dataset.data[[c for c in before_meteo.columns]],
        before_meteo,
    )

    # --- Daily CSV ---
    daily_path = tmp_path / f"DONNEES_JOURNALIERES_{station_key}_2020-2020.csv"
    daily_text = daily_path.read_text(encoding="utf-8")
    meta = [ln for ln in daily_text.splitlines() if ln.startswith("#")]
    assert any("Granularite" in ln and "Journaliere" in ln for ln in meta)
    assert any("Fuseau_horaire" in ln and "UTC" in ln for ln in meta)
    assert any("Heures_attendues_par_jour" in ln and "24" in ln for ln in meta)

    daily = pd.read_csv(daily_path, comment="#")
    for col in (
        "Date",
        "Heures_attendues",
        "Heures_presentes",
        "Completude_pct",
        "Temperature_moyenne_C",
        "Precipitations_cumul_mm",
    ):
        assert col in daily.columns
    assert len(daily) >= 365

    # --- Hourly CSV ---
    hourly_path = tmp_path / f"DONNEES_HORAIRES_{station_key}_2020-2020.csv"
    hourly = pd.read_csv(hourly_path, comment="#")
    assert "Date_heure" in hourly.columns
    assert "Temperature_air_C" in hourly.columns
    assert "Precipitations_horaires_mm" in hourly.columns
    assert any(c.startswith("Qualite_") for c in hourly.columns)
    assert "T" not in hourly.columns
    assert "FLAG_T" not in hourly.columns


def test_end_to_end_noaa_outputs(
    hourly_raw_df: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """NOAA-like synthetic profile without radiation — no crash, no fabricated cols."""
    noaa_df = hourly_raw_df.drop(columns=list(_RADIATION_COLS)).copy()
    for col in _RADIATION_COLS:
        assert col not in noaa_df.columns

    station_info = pd.DataFrame(
        [
            {
                "ID": "071560-99999",
                "Nom": "STATION-NOAA-TEST",
                "Altitude": 90,
                "Latitude": 48.73,
                "Longitude": 2.40,
                "DateDebut": "1973-01-01",
                "DateFin": "2099-12-31",
            }
        ]
    )
    dataset = DatasetManager(noaa_df).create_subset()
    before_meteo = _canonical_meteo_snapshot(dataset)
    columns_before = [c for c in dataset.data.columns if not c.startswith("FLAG_")]

    _run_full_pipeline(dataset, station_info, tmp_path)

    station_key = "071560-99999_STATION-NOAA-TEST"
    _assert_main_outputs(tmp_path, station_key)
    _assert_legacy_names_absent(tmp_path)
    _assert_sheets_and_figs(tmp_path)

    flag_cols = [c for c in dataset.data.columns if c.startswith("FLAG_")]
    assert flag_cols
    for col in columns_before:
        assert col in dataset.data.columns
    for rad in _RADIATION_COLS:
        assert rad not in dataset.data.columns
    pd.testing.assert_frame_equal(
        dataset.data[[c for c in before_meteo.columns]],
        before_meteo,
    )

    daily_path = tmp_path / f"DONNEES_JOURNALIERES_{station_key}_2020-2020.csv"
    header = next(
        ln
        for ln in daily_path.read_text(encoding="utf-8").splitlines()
        if not ln.startswith("#")
    )
    for prefix in _RADIATION_FR_PREFIXES:
        assert prefix not in header

    daily = pd.read_csv(daily_path, comment="#")
    assert "Temperature_moyenne_C" in daily.columns
    assert "Precipitations_cumul_mm" in daily.columns
    assert len(daily) >= 365

    hourly = pd.read_csv(
        tmp_path / f"DONNEES_HORAIRES_{station_key}_2020-2020.csv",
        comment="#",
    )
    assert "Date_heure" in hourly.columns
    assert any(c.startswith("Qualite_") for c in hourly.columns)
