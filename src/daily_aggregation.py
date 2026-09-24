"""Hourly-to-daily meteorological aggregation engine.

Temporal convention (PR-2)
--------------------------
Canonical timestamps are interpreted as **UTC**.

* One calendar day = ``00:00`` UTC → ``23:00`` UTC (24 hourly slots).
* No conversion to ``Europe/Paris``.
* No daylight-saving adjustments (avoids 23 h / 25 h civil days).

If ``DATE`` is timezone-naive, it is contractually treated as UTC.

This module is a pure projection: the source hourly DataFrame is never
mutated.  Absent source variables (e.g. radiation columns on NOAA ISD)
simply omit their aggregated counterparts — no error is raised.
"""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

# Canonical business order of meteorological families (when present).
_VARIABLE_ORDER: tuple[str, ...] = (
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
)

# Aggregation recipes per variable: ordered list of aggregate suffixes.
# COUNT is always appended by the aggregator.
_AGG_SPECS: dict[str, tuple[str, ...]] = {
    "PSTAT": ("MEAN", "MIN", "MAX"),
    "T": ("MEAN", "MIN", "MAX"),
    "UABS": ("MEAN",),
    "U": ("MEAN", "MIN", "MAX"),
    "TD": ("MEAN", "MIN", "MAX"),
    "GLO": ("MEAN", "MAX"),
    "DIR": ("MEAN", "MAX"),
    "DIF": ("MEAN", "MAX"),
    "N": ("MEAN",),
    "INFRAR": ("MEAN", "MAX"),
    "DD": ("MEAN",),  # circular mean
    "FF": ("MEAN", "MAX"),
    "RR1": ("SUM",),
}

# Stable quality-flag code order for daily summaries.
_FLAG_CODE_ORDER: tuple[str, ...] = (
    "MISSING",
    "ABSURD",
    "JUMP",
    "PLATEAU",
    "CONTEXTUAL",
)

# Magnitude below which a circular mean resultant is treated as undefined.
_CIRCULAR_EPSILON = 1e-10


