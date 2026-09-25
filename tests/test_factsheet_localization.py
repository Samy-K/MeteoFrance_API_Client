"""Non-regression tests for French climatological factsheet localization (PR-5).

Protects numerical invariants (thresholds, aggregation) while verifying
French restitution strings and output filenames.
"""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.data_facts_report import (
    MIN_YEARS_WARNING,
    _COVER_SUMMARY_COLUMNS,
    _THRESHOLDS,
    _annual_agg,
    _mk_text,
    _top5,
    generate_factsheet_pdf,
)


def test_min_years_warning_unchanged() -> None:
    assert MIN_YEARS_WARNING == 20


def test_cover_summary_distinguishes_hourly_extremes() -> None:
    """Extremes in the cover synthesis are hourly, not annual."""
    assert "Minimum horaire" in _COVER_SUMMARY_COLUMNS
    assert "Maximum horaire" in _COVER_SUMMARY_COLUMNS
    assert "Minimum" not in _COVER_SUMMARY_COLUMNS
    assert "Maximum" not in _COVER_SUMMARY_COLUMNS


def test_threshold_numeric_invariants() -> None:
    """Hourly exceedance thresholds must not drift with PR-5."""
    assert _THRESHOLDS[0][0:3] == ("T", ">", 25.0)
    assert _THRESHOLDS[1][0:3] == ("T", ">", 35.0)
    assert _THRESHOLDS[2][0:3] == ("T", "<", 0.0)
    assert _THRESHOLDS[3][0:3] == ("RR1", ">", 1.0)
    assert _THRESHOLDS[4][0:3] == ("FF", ">", 10.0)

    for *_rest, unit in _THRESHOLDS:
        assert "h / an" in unit


def test_threshold_labels_are_hourly_french() -> None:
    labels = [t[3] for t in _THRESHOLDS]
    assert labels[0] == "Heures avec T > 25 °C"
    assert labels[1] == "Heures avec T > 35 °C"
    assert labels[2] == "Heures de gel (T < 0 °C)"
    assert labels[3] == "Heures avec précipitations > 1 mm"
    assert labels[4] == "Heures avec vent > 10 m/s"

    joined = " | ".join(labels).lower()
    assert "canicule" not in joined
    assert "jours" not in joined
    assert "heat-wave" not in joined


def test_mk_text_french_insufficient() -> None:
    text = _mk_text(np.nan, np.nan, np.nan, "°C")
    assert "données insuffisantes" in text
    assert "Mann-Kendall" in text


def test_mk_text_french_not_significant() -> None:
    # slope small, p high → non significatif
    text = _mk_text(0.1, 0.40, 0.001, "°C")
    assert "non significatif" in text
    assert "Pente de Theil-Sen" in text
    assert "/décennie" in text


def test_mk_text_french_significant() -> None:
    text = _mk_text(0.5, 0.01, 0.02, "mm")
    assert "p < 0.05" in text
    assert "Pente de Theil-Sen" in text
    assert "/décennie" in text
    assert "non significatif" not in text


def test_annual_agg_mean_sum_max_min() -> None:
    """Aggregation helpers remain numerically stable."""
    dates = pd.date_range("2020-01-01", periods=48, freq="h", tz="UTC")
    dti = pd.DatetimeIndex(dates)
    series = pd.Series(np.arange(48, dtype=float))

    ann_mean = _annual_agg(series, dti, "mean")
    ann_sum = _annual_agg(series, dti, "sum")
    ann_max = _annual_agg(series, dti, "max")
    ann_min = _annual_agg(series, dti, "min")

    assert len(ann_mean) == 1
    assert ann_mean.iloc[0] == series.mean()
    assert ann_sum.iloc[0] == series.sum()
    assert ann_max.iloc[0] == series.max()
    assert ann_min.iloc[0] == series.min()


def test_top5_selection_unchanged() -> None:
    """Top-5 selection ranks stay identical; only date display may change."""
    dates = pd.Series(pd.date_range("2020-01-01", periods=10, freq="h"))
    series = pd.Series([1.0, 5.0, 3.0, 9.0, 2.0, 8.0, 4.0, 7.0, 0.0, 6.0])
    top = _top5(series, dates, "max")
    assert list(top["Rank"]) == [1, 2, 3, 4, 5]
    assert list(top["Value"]) == [9.0, 8.0, 7.0, 6.0, 5.0]
    # French presentation date format
    assert all("/" in d for d in top["Date"])
    assert all("h" in d for d in top["Date"])


def test_generate_factsheet_french_outputs(
    subset_manager, station_info, tmp_path: Path
) -> None:
    os.environ.setdefault("MPLBACKEND", "Agg")
    out = generate_factsheet_pdf(
        subset_manager, station_info, output_dir=str(tmp_path)
    )
    assert out
    assert Path(out).name == "fiche_climatologique.pdf"
    assert (tmp_path / "fiche_climatologique.pdf").is_file()
    assert not (tmp_path / "factsheet.pdf").exists()

    sheets = tmp_path / "sheets"
    assert (sheets / "fiche_climatologique_couverture.png").is_file()
    assert (sheets / "fiche_climatologique_temperature.png").is_file()
    # Thresholds page is produced when exceedances exist in the fixture
    assert (sheets / "fiche_climatologique_seuils.png").is_file()
    assert not (sheets / "factsheet_cover.png").exists()
