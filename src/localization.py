"""French localization for user-facing data restitution.

Internal technical codes (``T``, ``RR1``, ``MISSING``, …) remain the
canonical representation in DatasetManager, quality checks, and reports.
This module maps those codes to French labels only at export / display time.

PR-1 covers hourly CSV export. Daily aggregation belongs to PR-2.
"""

from __future__ import annotations

from typing import Any, Mapping

import pandas as pd

# ---------------------------------------------------------------------------
# Human-readable variable labels (documentation / UI later)
# ---------------------------------------------------------------------------

VARIABLE_LABELS_FR: dict[str, str] = {
    "DATE": "Date et heure",
    "T": "Température de l'air",
    "TD": "Température du point de rosée",
    "U": "Humidité relative",
    "UABS": "Humidité absolue",
    "PSTAT": "Pression à la station",
    "GLO": "Rayonnement global",
    "DIR": "Rayonnement direct",
    "DIF": "Rayonnement diffus",
    "INFRAR": "Rayonnement infrarouge",
    "N": "Nébulosité",
    "DD": "Direction du vent",
    "FF": "Vitesse du vent",
    "RR1": "Précipitations horaires",
}

# ---------------------------------------------------------------------------
# Machine-friendly CSV column names (ASCII, units in suffix)
# ---------------------------------------------------------------------------

VARIABLE_EXPORT_COLUMNS_FR: dict[str, str] = {
    "DATE": "Date_heure",
    "PSTAT": "Pression_station_hPa",
    "T": "Temperature_air_C",
    "UABS": "Humidite_absolue_g_m3",
    "U": "Humidite_relative_pct",
    "TD": "Temperature_point_rosee_C",
    "GLO": "Rayonnement_global_W_m2",
    "DIR": "Rayonnement_direct_W_m2",
    "DIF": "Rayonnement_diffus_W_m2",
    "N": "Nebulosite_octas",
    "INFRAR": "Rayonnement_infrarouge_W_m2",
    "DD": "Direction_vent_deg",
    "FF": "Vitesse_vent_m_s",
    "RR1": "Precipitations_horaires_mm",
}

# ---------------------------------------------------------------------------
# Station metadata comment labels (#Identifiant, #Nom, …)
# ---------------------------------------------------------------------------

STATION_METADATA_LABELS_FR: dict[str, str] = {
    "ID": "Identifiant",
    "Nom": "Nom",
    "Altitude": "Altitude",
    "Latitude": "Latitude",
    "Longitude": "Longitude",
    "DateDebut": "Date_debut",
    "DateFin": "Date_fin",
}

# ---------------------------------------------------------------------------
# Quality flag codes → French restitution values
# ---------------------------------------------------------------------------

QUALITY_FLAG_LABELS_FR: dict[str, str] = {
    "MISSING": "MANQUANT",
    "ABSURD": "HORS_BORNES",
    "JUMP": "VARIATION_BRUTALE",
    "PLATEAU": "PLATEAU",
    "CONTEXTUAL": "ANOMALIE_CONTEXTUELLE",
}

# FLAG_{var} column names in the exported CSV
QUALITY_FLAG_EXPORT_COLUMNS_FR: dict[str, str] = {
    "FLAG_PSTAT": "Qualite_Pression_station",
    "FLAG_T": "Qualite_Temperature_air",
    "FLAG_UABS": "Qualite_Humidite_absolue",
    "FLAG_U": "Qualite_Humidite_relative",
    "FLAG_TD": "Qualite_Temperature_point_rosee",
    "FLAG_GLO": "Qualite_Rayonnement_global",
    "FLAG_DIR": "Qualite_Rayonnement_direct",
    "FLAG_DIF": "Qualite_Rayonnement_diffus",
    "FLAG_N": "Qualite_Nebulosite",
    "FLAG_INFRAR": "Qualite_Rayonnement_infrarouge",
    "FLAG_DD": "Qualite_Direction_vent",
    "FLAG_FF": "Qualite_Vitesse_vent",
    "FLAG_RR1": "Qualite_Precipitations",
}


def translate_quality_flags(value: Any) -> Any:
    """Translate pipe-separated quality flag codes to French.

    - Empty string ``""`` is preserved.
    - ``NaN`` / missing scalars are preserved.
    - Known codes are mapped via ``QUALITY_FLAG_LABELS_FR``.
    - Unknown codes are left unchanged (deterministic, non-raising).
    - Multi-flag values (``ABSURD|CONTEXTUAL``) translate each segment.
    """
    if value is None:
        return None
    try:
        if pd.isna(value):
            return value
    except (TypeError, ValueError):
        pass
    if value == "":
        return ""

    parts = str(value).split("|")
    return "|".join(QUALITY_FLAG_LABELS_FR.get(part, part) for part in parts)


def export_column_name(column: str) -> str:
    """Return the French export column name for an internal column."""
    if column in VARIABLE_EXPORT_COLUMNS_FR:
        return VARIABLE_EXPORT_COLUMNS_FR[column]
    if column in QUALITY_FLAG_EXPORT_COLUMNS_FR:
        return QUALITY_FLAG_EXPORT_COLUMNS_FR[column]
    if column.startswith("FLAG_"):
        var = column[5:]
        base = VARIABLE_EXPORT_COLUMNS_FR.get(var)
        if base is not None:
            # Strip trailing unit suffixes for a stable Qualite_* name.
            for suffix in (
                "_hPa",
                "_C",
                "_g_m3",
                "_pct",
                "_W_m2",
                "_octas",
                "_deg",
                "_m_s",
                "_mm",
            ):
                if base.endswith(suffix):
                    base = base[: -len(suffix)]
                    break
            return f"Qualite_{base}"
    return column


def prepare_french_csv_export(
    data: pd.DataFrame,
    *,
    variable_columns: Mapping[str, str] | None = None,
    flag_columns: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Return a localized copy of *data* for French CSV export.

    Does not mutate *data*. Internal codes and flag values on the source
    DataFrame remain unchanged.
    """
    variable_columns = variable_columns or VARIABLE_EXPORT_COLUMNS_FR
    flag_columns = flag_columns or QUALITY_FLAG_EXPORT_COLUMNS_FR

    export = data.copy()

    flag_cols = [c for c in export.columns if c.startswith("FLAG_")]
    for col in flag_cols:
        export[col] = export[col].map(translate_quality_flags)

    rename_map: dict[str, str] = {}
    for col in export.columns:
        if col in variable_columns:
            rename_map[col] = variable_columns[col]
        elif col in flag_columns:
            rename_map[col] = flag_columns[col]
        elif col.startswith("FLAG_"):
            rename_map[col] = export_column_name(col)

    return export.rename(columns=rename_map)
