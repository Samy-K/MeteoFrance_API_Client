"""Unit tests for the hourly → daily meteorological aggregation engine."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from src.daily_aggregation import aggregate_daily, circular_mean_degrees


def _hourly_frame(
    start: str,
    n_hours: int,
    **columns,
) -> pd.DataFrame:
    """Build a small hourly DataFrame starting at *start* (hourly frequency)."""
    dates = pd.date_range(start, periods=n_hours, freq="h")
    data = {"DATE": dates}
    for name, values in columns.items():
        data[name] = values
    return pd.DataFrame(data)


# ---------------------------------------------------------------------------
# Full day / temperature / precip / completeness
# ---------------------------------------------------------------------------


def test_full_day_completeness() -> None:
    df = _hourly_frame("2026-01-01 00:00", 24, T=list(range(24)))
    daily = aggregate_daily(df)
    assert len(daily) == 1
    assert daily.loc[0, "HOURS_EXPECTED"] == 24
    assert daily.loc[0, "HOURS_PRESENT"] == 24
    assert daily.loc[0, "COMPLETENESS_PCT"] == 100.0


def test_temperature_aggregates() -> None:
    df = _hourly_frame("2026-01-01 00:00", 24, T=list(range(24)))
    daily = aggregate_daily(df)
    assert daily.loc[0, "T_MIN"] == 0.0
    assert daily.loc[0, "T_MAX"] == 23.0
    assert daily.loc[0, "T_MEAN"] == 11.5
    assert daily.loc[0, "T_COUNT"] == 24


def test_precipitation_sum_full() -> None:
    df = _hourly_frame("2026-01-01 00:00", 24, RR1=[1.0] * 24)
    daily = aggregate_daily(df)
    assert daily.loc[0, "RR1_SUM"] == 24.0
    assert daily.loc[0, "RR1_COUNT"] == 24


def test_precipitation_zeros_with_one_nan() -> None:
    rr1 = [0.0] * 23 + [float("nan")]
    df = _hourly_frame("2026-01-01 00:00", 24, RR1=rr1)
    daily = aggregate_daily(df)
    assert daily.loc[0, "RR1_SUM"] == 0.0
    assert daily.loc[0, "RR1_COUNT"] == 23


def test_precipitation_all_nan_is_nan_not_zero() -> None:
    df = _hourly_frame("2026-01-01 00:00", 24, RR1=[float("nan")] * 24)
    daily = aggregate_daily(df)
    assert math.isnan(daily.loc[0, "RR1_SUM"])
    assert daily.loc[0, "RR1_COUNT"] == 0


def test_incomplete_day_completeness() -> None:
    df = _hourly_frame("2026-01-01 00:00", 18, T=[1.0] * 18)
    daily = aggregate_daily(df)
    assert daily.loc[0, "HOURS_PRESENT"] == 18
    assert daily.loc[0, "COMPLETENESS_PCT"] == 75.0


def test_partially_missing_variable_vs_hours_present() -> None:
    t = [float(i) for i in range(20)] + [float("nan")] * 4
    df = _hourly_frame("2026-01-01 00:00", 24, T=t)
    daily = aggregate_daily(df)
    assert daily.loc[0, "HOURS_PRESENT"] == 24
    assert daily.loc[0, "COMPLETENESS_PCT"] == 100.0
    assert daily.loc[0, "T_COUNT"] == 20


# ---------------------------------------------------------------------------
# Missing days materialization
# ---------------------------------------------------------------------------


def test_totally_absent_day_materialized() -> None:
    # 1 Jan, 2 Jan, 4 Jan complete — 3 Jan missing.
    parts = []
    for day in ("2026-01-01", "2026-01-02", "2026-01-04"):
        parts.append(_hourly_frame(f"{day} 00:00", 24, T=[10.0] * 24))
    hourly = pd.concat(parts, ignore_index=True)

    daily = aggregate_daily(hourly)
    assert len(daily) == 4

    jan3 = daily.loc[daily["DATE"] == pd.Timestamp("2026-01-03")].iloc[0]
    assert jan3["HOURS_EXPECTED"] == 24
    assert jan3["HOURS_PRESENT"] == 0
    assert jan3["COMPLETENESS_PCT"] == 0.0
    assert jan3["T_COUNT"] == 0
    assert math.isnan(jan3["T_MEAN"])


# ---------------------------------------------------------------------------
# Wind direction (circular)
# ---------------------------------------------------------------------------


def test_circular_mean_near_north() -> None:
    mean = circular_mean_degrees([350.0, 10.0])
    assert mean == pytest.approx(0.0, abs=1e-6)


def test_circular_mean_opposing_is_nan() -> None:
    mean = circular_mean_degrees([90.0, 270.0])
    assert math.isnan(mean)


def test_dd_aggregate_circular() -> None:
    # Two hours only — still a valid day row with HOURS_PRESENT=2.
    df = _hourly_frame("2026-01-01 00:00", 2, DD=[350.0, 10.0])
    daily = aggregate_daily(df)
    assert daily.loc[0, "DD_MEAN"] == pytest.approx(0.0, abs=1e-6)
    assert daily.loc[0, "DD_COUNT"] == 2


def test_dd_opposing_directions_nan() -> None:
    df = _hourly_frame("2026-01-01 00:00", 2, DD=[90.0, 270.0])
    daily = aggregate_daily(df)
    assert math.isnan(daily.loc[0, "DD_MEAN"])


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------


def test_duplicate_timestamps_raise() -> None:
    df = pd.DataFrame(
        {
            "DATE": [
                pd.Timestamp("2026-01-01 00:00"),
                pd.Timestamp("2026-01-01 00:00"),
            ],
            "T": [1.0, 2.0],
        }
    )
    with pytest.raises(ValueError, match="[Dd]uplicate"):
        aggregate_daily(df)


def test_non_hourly_timestamp_raises() -> None:
    df = pd.DataFrame(
        {
            "DATE": [pd.Timestamp("2026-01-01 12:30")],
            "T": [1.0],
        }
    )
    with pytest.raises(ValueError, match="hour"):
        aggregate_daily(df)


def test_missing_date_column_raises() -> None:
    df = pd.DataFrame({"T": [1.0, 2.0]})
    with pytest.raises(ValueError, match="DATE"):
        aggregate_daily(df)


def test_empty_dataframe_raises() -> None:
    df = pd.DataFrame({"DATE": pd.Series(dtype="datetime64[ns]"), "T": []})
    with pytest.raises(ValueError, match="empty"):
        aggregate_daily(df)


def test_invalid_date_raises() -> None:
    df = pd.DataFrame({"DATE": ["not-a-date"], "T": [1.0]})
    with pytest.raises(ValueError):
        aggregate_daily(df)


# ---------------------------------------------------------------------------
# Absent variables / flags / non-mutation
# ---------------------------------------------------------------------------


def test_noaa_like_without_radiation() -> None:
    cols = {
        "T": [10.0] * 24,
        "TD": [5.0] * 24,
        "U": [70.0] * 24,
        "UABS": [8.0] * 24,
        "PSTAT": [1013.0] * 24,
        "DD": [180.0] * 24,
        "FF": [3.0] * 24,
        "N": [4.0] * 24,
        "RR1": [0.0] * 24,
    }
    df = _hourly_frame("2026-01-01 00:00", 24, **cols)
    daily = aggregate_daily(df)
    assert "GLO_MEAN" not in daily.columns
    assert "DIR_MAX" not in daily.columns
    assert "DIF_COUNT" not in daily.columns
    assert "INFRAR_MEAN" not in daily.columns
    assert "T_MEAN" in daily.columns
    assert "RR1_SUM" in daily.columns
    assert len(daily) == 1


def test_quality_flags_summary() -> None:
    flags = [""] + ["MISSING", "ABSURD|CONTEXTUAL", "ABSURD"] + [""] * 20
    df = _hourly_frame("2026-01-01 00:00", 24, T=list(range(24)), FLAG_T=flags)
    daily = aggregate_daily(df)
    assert daily.loc[0, "FLAG_T_COUNT"] == 3
    assert daily.loc[0, "FLAG_T_CODES"] == "MISSING|ABSURD|CONTEXTUAL"


def test_quality_flags_pd_na_is_not_counted() -> None:
    flags = [pd.NA, "", "MISSING"] + [""] * 21
    df = _hourly_frame(
        "2026-01-01 00:00",
        24,
        T=[10.0] * 24,
        FLAG_T=flags,
    )
    daily = aggregate_daily(df)
    assert daily.loc[0, "FLAG_T_COUNT"] == 1
    assert daily.loc[0, "FLAG_T_CODES"] == "MISSING"
    assert "<NA>" not in daily.loc[0, "FLAG_T_CODES"]


def test_quality_flags_absent_day() -> None:
    day1 = _hourly_frame(
        "2026-01-01 00:00", 24, T=[1.0] * 24, FLAG_T=[""] * 24
    )
    day3 = _hourly_frame(
        "2026-01-03 00:00", 24, T=[2.0] * 24, FLAG_T=["MISSING"] * 24
    )
    hourly = pd.concat([day1, day3], ignore_index=True)
    daily = aggregate_daily(hourly)
    jan2 = daily.loc[daily["DATE"] == pd.Timestamp("2026-01-02")].iloc[0]
    assert jan2["FLAG_T_COUNT"] == 0
    assert jan2["FLAG_T_CODES"] == ""


def test_source_not_mutated() -> None:
    hourly = _hourly_frame(
        "2026-01-01 00:00",
        24,
        T=list(range(24)),
        RR1=[0.1] * 24,
        FLAG_T=[""] * 24,
    )
    before = hourly.copy(deep=True)
    _ = aggregate_daily(hourly)
    pd.testing.assert_frame_equal(hourly, before)


def test_column_order_stable() -> None:
    df = _hourly_frame(
        "2026-01-01 00:00",
        24,
        PSTAT=[1013.0] * 24,
        T=list(range(24)),
        RR1=[0.0] * 24,
        FLAG_T=[""] * 24,
    )
    daily = aggregate_daily(df)
    cols = list(daily.columns)
    assert cols[:4] == [
        "DATE",
        "HOURS_EXPECTED",
        "HOURS_PRESENT",
        "COMPLETENESS_PCT",
    ]
    # PSTAT family before T family; T aggregates grouped.
    assert cols.index("PSTAT_MEAN") < cols.index("T_MEAN")
    assert cols.index("T_MEAN") < cols.index("T_MIN") < cols.index("T_MAX")
    assert cols.index("T_MAX") < cols.index("T_COUNT")
    assert cols.index("RR1_SUM") < cols.index("RR1_COUNT")
    assert "FLAG_T_COUNT" in cols
    assert "FLAG_T_CODES" in cols


def test_ff_mean_max_not_sum() -> None:
    ff = [float(i) for i in range(24)]
    df = _hourly_frame("2026-01-01 00:00", 24, FF=ff)
    daily = aggregate_daily(df)
    assert "FF_SUM" not in daily.columns
    assert daily.loc[0, "FF_MEAN"] == pytest.approx(11.5)
    assert daily.loc[0, "FF_MAX"] == 23.0
    assert daily.loc[0, "FF_COUNT"] == 24
