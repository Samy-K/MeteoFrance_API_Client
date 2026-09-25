"""
Results panel shown after a successful data download.

Displays a station information summary, a scrollable preview of the
first rows of the processed dataset (daily by default, hourly optional),
and buttons to open the generated PDF reports in the system default viewer.

Author:  Samy KRAIEM
Created: 2026
Updated: 2026
"""

import logging
import os
import subprocess
import sys

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.daily_aggregation import aggregate_daily
from src.data_handler import DatasetManager
from src.localization import (
    prepare_french_csv_export,
    prepare_french_daily_csv_export,
)

logger = logging.getLogger(__name__)

_PREVIEW_ROWS = 50   # number of dataset rows shown in the table

_VIEW_DAILY = "Vue journalière (principale)"
_VIEW_HOURLY = "Vue horaire (détail)"


class ResultsWidget(QWidget):
    """Panel that summarises a completed acquisition run.

    Call :meth:`populate` after a successful download to fill the widget.
    The widget is hidden by default and should be shown once data arrives.

    Preview architecture (no mutation of ``dataset.data``)::

        hourly canonical dataset
            ├── prepare_french_csv_export()        → Vue horaire (détail)
            └── aggregate_daily()
                    → prepare_french_daily_csv_export()
                    → Vue journalière (principale)  [default]
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._output_dir = None
        self._daily_preview_df = None
        self._hourly_preview_df = None
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        # --- Station info summary ----------------------------------------
        info_box = QGroupBox("Informations sur la station")
        self._info_lay = QVBoxLayout(info_box)
        self._info_label = QLabel()
        self._info_label.setWordWrap(True)
        self._info_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self._info_lay.addWidget(self._info_label)
        root.addWidget(info_box)

        # --- Dataset preview ---------------------------------------------
        preview_box = QGroupBox(
            f"Aperçu des données ({_PREVIEW_ROWS} premières lignes)"
        )
        preview_lay = QVBoxLayout(preview_box)

        view_row = QHBoxLayout()
        view_row.addWidget(QLabel("Vue :"))
        self._view_combo = QComboBox()
        self._view_combo.addItems([_VIEW_DAILY, _VIEW_HOURLY])
        self._view_combo.setCurrentText(_VIEW_DAILY)
        self._view_combo.currentIndexChanged.connect(self._refresh_preview)
        view_row.addWidget(self._view_combo, stretch=1)
        preview_lay.addLayout(view_row)

        self._table = QTableWidget()
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        self._table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        preview_lay.addWidget(self._table)
        root.addWidget(preview_box)

        # --- Open-report buttons -----------------------------------------
        btn_box = QGroupBox("Rapports")
        btn_lay = QHBoxLayout(btn_box)

        self._btn_qc = QPushButton("Ouvrir le rapport de contrôle qualité")
        self._btn_factsheet = QPushButton("Ouvrir la fiche climatologique")
        self._btn_folder = QPushButton("Ouvrir le dossier de sortie")

        self._btn_qc.clicked.connect(lambda: self._open_pdf("controle_qualite.pdf"))
        self._btn_factsheet.clicked.connect(
            lambda: self._open_pdf("fiche_climatologique.pdf")
        )
        self._btn_folder.clicked.connect(self._open_folder)

        for btn in (self._btn_qc, self._btn_factsheet, self._btn_folder):
            btn_lay.addWidget(btn)

        root.addWidget(btn_box)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def populate(
        self,
        dataset: DatasetManager,
        station_info: pd.DataFrame,
        start_year: int,
        end_year: int,
        output_dir: str,
        source_label: str = '',
    ) -> None:
        """Fill the widget with the results of a completed run.

        Args:
            dataset (DatasetManager): Processed hourly dataset.
            station_info (pd.DataFrame): One-row station metadata DataFrame.
            start_year (int): First year of the downloaded period.
            end_year (int): Last year of the downloaded period.
            output_dir (str): Directory where CSVs and PDFs were written.
            source_label (str): Human-readable source name (e.g.
                ``'Météo-France (DPClim)'``).
        """
        self._output_dir = output_dir

        row = station_info.iloc[0]

        lat_raw = row.get('Latitude')
        lon_raw = row.get('Longitude')
        alt_raw = row.get('Altitude')
        lat = f"{float(lat_raw):.4f}" if pd.notna(lat_raw) else '—'
        lon = f"{float(lon_raw):.4f}" if pd.notna(lon_raw) else '—'
        alt = f"{float(alt_raw):.0f} m" if pd.notna(alt_raw) else '—'

        date_debut_raw = row.get('DateDebut', '')
        date_fin_raw = row.get('DateFin', '')
        date_debut = str(date_debut_raw)[:10] if pd.notna(date_debut_raw) else '—'
        date_fin = str(date_fin_raw)[:10] if pd.notna(date_fin_raw) else 'en cours'

        sep = '&nbsp;&nbsp;|&nbsp;&nbsp;'
        src_part = (
            f"{sep}<b>Source :</b> {source_label}" if source_label else ''
        )
        self._info_label.setText(
            f"<b>Identifiant :</b> {row.get('ID', '—')}"
            f"{sep}<b>Nom :</b> {row.get('Nom', '—')}"
            f"{sep}<b>Alt. :</b> {alt}"
            f"<br/>"
            f"<b>Lat. :</b> {lat}"
            f"{sep}<b>Lon. :</b> {lon}"
            f"{sep}<b>Période de la station :</b> {date_debut} – {date_fin}"
            f"<br/>"
            f"<b>Période téléchargée :</b> {start_year} – {end_year}"
            f"{src_part}"
            f"<br/>"
            f"<b>Dossier de sortie :</b> {os.path.abspath(output_dir)}"
        )

        # Build French preview frames once — never mutate dataset.data
        daily = aggregate_daily(dataset.data)
        self._daily_preview_df = prepare_french_daily_csv_export(daily)
        self._hourly_preview_df = prepare_french_csv_export(dataset.data)

        self._view_combo.blockSignals(True)
        self._view_combo.setCurrentText(_VIEW_DAILY)
        self._view_combo.blockSignals(False)
        self._refresh_preview()

        # Enable buttons only if the files exist
        self._btn_qc.setEnabled(
            os.path.exists(os.path.join(output_dir, "controle_qualite.pdf"))
        )
        self._btn_factsheet.setEnabled(
            os.path.exists(os.path.join(output_dir, "fiche_climatologique.pdf"))
        )
        self._btn_folder.setEnabled(os.path.isdir(output_dir))

    # ------------------------------------------------------------------
    # Preview helpers
    # ------------------------------------------------------------------

    def _refresh_preview(self) -> None:
        """Display the preview frame matching the selected view mode."""
        if self._view_combo.currentText() == _VIEW_HOURLY:
            df = self._hourly_preview_df
        else:
            df = self._daily_preview_df

        if df is None:
            self._table.setRowCount(0)
            self._table.setColumnCount(0)
            return

        preview = df.head(_PREVIEW_ROWS)
        self._table.setColumnCount(len(preview.columns))
        self._table.setHorizontalHeaderLabels(list(preview.columns))
        self._table.setRowCount(len(preview))

        for r, (_, data_row) in enumerate(preview.iterrows()):
            for c, col in enumerate(preview.columns):
                val = data_row[col]
                if pd.isna(val):
                    text = ''
                elif isinstance(val, float):
                    text = f"{val:.3g}"
                else:
                    text = str(val)
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._table.setItem(r, c, item)

        self._table.resizeColumnsToContents()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _open_pdf(self, filename: str) -> None:
        """Open *filename* inside ``_output_dir`` with the system viewer."""
        if self._output_dir is None:
            return
        path = os.path.abspath(os.path.join(self._output_dir, filename))
        if not os.path.exists(path):
            logger.warning("PDF introuvable : %s", path)
            return
        self._open_path(path)

    def _open_folder(self) -> None:
        """Open the output folder in the system file manager."""
        if self._output_dir and os.path.isdir(self._output_dir):
            self._open_path(os.path.abspath(self._output_dir))

    @staticmethod
    def _open_path(path: str) -> None:
        """Open *path* with the OS default application."""
        try:
            if sys.platform == 'win32':
                os.startfile(path)          # pylint: disable=no-member
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', path])
            else:
                subprocess.Popen(['xdg-open', path])
        except Exception as exc:
            logger.error("Impossible d’ouvrir « %s » : %s", path, exc)
