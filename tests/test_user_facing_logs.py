"""Representative offline guards for French user-facing logs (PR-7)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.data_handler import DatasetManager
from src.isd_client import ISDClient
from src.mf_client import Client


def test_mf_client_credentials_exception_is_french() -> None:
    with pytest.raises(ValueError, match="Un TOKEN ou un APPLICATION_ID"):
        Client(api_key=None, application_id=None)


def test_isd_no_data_exception_is_french(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = ISDClient()
    monkeypatch.setattr(client, "_download_year", lambda *args, **kwargs: None)
    station = pd.Series(
        {
            "USAF": 71560,
            "WBAN": 99999,
            "STATION NAME": "STATION-NOAA-TEST",
            "LAT": 48.73,
            "LON": 2.40,
            "ELEV(M)": 90,
            "BEGIN": 19730101,
            "END": 20991231,
        }
    )
    with pytest.raises(
        RuntimeError,
        match="Aucune donnée ISD-Lite n’a pu être récupérée",
    ):
        client.download_and_parse(station, 2020, 2020)


def test_csv_save_logs_are_french(
    subset_manager: DatasetManager,
    station_info: pd.DataFrame,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level("INFO"):
        subset_manager.save_subset_as_csv(
            station_name="99999001_STATION-TEST",
            start_year=2020,
            end_year=2020,
            station_info=station_info,
            output_dir=str(tmp_path),
        )
        subset_manager.save_daily_as_csv(
            station_name="99999001_STATION-TEST",
            start_year=2020,
            end_year=2020,
            station_info=station_info,
            output_dir=str(tmp_path),
        )
    assert "Données horaires enregistrées :" in caplog.text
    assert "Données journalières enregistrées :" in caplog.text
    assert "Subset saved as" not in caplog.text
    assert "Daily dataset saved as" not in caplog.text
