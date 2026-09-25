"""Smoke tests: core modules import without network or credentials."""

import importlib
import os

import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "src.data_handler",
        "src.mf_client",
        "src.isd_client",
        "src.data_quality_report",
        "src.data_facts_report",
        "src.utils",
    ],
)
def test_core_module_imports(module_name: str) -> None:
    mod = importlib.import_module(module_name)
    assert mod is not None


def test_gui_imports_offscreen() -> None:
    """Headless PyQt6 / WebEngine smoke import (Ubuntu + libegl1/libxtst6)."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtWebEngineWidgets import QWebEngineView

    from src.gui.main_window import MainWindow
    from src.gui.map_widget import MapDialog
    from src.gui.results_widget import ResultsWidget
    from src.gui.station_selector_widget import StationSelectorWidget

    assert QApplication is not None
    assert QWebEngineView is not None
    assert MainWindow is not None
    assert StationSelectorWidget is not None
    assert MapDialog is not None
    assert ResultsWidget is not None
