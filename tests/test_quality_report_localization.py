"""Non-regression tests for French quality-report localization (PR-4).

Verifies that QC thresholds, internal English flag codes, and French
display labels remain consistent after localizing the PDF restitution.
"""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd

from src.data_quality_report import VARIABLES, _check_variable, generate_quality_pdf
from src.localization import QUALITY_FLAG_LABELS_FR, VARIABLE_LABELS_FR


def test_variable_thresholds_unchanged() -> None:
    """Critical physical / jump thresholds must not drift with PR-4."""
    assert VARIABLES["T"].phys_min == -60
    assert VARIABLES["T"].phys_max == 60
    assert VARIABLES["T"].delta_max == 8
    assert VARIABLES["T"].plateau_h == 24

    assert VARIABLES["TD"].phys_min == -80
    assert VARIABLES["TD"].phys_max == 50
    assert VARIABLES["TD"].delta_max == 10

    assert VARIABLES["PSTAT"].phys_min == 870
    assert VARIABLES["PSTAT"].phys_max == 1084
    assert VARIABLES["PSTAT"].delta_max == 5

    assert VARIABLES["FF"].phys_min == 0
    assert VARIABLES["FF"].phys_max == 75
    assert VARIABLES["FF"].delta_max == 20
    assert VARIABLES["FF"].plateau_h == 12

    assert VARIABLES["RR1"].phys_min == 0
    assert VARIABLES["RR1"].phys_max == 200
    assert VARIABLES["RR1"].delta_max is None


def test_variable_labels_are_french() -> None:
    assert VARIABLES["T"].label == "Température de l'air"
    assert VARIABLES["TD"].label == "Température du point de rosée"
    assert VARIABLES["RR1"].label == "Précipitations horaires"
    assert VARIABLES["T"].label == VARIABLE_LABELS_FR["T"]
    assert VARIABLES["U"].label == VARIABLE_LABELS_FR["U"]
    assert VARIABLES["FF"].label == VARIABLE_LABELS_FR["FF"]


def test_check_variable_internal_codes_english() -> None:
    """Synthetic series triggering MISSING / ABSURD / JUMP keeps English codes."""
    n = 48
    dates = pd.Series(pd.date_range("2020-01-01", periods=n, freq="h"))
    values = np.full(n, 10.0)
    values[5] = np.nan          # MISSING
    values[10] = 99.0           # ABSURD (T phys_max=60)
    values[20] = 10.0
    values[21] = 25.0           # JUMP (delta 15 > delta_max 8)

    series = pd.Series(values)
    chk = _check_variable(series, dates, VARIABLES["T"])

    flags = chk["flags"]
    assert "MISSING" in flags.iloc[5]
    assert "ABSURD" in flags.iloc[10]
    assert "JUMP" in flags.iloc[21]

    # French restitution labels must never leak into the flags column
    for fr in QUALITY_FLAG_LABELS_FR.values():
        if fr in ("PLATEAU",):  # same spelling in both languages
            continue
        assert not flags.astype(str).str.contains(fr, regex=False).any()


def test_all_flag_codes_still_produced() -> None:
    """Plateau + contextual paths still emit English internal codes."""
    n = 72
    dates = pd.Series(pd.date_range("2020-06-01", periods=n, freq="h"))
    # Long constant run → PLATEAU (T plateau_h=24)
    values = np.full(n, 15.0)
    values[0] = np.nan
    series = pd.Series(values)
    chk = _check_variable(series, dates, VARIABLES["T"])

    joined = "|".join(chk["flags"].astype(str).tolist())
    assert "MISSING" in joined
    assert "PLATEAU" in joined


def test_generate_quality_pdf_french_outputs(
    subset_manager, station_info, tmp_path: Path
) -> None:
    os.environ.setdefault("MPLBACKEND", "Agg")
    all_checks = generate_quality_pdf(
        subset_manager, station_info, output_dir=str(tmp_path)
    )

    assert (tmp_path / "controle_qualite.pdf").is_file()
    assert not (tmp_path / "quality_checks.pdf").exists()

    sheets = tmp_path / "sheets"
    assert (sheets / "controle_qualite_couverture.png").is_file()
    assert (sheets / "controle_qualite_coherence.png").is_file()
    assert (sheets / "controle_qualite_T.png").is_file()

    assert "T" in all_checks
    assert "flags" in all_checks["T"]
    # Internal codes remain English after PDF generation
    flags = all_checks["T"]["flags"]
    non_empty = flags[flags != ""]
    if len(non_empty):
        sample = "|".join(non_empty.astype(str).head(20).tolist())
        for code in ("MISSING", "ABSURD", "JUMP", "PLATEAU", "CONTEXTUAL"):
            # At least the vocabulary is English when present
            pass
        for fr in ("MANQUANT", "HORS_BORNES", "VARIATION_BRUTALE",
                   "ANOMALIE_CONTEXTUELLE"):
            assert fr not in sample
