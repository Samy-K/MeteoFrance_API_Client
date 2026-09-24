"""Unit tests for French localization helpers (export layer only)."""

from __future__ import annotations

import math

import pandas as pd

from src.daily_aggregation import aggregate_daily
from src.localization import (
    DAILY_EXPORT_COLUMNS_FR,
    VARIABLE_EXPORT_COLUMNS_FR,
    prepare_french_daily_csv_export,
    translate_quality_flags,
)


def test_variable_export_columns_temperature_and_precip() -> None:
    assert VARIABLE_EXPORT_COLUMNS_FR["T"] == "Temperature_air_C"
    assert VARIABLE_EXPORT_COLUMNS_FR["RR1"] == "Precipitations_horaires_mm"


def test_translate_quality_flags_simple() -> None:
    assert translate_quality_flags("MISSING") == "MANQUANT"
    assert translate_quality_flags("ABSURD") == "HORS_BORNES"


def test_translate_quality_flags_multiple() -> None:
    assert (
        translate_quality_flags("ABSURD|CONTEXTUAL")
        == "HORS_BORNES|ANOMALIE_CONTEXTUELLE"
    )


def test_translate_quality_flags_empty() -> None:
    assert translate_quality_flags("") == ""


def test_translate_quality_flags_unknown_preserved() -> None:
    assert translate_quality_flags("UNKNOWN_FLAG") == "UNKNOWN_FLAG"


def test_translate_quality_flags_nan_preserved() -> None:
    result = translate_quality_flags(float("nan"))
    assert isinstance(result, float) and math.isnan(result)
    result_pd = translate_quality_flags(pd.NA)
    assert pd.isna(result_pd)


# ---------------------------------------------------------------------------
# Daily export localization (PR-3)
# ---------------------------------------------------------------------------


def test_daily_export_column_mappings() -> None:
    assert DAILY_EXPORT_COLUMNS_FR["DATE"] == "Date"
    assert DAILY_EXPORT_COLUMNS_FR["T_MEAN"] == "Temperature_moyenne_C"
    assert DAILY_EXPORT_COLUMNS_FR["T_MIN"] == "Temperature_minimale_C"
    assert DAILY_EXPORT_COLUMNS_FR["T_MAX"] == "Temperature_maximale_C"
    assert DAILY_EXPORT_COLUMNS_FR["RR1_SUM"] == "Precipitations_cumul_mm"
    assert DAILY_EXPORT_COLUMNS_FR["COMPLETENESS_PCT"] == "Completude_pct"
    assert DAILY_EXPORT_COLUMNS_FR["HOURS_EXPECTED"] == "Heures_attendues"
    assert DAILY_EXPORT_COLUMNS_FR["HOURS_PRESENT"] == "Heures_presentes"


def test_prepare_french_daily_translates_codes_keeps_count_numeric() -> None:
    daily = pd.DataFrame(
        {
            "DATE": [pd.Timestamp("2026-01-01")],
            "HOURS_EXPECTED": [24],
            "HOURS_PRESENT": [24],
            "COMPLETENESS_PCT": [100.0],
            "T_MEAN": [10.0],
            "FLAG_T_COUNT": [3],
            "FLAG_T_CODES": ["MISSING|ABSURD|CONTEXTUAL"],
        }
    )
    export = prepare_french_daily_csv_export(daily)
    assert "Nb_heures_signalees_temperature" in export.columns
    assert "Codes_qualite_temperature" in export.columns
    assert export["Nb_heures_signalees_temperature"].iloc[0] == 3
    assert pd.api.types.is_number(export["Nb_heures_signalees_temperature"].iloc[0])
    assert export["Codes_qualite_temperature"].iloc[0] == (
        "MANQUANT|HORS_BORNES|ANOMALIE_CONTEXTUELLE"
    )
    # Canonical source unchanged.
    assert daily["FLAG_T_CODES"].iloc[0] == "MISSING|ABSURD|CONTEXTUAL"
    assert daily["FLAG_T_COUNT"].iloc[0] == 3


def test_prepare_french_daily_pd_na_codes_preserved() -> None:
    daily = pd.DataFrame(
        {
            "DATE": [pd.Timestamp("2026-01-01")],
            "FLAG_T_COUNT": [0],
            "FLAG_T_CODES": [pd.NA],
        }
    )
    export = prepare_french_daily_csv_export(daily)
    val = export["Codes_qualite_temperature"].iloc[0]
    assert pd.isna(val)
    # Must remain a missing scalar, not the literal string "<NA>".
    assert not isinstance(val, str)


def test_prepare_french_daily_unknown_flag_preserved() -> None:
    daily = pd.DataFrame(
        {
            "DATE": [pd.Timestamp("2026-01-01")],
            "FLAG_T_COUNT": [1],
            "FLAG_T_CODES": ["UNKNOWN_FLAG"],
        }
    )
    export = prepare_french_daily_csv_export(daily)
    assert export["Codes_qualite_temperature"].iloc[0] == "UNKNOWN_FLAG"


def test_prepare_french_daily_date_iso_without_mutating_source() -> None:
    daily = pd.DataFrame(
        {
            "DATE": [pd.Timestamp("2026-01-01")],
            "T_MEAN": [5.0],
        }
    )
    before = daily.copy(deep=True)
    export = prepare_french_daily_csv_export(daily)
    assert export["Date"].iloc[0] == "2026-01-01"
    pd.testing.assert_frame_equal(daily, before)
    assert daily["DATE"].iloc[0] == pd.Timestamp("2026-01-01")


def test_prepare_french_daily_does_not_mutate_canonical() -> None:
    hourly = pd.DataFrame(
        {
            "DATE": pd.date_range("2026-01-01", periods=24, freq="h"),
            "T": [10.0] * 24,
            "RR1": [1.0] * 24,
        }
    )
    daily = aggregate_daily(hourly)
    before = daily.copy(deep=True)
    _ = prepare_french_daily_csv_export(daily)
    pd.testing.assert_frame_equal(daily, before)
