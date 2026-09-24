# Daily meteorological aggregation

Business engine that projects the **canonical hourly** dataset into a
**canonical daily** dataset.

Module: [`src/daily_aggregation.py`](../src/daily_aggregation.py)

Public entry point: `aggregate_daily(hourly: pd.DataFrame) -> pd.DataFrame`

This layer does **not** write CSV files or translate columns to French.
The French daily restitution (`DONNEES_JOURNALIERES_*`) is produced by
PR-3 via `DatasetManager.save_daily_as_csv()`, which calls
`aggregate_daily` then `prepare_french_daily_csv_export`.

```text
hourly canonical DataFrame
        ↓
aggregate_daily()          ← this module (PR-2)
        ↓
daily canonical DataFrame
        ↓
prepare_french_daily_csv_export()   ← localization (PR-3)
        ↓
DONNEES_JOURNALIERES_*.csv
```

---

## Temporal convention

| Rule | Value |
|------|--------|
| Timezone interpretation | **UTC** (timezone-naive `DATE` is treated as UTC) |
| Day definition | `00:00` UTC → `23:00` UTC |
| Expected slots per day | **24** |
| Local civil day / DST | **Not applied** (no `Europe/Paris`) |

A day is therefore never 23 h or 25 h inside this engine.

---

## Grain

| Layer | Grain |
|-------|--------|
| Source | 1 row = 1 hourly observation |
| Target | 1 row = 1 UTC calendar day |

The hourly DataFrame is **never mutated**.  Daily aggregation is a
projection only.

---

## Pipeline

```text
hourly canonical DataFrame
        ↓
temporal validation
        ↓
per-variable business aggregations
        ↓
completeness control
        ↓
daily canonical DataFrame
```

---

## Input validation

`aggregate_daily` raises `ValueError` when:

| Check | Behaviour |
|-------|-----------|
| `DATE` missing | Error |
| Empty DataFrame | Error |
| Invalid / non-parseable dates | Error (no silent `NaT`) |
| Non-hourly timestamp (e.g. `12:30`) | Error |
| Duplicate timestamps | Error (no silent dedup — would bias `RR1` and means) |

---

## Completeness columns

Every daily row includes:

| Column | Rule |
|--------|------|
| `HOURS_EXPECTED` | Always `24` |
| `HOURS_PRESENT` | Number of hourly timestamps present that day |
| `COMPLETENESS_PCT` | `100 × HOURS_PRESENT / HOURS_EXPECTED` |

Examples: 24 h → 100 %, 18 h → 75 %, 0 h → 0 %.

**Presence of a timestamp ≠ presence of a measurement.**  
A day may have `HOURS_PRESENT = 24` and `T_COUNT = 20` if four temperature
values are `NaN`.

### Fully missing days

The engine materializes every calendar day from the first to the last
observed date.  A gap day appears with:

- `HOURS_PRESENT = 0`
- `COMPLETENESS_PCT = 0`
- meteorological values = `NaN`
- `*_COUNT = 0`

---

## Aggregation rules

Only variables present in the source are aggregated.  Absent columns
(e.g. radiation on NOAA ISD) simply omit their daily counterparts.

| Variable | Aggregates | Notes |
|----------|------------|--------|
| `T` | mean / min / max | + `T_COUNT` |
| `TD` | mean / min / max | + `TD_COUNT` |
| `U` | mean / min / max | + `U_COUNT` |
| `UABS` | mean | + `UABS_COUNT` |
| `PSTAT` | mean / min / max | + `PSTAT_COUNT` |
| `GLO` | mean / max | W/m² — no Wh/m² conversion |
| `DIR` | mean / max | idem |
| `DIF` | mean / max | idem |
| `INFRAR` | mean / max | idem |
| `N` | mean | no sum |
| `DD` | **circular** mean | degrees `[0, 360)`; indeterminate → `NaN` |
| `FF` | mean / max | no sum |
| `RR1` | **sum** | see NaN policy below |

Each aggregated variable also exposes `*_COUNT` = number of non-`NaN`
hourly values used.  No arbitrary validity threshold is applied here:
low counts remain visible to downstream layers.

### Column order

1. `DATE`, `HOURS_EXPECTED`, `HOURS_PRESENT`, `COMPLETENESS_PCT`
2. Meteorological families in business order:
   `PSTAT`, `T`, `UABS`, `U`, `TD`, `GLO`, `DIR`, `DIF`, `N`, `INFRAR`,
   `DD`, `FF`, `RR1`
3. For each family, aggregates stay grouped (e.g. `T_MEAN`, `T_MIN`,
   `T_MAX`, `T_COUNT`)
4. Optional `FLAG_*_COUNT` / `FLAG_*_CODES` summaries

---

## NaN policy (`NaN ≠ 0`)

Aggregations ignore `NaN` for means/mins/maxes.  If no value is available,
the aggregate is `NaN` and `*_COUNT = 0`.

**Precipitation is critical:**

| Case | `RR1_SUM` | `RR1_COUNT` |
|------|-----------|-------------|
| 24 × 0 mm | `0` | 24 |
| 24 × NaN | **`NaN`** (not 0) | 0 |
| 20 measures + 4 NaN | sum of the 20 | 20 |

Missing hours are **not** imputed as dry hours.  Implementation uses a
sum equivalent to `sum(min_count=1)`.

---

## Wind direction (`DD`)

`DD_MEAN` is a **circular mean** (sin/cos → `atan2`), never an arithmetic
mean.

- `350°` and `10°` → ≈ `0°`
- Opposite directions (e.g. `90°` / `270°`) → `NaN` (null resultant)
- Output remains degrees; no cardinal conversion in this engine

---

## Quality flags

For each existing hourly column `FLAG_<VAR>`, the daily row includes:

| Column | Meaning |
|--------|---------|
| `FLAG_<VAR>_COUNT` | Hours with at least one non-empty flag |
| `FLAG_<VAR>_CODES` | Unique codes, pipe-joined, stable order |

Canonical code order:

```text
MISSING | ABSURD | JUMP | PLATEAU | CONTEXTUAL
```

Unknown codes follow alphabetically.  Internal English codes are kept
in the canonical daily DataFrame; French translation of daily flag
summaries happens only at CSV export (PR-3).

A clean or fully missing day yields `COUNT = 0` and `CODES = ""`.

---

## Invariants

- Hourly source not mutated
- No silent deduplication
- No interpolation / imputation
- No network access
- Absent variables tolerated
- Names remain technical English (`T_MEAN`, `RR1_SUM`, …)
