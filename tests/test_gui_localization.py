"""GUI localization and daily-default preview tests (offscreen, no network)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
import pytest
from PyQt6.QtWidgets import QApplication

from src.data_handler import DatasetManager
from src.gui.main_window import ApiConfigDialog, MainWindow
from src.gui.map_widget import _make_html
from src.gui.results_widget import ResultsWidget, _VIEW_DAILY, _VIEW_HOURLY
from src.gui.station_selector_widget import StationSelectorWidget

# Reuse a single QApplication for the whole module
_APP = QApplication.instance() or QApplication([])


def _station_info(date_fin=None) -> pd.DataFrame:
    row = {
        "ID": "99999001",
        "Nom": "STATION-TEST",
        "Altitude": 120,
        "Latitude": 48.85,
        "Longitude": 2.35,
        "DateDebut": "2000-01-01",
        "DateFin": date_fin if date_fin is not None else "2099-12-31",
    }
    return pd.DataFrame([row])


def _hourly_48h() -> DatasetManager:
    """Two complete UTC calendar days (48 hourly rows)."""
    dates = pd.date_range("2020-01-01 00:00", periods=48, freq="h")
    df = pd.DataFrame(
        {
            "DATE": dates,
            "T": [10.0 + (i % 24) * 0.1 for i in range(48)],
            "RR1": [0.1] * 48,
            "FF": [3.0] * 48,
            "DD": [180.0] * 48,
            "U": [70.0] * 48,
            "PSTAT": [1013.0] * 48,
        }
    )
    return DatasetManager(df)


@pytest.fixture
def results_widget() -> ResultsWidget:
    return ResultsWidget()


def test_main_window_french_labels() -> None:
    from PyQt6.QtWidgets import QGroupBox

    window = MainWindow()
    assert window.windowTitle() == "Client de données météorologiques"
    titles = {g.title() for g in window.findChildren(QGroupBox)}
    assert "Source de données" in titles
    assert "Période" in titles
    assert "Journal d’activité" in titles
    assert "Résultats" in titles
    assert "Aucune station sélectionnée." in window._selected_label.text()
    window.close()


def test_station_selector_french_labels() -> None:
    from PyQt6.QtWidgets import QGroupBox

    widget = StationSelectorWidget()
    titles = {g.title() for g in widget.findChildren(QGroupBox)}
    assert "Mode de recherche" in titles
    assert "Paramètres de recherche" in titles
    assert "Résultats" in titles
    assert widget._btn_select.text() == "Confirmer la sélection"


def test_api_config_dialog_french_buttons() -> None:
    from PyQt6.QtWidgets import QDialogButtonBox

    dlg = ApiConfigDialog()
    assert "Configuration de l’API Météo-France" in dlg.windowTitle()
    box = dlg.findChild(QDialogButtonBox)
    assert box is not None
    save = box.button(QDialogButtonBox.StandardButton.Save)
    cancel = box.button(QDialogButtonBox.StandardButton.Cancel)
    assert save is not None and save.text() == "Enregistrer"
    assert cancel is not None and cancel.text() == "Annuler"
    dlg.close()


def test_results_report_button_labels(results_widget: ResultsWidget) -> None:
    assert results_widget._btn_qc.text() == "Ouvrir le rapport de contrôle qualité"
    assert results_widget._btn_factsheet.text() == "Ouvrir la fiche climatologique"
    assert results_widget._btn_folder.text() == "Ouvrir le dossier de sortie"


def test_preview_defaults_to_daily(
    results_widget: ResultsWidget, tmp_path
) -> None:
    dataset = _hourly_48h()
    results_widget.populate(
        dataset,
        _station_info(),
        2020,
        2020,
        str(tmp_path),
        source_label="Météo-France (DPClim)",
    )
    assert results_widget._view_combo.currentText() == _VIEW_DAILY
    headers = [
        results_widget._table.horizontalHeaderItem(c).text()
        for c in range(results_widget._table.columnCount())
    ]
    assert "Date" in headers
    assert "Date_heure" not in headers
    # French daily columns when variables exist
    assert any("Temperature_moyenne_C" in h for h in headers) or any(
        "Precipitations_cumul_mm" in h for h in headers
    )


def test_preview_switch_to_hourly(
    results_widget: ResultsWidget, tmp_path
) -> None:
    dataset = _hourly_48h()
    results_widget.populate(
        dataset, _station_info(), 2020, 2020, str(tmp_path)
    )
    results_widget._view_combo.setCurrentText(_VIEW_HOURLY)
    headers = [
        results_widget._table.horizontalHeaderItem(c).text()
        for c in range(results_widget._table.columnCount())
    ]
    assert "Date_heure" in headers
    assert any("Temperature_air_C" in h for h in headers) or any(
        "Precipitations_horaires_mm" in h for h in headers
    )


def test_preview_does_not_mutate_dataset(
    results_widget: ResultsWidget, tmp_path
) -> None:
    dataset = _hourly_48h()
    before = dataset.data.copy(deep=True)
    results_widget.populate(
        dataset, _station_info(), 2020, 2020, str(tmp_path)
    )
    results_widget._view_combo.setCurrentText(_VIEW_HOURLY)
    results_widget._view_combo.setCurrentText(_VIEW_DAILY)
    results_widget._view_combo.setCurrentText(_VIEW_HOURLY)
    pd.testing.assert_frame_equal(dataset.data, before)


def test_preview_row_counts_48h(
    results_widget: ResultsWidget, tmp_path
) -> None:
    dataset = _hourly_48h()
    results_widget.populate(
        dataset, _station_info(), 2020, 2020, str(tmp_path)
    )
    assert results_widget._table.rowCount() == 2  # daily default
    results_widget._view_combo.setCurrentText(_VIEW_HOURLY)
    assert results_widget._table.rowCount() == 48


def test_present_becomes_en_cours_in_results(
    results_widget: ResultsWidget, tmp_path
) -> None:
    dataset = _hourly_48h()
    info = _station_info(date_fin=float("nan"))
    results_widget.populate(dataset, info, 2020, 2020, str(tmp_path))
    text = results_widget._info_label.text()
    assert "Période de la station :</b> 2000-01-01 – en cours" in text


def test_map_html_french_strings() -> None:
    html = _make_html(
        mf_json="[]",
        isd_json="[]",
        center_lat=46.5,
        center_lon=2.5,
        zoom=5,
        mf_count=0,
        isd_count=0,
    )
    assert "Période" in html
    assert "Sélectionner cette station" in html
    assert "Select this station" not in html
    assert "Basculer entre thème clair et sombre" in html
    assert "Toggle light / dark theme" not in html
