"""Unit tests for French localization helpers (export layer only)."""

from __future__ import annotations

import math

import pandas as pd

from src.localization import (
    VARIABLE_EXPORT_COLUMNS_FR,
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
