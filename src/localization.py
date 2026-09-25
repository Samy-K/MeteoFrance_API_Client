"""French localization for user-facing data restitution.

Internal technical codes (``T``, ``RR1``, ``MISSING``, ``T_MEAN``, …) remain
the canonical representation in DatasetManager, quality checks, daily
aggregation, and reports.  This module maps those codes to French labels
only at export / display time.

PR scope
--------
* PR-1 — hourly French CSV (``DONNEES_HORAIRES_*``)
* PR-2 — canonical daily aggregation engine (no localization)
* PR-3 — daily French CSV (``DONNEES_JOURNALIERES_*``)
* PR-4 — French quality-control PDF (``controle_qualite.pdf``)
* PR-5 — French climatological factsheet (``fiche_climatologique.pdf``)
* PR-6 — French GUI/CLI + daily default preview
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
# Machine-friendly CSV column names (ASCII, units in suffix) — hourly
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
# Daily CSV column names (ASCII, units in suffix) — PR-3
# ---------------------------------------------------------------------------
# Date values are exported as ISO ``YYYY-MM-DD`` (not JJ/MM/AAAA) so the
# field stays unambiguous, lexically sortable, and portable across
# pandas / R / Excel regardless of regional settings.

DAILY_EXPORT_COLUMNS_FR: dict[str, str] = {
    # Metadata / completeness
    "DATE": "Date",
    "HOURS_EXPECTED": "Heures_attendues",
    "HOURS_PRESENT": "Heures_presentes",
    "COMPLETENESS_PCT": "Completude_pct",
    # Temperature
    "T_MEAN": "Temperature_moyenne_C",
    "T_MIN": "Temperature_minimale_C",
    "T_MAX": "Temperature_maximale_C",
    "T_COUNT": "Nb_mesures_temperature",
    # Dew point
    "TD_MEAN": "Point_rosee_moyen_C",
    "TD_MIN": "Point_rosee_minimal_C",
    "TD_MAX": "Point_rosee_maximal_C",
    "TD_COUNT": "Nb_mesures_point_rosee",
    # Relative humidity
    "U_MEAN": "Humidite_relative_moyenne_pct",
    "U_MIN": "Humidite_relative_minimale_pct",
    "U_MAX": "Humidite_relative_maximale_pct",
    "U_COUNT": "Nb_mesures_humidite_relative",
    # Absolute humidity
    "UABS_MEAN": "Humidite_absolue_moyenne_g_m3",
    "UABS_COUNT": "Nb_mesures_humidite_absolue",
    # Station pressure
    "PSTAT_MEAN": "Pression_station_moyenne_hPa",
    "PSTAT_MIN": "Pression_station_minimale_hPa",
    "PSTAT_MAX": "Pression_station_maximale_hPa",
    "PSTAT_COUNT": "Nb_mesures_pression_station",
    # Wind speed
    "FF_MEAN": "Vitesse_vent_moyenne_m_s",
    "FF_MAX": "Vitesse_vent_maximale_m_s",
    "FF_COUNT": "Nb_mesures_vitesse_vent",
    # Wind direction (degrees — no cardinal conversion)
    "DD_MEAN": "Direction_vent_moyenne_deg",
    "DD_COUNT": "Nb_mesures_direction_vent",
    # Precipitation (cumul — never "moyenne")
    "RR1_SUM": "Precipitations_cumul_mm",
    "RR1_COUNT": "Nb_mesures_precipitations",
    # Cloudiness
    "N_MEAN": "Nebulosite_moyenne_octas",
    "N_COUNT": "Nb_mesures_nebulosite",
    # Global radiation (W/m² flux — no Wh/m² energy conversion)
    "GLO_MEAN": "Rayonnement_global_moyen_W_m2",
    "GLO_MAX": "Rayonnement_global_maximal_W_m2",
    "GLO_COUNT": "Nb_mesures_rayonnement_global",
    # Direct radiation
    "DIR_MEAN": "Rayonnement_direct_moyen_W_m2",
    "DIR_MAX": "Rayonnement_direct_maximal_W_m2",
    "DIR_COUNT": "Nb_mesures_rayonnement_direct",
    # Diffuse radiation
    "DIF_MEAN": "Rayonnement_diffus_moyen_W_m2",
    "DIF_MAX": "Rayonnement_diffus_maximal_W_m2",
    "DIF_COUNT": "Nb_mesures_rayonnement_diffus",
    # Infrared radiation
    "INFRAR_MEAN": "Rayonnement_infrarouge_moyen_W_m2",
    "INFRAR_MAX": "Rayonnement_infrarouge_maximal_W_m2",
    "INFRAR_COUNT": "Nb_mesures_rayonnement_infrarouge",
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

# FLAG_{var} column names in the exported hourly CSV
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

# Daily quality summaries: COUNT stays numeric; CODES are translated.
DAILY_QUALITY_FLAG_EXPORT_COLUMNS_FR: dict[str, str] = {
    "FLAG_PSTAT_COUNT": "Nb_heures_signalees_pression_station",
    "FLAG_PSTAT_CODES": "Codes_qualite_pression_station",
    "FLAG_T_COUNT": "Nb_heures_signalees_temperature",
    "FLAG_T_CODES": "Codes_qualite_temperature",
    "FLAG_UABS_COUNT": "Nb_heures_signalees_humidite_absolue",
    "FLAG_UABS_CODES": "Codes_qualite_humidite_absolue",
    "FLAG_U_COUNT": "Nb_heures_signalees_humidite_relative",
    "FLAG_U_CODES": "Codes_qualite_humidite_relative",
    "FLAG_TD_COUNT": "Nb_heures_signalees_point_rosee",
    "FLAG_TD_CODES": "Codes_qualite_point_rosee",
    "FLAG_GLO_COUNT": "Nb_heures_signalees_rayonnement_global",
    "FLAG_GLO_CODES": "Codes_qualite_rayonnement_global",
    "FLAG_DIR_COUNT": "Nb_heures_signalees_rayonnement_direct",
    "FLAG_DIR_CODES": "Codes_qualite_rayonnement_direct",
    "FLAG_DIF_COUNT": "Nb_heures_signalees_rayonnement_diffus",
    "FLAG_DIF_CODES": "Codes_qualite_rayonnement_diffus",
    "FLAG_N_COUNT": "Nb_heures_signalees_nebulosite",
    "FLAG_N_CODES": "Codes_qualite_nebulosite",
    "FLAG_INFRAR_COUNT": "Nb_heures_signalees_rayonnement_infrarouge",
    "FLAG_INFRAR_CODES": "Codes_qualite_rayonnement_infrarouge",
    "FLAG_DD_COUNT": "Nb_heures_signalees_direction_vent",
    "FLAG_DD_CODES": "Codes_qualite_direction_vent",
    "FLAG_FF_COUNT": "Nb_heures_signalees_vitesse_vent",
    "FLAG_FF_CODES": "Codes_qualite_vitesse_vent",
    "FLAG_RR1_COUNT": "Nb_heures_signalees_precipitations",
    "FLAG_RR1_CODES": "Codes_qualite_precipitations",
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
    """Return the French export column name for an internal hourly column."""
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


def daily_export_column_name(column: str) -> str:
    """Return the French export column name for an internal daily column."""
    if column in DAILY_EXPORT_COLUMNS_FR:
        return DAILY_EXPORT_COLUMNS_FR[column]
    if column in DAILY_QUALITY_FLAG_EXPORT_COLUMNS_FR:
        return DAILY_QUALITY_FLAG_EXPORT_COLUMNS_FR[column]
    # Fallback for unexpected FLAG_<VAR>_COUNT / _CODES columns.
    if column.startswith("FLAG_") and column.endswith("_COUNT"):
        var = column[len("FLAG_") : -len("_COUNT")].lower()
        return f"Nb_heures_signalees_{var}"
    if column.startswith("FLAG_") and column.endswith("_CODES"):
        var = column[len("FLAG_") : -len("_CODES")].lower()
        return f"Codes_qualite_{var}"
    return column


def prepare_french_csv_export(
    data: pd.DataFrame,
    *,
    variable_columns: Mapping[str, str] | None = None,
    flag_columns: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Return a localized copy of *data* for French hourly CSV export.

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


def prepare_french_daily_csv_export(
    data: pd.DataFrame,
    *,
    variable_columns: Mapping[str, str] | None = None,
    flag_columns: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Return a localized copy of a *daily* DataFrame for French CSV export.

    Unlike the hourly helper, this function:

    * renames daily aggregate columns (``T_MEAN``, ``RR1_SUM``, …);
    * translates **only** ``FLAG_*_CODES`` values (never ``FLAG_*_COUNT``,
      which are integers);
    * formats ``DATE`` as ISO ``YYYY-MM-DD`` on the export copy only.

    Does not mutate *data*.  Canonical daily columns and English flag codes
    on the source remain unchanged.
    """
    variable_columns = variable_columns or DAILY_EXPORT_COLUMNS_FR
    flag_columns = flag_columns or DAILY_QUALITY_FLAG_EXPORT_COLUMNS_FR

    export = data.copy()

    # Translate quality *codes* only — never pass COUNT integers through
    # translate_quality_flags.
    codes_cols = [
        c for c in export.columns if c.startswith("FLAG_") and c.endswith("_CODES")
    ]
    for col in codes_cols:
        export[col] = export[col].map(translate_quality_flags)

    # ISO date on the export projection only (canonical DATE stays Timestamp).
    if "DATE" in export.columns:
        export["DATE"] = pd.to_datetime(export["DATE"]).dt.strftime("%Y-%m-%d")

    rename_map: dict[str, str] = {}
    for col in export.columns:
        if col in variable_columns:
            rename_map[col] = variable_columns[col]
        elif col in flag_columns:
            rename_map[col] = flag_columns[col]
        elif col.startswith("FLAG_"):
            rename_map[col] = daily_export_column_name(col)

    return export.rename(columns=rename_map)
