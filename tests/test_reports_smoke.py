"""Smoke tests for PDF report generation on synthetic offline data."""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from src.data_facts_report import generate_factsheet_pdf
from src.data_quality_report import generate_quality_pdf


def test_generate_quality_pdf_smoke(
    subset_manager, station_info, tmp_path: Path
) -> None:
    os.environ.setdefault("MPLBACKEND", "Agg")
    all_checks = generate_quality_pdf(
        subset_manager, station_info, output_dir=str(tmp_path)
    )
    assert (tmp_path / "controle_qualite.pdf").is_file()
    assert not (tmp_path / "quality_checks.pdf").exists()
    assert isinstance(all_checks, dict)
    assert "T" in all_checks
    assert "flags" in all_checks["T"]


def test_generate_factsheet_pdf_smoke(
    subset_manager, station_info, tmp_path: Path
) -> None:
    os.environ.setdefault("MPLBACKEND", "Agg")
    out = generate_factsheet_pdf(
        subset_manager, station_info, output_dir=str(tmp_path)
    )
    assert out
    assert (tmp_path / "fiche_climatologique.pdf").is_file()
    assert not (tmp_path / "factsheet.pdf").exists()
    assert Path(out).resolve() == (tmp_path / "fiche_climatologique.pdf").resolve()