def circular_mean_degrees(angles: Iterable[float]) -> float:
    """Return the circular mean of angles in degrees, in ``[0, 360)``.

    Uses mean(sin) / mean(cos) via ``atan2``.  Returns ``NaN`` when no
    finite values are available or when the resultant vector is
    (quasi-)null (opposing directions cancel out).
    """
    arr = np.asarray(list(angles), dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return float("nan")

    radians = np.deg2rad(arr)
    sin_mean = float(np.mean(np.sin(radians)))
    cos_mean = float(np.mean(np.cos(radians)))
    resultant = np.hypot(sin_mean, cos_mean)
    if resultant < _CIRCULAR_EPSILON:
        return float("nan")

    mean_rad = np.arctan2(sin_mean, cos_mean)
    mean_deg = float(np.rad2deg(mean_rad)) % 360.0
    # Tiny negative atan2 results can become 360.0 after modulo; map to 0
    # so the output stays in [0, 360) as contracted.
    if mean_deg >= 360.0 - 1e-9:
        mean_deg = 0.0
    return mean_deg


def _validate_and_prepare_dates(hourly: pd.DataFrame) -> pd.Series:
    """Validate DATE and return a timezone-naive datetime64 Series (UTC)."""
    if "DATE" not in hourly.columns:
        raise ValueError(
            "Column 'DATE' is required for daily aggregation but is missing."
        )

    if hourly.empty:
        raise ValueError("Cannot aggregate an empty hourly DataFrame.")

    raw = hourly["DATE"]
    # Convert without silently inventing NaT for bad values.
    if pd.api.types.is_datetime64_any_dtype(raw):
        dates = pd.Series(pd.to_datetime(raw, utc=False), index=hourly.index)
        # Strip timezone if present — contract remains UTC-labelled naive.
        if getattr(dates.dt, "tz", None) is not None:
            dates = dates.dt.tz_convert("UTC").dt.tz_localize(None)
    else:
        try:
            dates = pd.to_datetime(raw, errors="raise", utc=False)
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(
                f"Invalid DATE values for daily aggregation: {exc}"
            ) from exc
        dates = pd.Series(dates, index=hourly.index)

    if dates.isna().any():
        bad = dates[dates.isna()].index.tolist()[:5]
        raise ValueError(
            f"Invalid DATE values (NaT) at index positions: {bad}"
        )

    # Strict hourly alignment.
    not_hourly = (
        (dates.dt.minute != 0)
        | (dates.dt.second != 0)
        | (dates.dt.microsecond != 0)
    )
    if not_hourly.any():
        sample = dates.loc[not_hourly].iloc[0]
        raise ValueError(
            "Timestamps must be aligned on the hour "
            f"(minute=second=microsecond=0); got {sample}."
        )

    if dates.duplicated().any():
        dup = dates[dates.duplicated(keep=False)].iloc[0]
        raise ValueError(
            "Duplicate timestamps are forbidden for daily aggregation "
            f"(would bias sums and means); found duplicate at {dup}."
        )

    return dates


def _aggregate_series(values: pd.Series, ops: tuple[str, ...]) -> dict[str, float]:
    """Compute named aggregates for one variable over one day."""
    result: dict[str, float] = {}
    finite = values.dropna()
    count = int(finite.shape[0])
    for op in ops:
        if op == "MEAN":
            result["MEAN"] = float(finite.mean()) if count else float("nan")
        elif op == "MIN":
            result["MIN"] = float(finite.min()) if count else float("nan")
        elif op == "MAX":
            result["MAX"] = float(finite.max()) if count else float("nan")
        elif op == "SUM":
            # min_count=1 → all-NaN day yields NaN, not 0.
            result["SUM"] = float(values.sum(min_count=1))
        else:  # pragma: no cover - internal invariant
            raise ValueError(f"Unknown aggregation op: {op}")
    result["COUNT"] = count
    return result


def _flag_day_summary(flag_series: pd.Series) -> tuple[int, str]:
    """Return (count of flagged hours, pipe-joined unique codes)."""
    codes_seen: set[str] = set()
    flagged_hours = 0

    for raw in flag_series:
        if raw is None:
            continue
        try:
            if pd.isna(raw):
                continue
        except (TypeError, ValueError):
            pass
        text = str(raw).strip()
        if not text or text.lower() == "nan":
            continue
        flagged_hours += 1
        for code in text.split("|"):
            code = code.strip()
            if code:
                codes_seen.add(code)

    if not codes_seen:
        return flagged_hours, ""

    ordered: list[str] = []
    for known in _FLAG_CODE_ORDER:
        if known in codes_seen:
            ordered.append(known)
            codes_seen.discard(known)
    # Unknown codes: deterministic alphabetical order.
    ordered.extend(sorted(codes_seen))
    return flagged_hours, "|".join(ordered)


def aggregate_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    """Aggregate a canonical hourly DataFrame into a canonical daily one.

    Args:
        hourly: Hourly meteorological DataFrame.  Must contain a ``DATE``
            column.  Must not be mutated by this function.

    Returns:
        Daily DataFrame with one row per UTC calendar day from the first
        to the last observed date (inclusive), including fully missing
        days materialized with ``HOURS_PRESENT = 0`` and NaN meteorology.

    Raises:
        ValueError: On missing DATE, empty input, invalid dates, non-hourly
            timestamps, or duplicate timestamps.
    """
    dates = _validate_and_prepare_dates(hourly)

    work = hourly.copy(deep=False)
    work = work.assign(_DATE=dates)
    work["_DAY"] = work["_DATE"].dt.normalize()

    day_start = work["_DAY"].min()
    day_end = work["_DAY"].max()
    all_days = pd.date_range(day_start, day_end, freq="D")

    present_vars = [v for v in _VARIABLE_ORDER if v in work.columns]
    flag_cols = sorted(
        c for c in work.columns if c.startswith("FLAG_") and not c.endswith(
            ("_COUNT", "_CODES")
        )
    )

    rows: list[dict] = []
    grouped = {day: grp for day, grp in work.groupby("_DAY", sort=True)}

    for day in all_days:
        grp = grouped.get(day)
        hours_present = 0 if grp is None else int(len(grp))
        row: dict = {
            "DATE": day,
            "HOURS_EXPECTED": 24,
            "HOURS_PRESENT": hours_present,
            "COMPLETENESS_PCT": 100.0 * hours_present / 24.0,
        }

        for var in present_vars:
            ops = _AGG_SPECS[var]
            if grp is None:
                for op in ops:
                    row[f"{var}_{op}"] = float("nan")
                row[f"{var}_COUNT"] = 0
                continue

            series = grp[var]
            if var == "DD":
                # Circular mean; COUNT still counts non-NaN angles.
                finite = series.dropna()
                count = int(finite.shape[0])
                row["DD_MEAN"] = (
                    circular_mean_degrees(finite.to_numpy())
                    if count
                    else float("nan")
                )
                row["DD_COUNT"] = count
            else:
                agg = _aggregate_series(series, ops)
                for op in ops:
                    row[f"{var}_{op}"] = agg[op]
                row[f"{var}_COUNT"] = agg["COUNT"]

        for flag_col in flag_cols:
            count_col = f"{flag_col}_COUNT"
            codes_col = f"{flag_col}_CODES"
            if grp is None:
                row[count_col] = 0
                row[codes_col] = ""
            else:
                count, codes = _flag_day_summary(grp[flag_col])
                row[count_col] = count
                row[codes_col] = codes

        rows.append(row)

    daily = pd.DataFrame(rows)

    # Stable column order.
    meta = ["DATE", "HOURS_EXPECTED", "HOURS_PRESENT", "COMPLETENESS_PCT"]
    meteo_cols: list[str] = []
    for var in present_vars:
        for op in _AGG_SPECS[var]:
            meteo_cols.append(f"{var}_{op}")
        meteo_cols.append(f"{var}_COUNT")
    flag_out: list[str] = []
    for flag_col in flag_cols:
        flag_out.append(f"{flag_col}_COUNT")
        flag_out.append(f"{flag_col}_CODES")

    ordered = meta + meteo_cols + flag_out
    # Keep any unexpected extras at the end (defensive).
    extras = [c for c in daily.columns if c not in ordered]
    return daily[ordered + extras]
