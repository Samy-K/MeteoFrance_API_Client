"""Shared synthetic fixtures for offline regression tests.

All data are deterministic and independent of network / API credentials.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data_handler import DatasetManager


HOURLY_COLUMNS = [
    "DATE",
    "PSTAT",
    "T",
    "UABS",
    "U",
    "TD",
    "GLO",
    "DIR",
    "DIF",
    "N",
    "INFRAR",
    "DD",
    "FF",
    "RR1",
]


@pytest.fixture
def station_info() -> pd.DataFrame:
    """One-row fictitious station metadata DataFrame."""
    return pd.DataFrame(
        [
            {
                "ID": "99999001",
                "Nom": "STATION-TEST",
                "Altitude": 120,
                "Latitude": 48.85,
                "Longitude": 2.35,
                "DateDebut": "2000-01-01",
                "DateFin": "2099-12-31",
            }
        ]
    )


@pytest.fixture
def hourly_raw_df() -> pd.DataFrame:
    """Several days of deterministic hourly observations (DATE as %Y%m%d%H)."""
    rng = np.random.default_rng(42)
    start = pd.Timestamp("2020-01-01 00:00:00")
    # Full leap year of hourly data so factsheet monthly climatology has
    # 12 months (short windows expose an existing plotting assumption).
    n_hours = 366 * 24
    timestamps = pd.date_range(start, periods=n_hours, freq="h")

    hour = timestamps.hour.to_numpy()
    doy = timestamps.dayofyear.to_numpy()

    # Realistic diurnal / seasonal patterns (deterministic noise on top).
    t = 5.0 + 8.0 * np.sin(2 * np.pi * (hour - 6) / 24) + 0.3 * rng.normal(size=n_hours)
    td = t - (2.0 + rng.uniform(0.5, 4.0, size=n_hours))
    u = np.clip(70.0 - 1.5 * (t - td) + rng.normal(0, 3, size=n_hours), 10, 100)
    uabs = np.clip(5.0 + 0.3 * t + rng.normal(0, 0.2, size=n_hours), 0.1, 30)
    pstat = 1013.0 - 0.05 * (hour - 12) + rng.normal(0, 0.4, size=n_hours)
    day_factor = np.clip(np.sin(np.pi * (hour - 6) / 12), 0, None)
    glo = 600.0 * day_factor * (0.8 + 0.2 * np.sin(2 * np.pi * doy / 365))
    dif = 0.35 * glo
    dir_ = np.clip(glo - dif, 0, None)
    infrar = 300.0 + 20.0 * np.sin(2 * np.pi * hour / 24) + rng.normal(0, 5, size=n_hours)
    n_cloud = rng.integers(0, 9, size=n_hours).astype(float)
    dd = (rng.uniform(0, 360, size=n_hours)).round(0)
    ff = np.clip(3.0 + 2.0 * rng.random(n_hours), 0, 25)
    rr1 = np.where(rng.random(n_hours) < 0.12, rng.uniform(0.1, 3.0, size=n_hours), 0.0)

    # A few controlled missing values to exercise quality / missing %.
    t = t.astype(float)
    t[10] = np.nan
    t[50] = np.nan
    rr1 = rr1.astype(float)
    rr1[20] = np.nan

    df = pd.DataFrame(
        {
            "DATE": timestamps.strftime("%Y%m%d%H"),
            "PSTAT": np.round(pstat, 1),
            "T": np.round(t, 1),
            "UABS": np.round(uabs, 2),
            "U": np.round(u, 1),
            "TD": np.round(td, 1),
            "GLO": np.round(glo, 1),
            "DIR": np.round(dir_, 1),
            "DIF": np.round(dif, 1),
            "N": n_cloud,
            "INFRAR": np.round(infrar, 1),
            "DD": dd,
            "FF": np.round(ff, 1),
            "RR1": np.round(rr1, 1),
        }
    )
    return df


@pytest.fixture
def dataset_manager(hourly_raw_df: pd.DataFrame) -> DatasetManager:
    """DatasetManager wrapping raw hourly synthetic data (DATE still string)."""
    return DatasetManager(hourly_raw_df.copy())


@pytest.fixture
def subset_manager(dataset_manager: DatasetManager) -> DatasetManager:
    """DatasetManager after create_subset (DATE parsed as datetime64)."""
    return dataset_manager.create_subset()
