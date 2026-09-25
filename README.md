# MeteoFrance API Client

Client Python de données météorologiques Météo-France / NOAA,
avec restitution française et export journalier principal.

Fork adapté de [`Samy-K/MeteoFrance_API_Client`](https://github.com/Samy-K/MeteoFrance_API_Client)
pour une restitution française et des données journalières.
Ce projet n’est affilié ni à Météo-France ni à la NOAA.

Deux sources complémentaires :

- **Météo-France DPClim** — réseau national français (~4 000 stations,
  métropole + outre-mer).
- **NOAA ISD-Lite** — NCEI Integrated Surface Database (~26 000 stations
  mondiales, données horaires souvent depuis les années 1970 pour les
  grands aéroports).

Pour chaque station sélectionnée, l'outil produit :

1. **CSV journalier français** — restitution principale
2. **CSV horaire français** — détail et traçabilité
3. **rapport de contrôle qualité** (`controle_qualite.pdf`)
4. **fiche climatologique** (`fiche_climatologique.pdf`)

Deux interfaces sont disponibles : une **interface graphique** (PyQt6) et une
**interface en ligne de commande**. Les deux sont en français. La GUI
affiche par défaut l’aperçu journalier, avec accès à la vue horaire détaillée.

---

## Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration) — [Météo-France token setup](#météo-france-api-token--step-by-step)
- [First-time setup — station catalogues](#first-time-setup--station-catalogues)
- [Usage — GUI](#usage--gui)
- [Usage — CLI](#usage--cli)
- [Output files](#output-files)
- [Architecture](#architecture)
- [Data sources and variables](#data-sources-and-variables)
- [Quality control methodology](#quality-control-methodology)
- [License](#license)

---

## Requirements

- Python ≥ 3.10
- Python 3.12 recommandé et validé sur dev1
- [`pandas`](https://pandas.pydata.org/) ≥ 2.0
- [`requests`](https://docs.python-requests.org/)
- [`matplotlib`](https://matplotlib.org/)
- [`numpy`](https://numpy.org/)
- [`PyQt6`](https://pypi.org/project/PyQt6/) ≥ 6.5 *(GUI only)*
- [`PyQt6-WebEngine`](https://pypi.org/project/PyQt6-WebEngine/) ≥ 6.5 *(interactive map)*

---

## Installation

```bash
git clone https://github.com/Bjonat/MeteoFrance_API_Client.git
cd MeteoFrance_API_Client
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Windows (PowerShell) :

```powershell
git clone https://github.com/Bjonat/MeteoFrance_API_Client.git
cd MeteoFrance_API_Client
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Development

Pour la suite de tests, l’environnement contributeur Ubuntu/dev1 et les
smokes GUI headless, voir [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) et
[docs/VALIDATION.md](docs/VALIDATION.md).

---

## Configuration

### Météo-France API token — step by step

> La source NOAA ISD-Lite ne nécessite **aucune credential** — ignorez cette
> section si vous n’utilisez que les données NOAA mondiales.

1. **Créer un compte** sur <https://portail-api.meteofrance.fr/web/en/>

2. **S’abonner à l’API Climatological Data** (gratuit) :
   *Climatology → Climatological data → Subscribe for free*

3. **Générer un token** :
   Aller sur <https://portail-api.meteofrance.fr/web/en/dashboard>
   (*Account → My APIs*), puis **Generate Token** et copier le résultat.

4. **Configurer le token** — l’une des options :
   - Ouvrir `API_config.txt` et coller le token après `TOKEN =`
   - Dans la GUI, cliquer **Configurer l’API…**, coller le *TOKEN*, puis
     *Enregistrer*

```ini
[Parameters]
APPLICATION_ID =                                               ; leave blank if using token only
DATA_SERVER    = https://public-api.meteofrance.fr/public/DPClim/v1
TOKEN          = <paste your token here>
```

> **Durée de vie du token** : les tokens statiques n’expirent pas, mais
> peuvent être révoqués et régénérés depuis le tableau de bord.
> Si `APPLICATION_ID` est aussi renseigné (OAuth2 client credentials), le
> client récupère automatiquement un nouveau token sur toute réponse HTTP 401.

---

## First-time setup — station catalogues

Deux catalogues locaux sont nécessaires avant le premier lancement.

### Météo-France stations (~25 min)

Interroge l’API DPClim pour ~4 000 stations tous départements :

```bash
python src/fetch_mf_stations.py
```

Sortie : `weather_stations_infos/mf_stations.csv`

Le script gère la **reprise / checkpoint** : en cas d’interruption, un
relancement reprend sans tout recommencer.

### NOAA ISD stations (quelques secondes)

Télécharge le catalogue public NOAA ISD en une requête HTTP :

```bash
python src/fetch_isd_stations.py
```

Sortie : `weather_stations_infos/isd_stations.csv`

Relancer à tout moment pour rafraîchir le catalogue.

---

## Usage — GUI

```bash
python main_gui.py
```

L’interface graphique est le point d’entrée recommandé.

### Layout

Fenêtre en deux panneaux :

- **Panneau gauche** — configuration : source de données, credentials API,
  recherche de station, plage d’années, bouton de téléchargement.
- **Panneau droit** — journal d’activité (temps réel, coloré par niveau) et
  panneau de résultats (aperçu du jeu + boutons PDF).

### Station selection

Cinq modes de recherche, via boutons radio :

| Mode | Description |
|------|-------------|
| **Carte interactive** *(défaut)* | Carte Leaflet plein écran avec stations MF (bleu) et ISD (vert). Cliquer un marqueur, puis sélectionner la station dans la popup. |
| Par département | Liste des stations MF d’un département français. |
| Par identifiant de station | Saisie directe d’un identifiant DPClim connu. |
| Par nom | Recherche par sous-chaîne dans le catalogue local. |
| Par coordonnées | 10 stations les plus proches (distance haversine). |

Lorsqu’une station est choisie sur la carte, la **source de données** est
mise à jour automatiquement (MF ou ISD).

### Download and reports

1. Sélectionner une station et ajuster la plage d’années.
2. Cliquer **Télécharger et générer les rapports**.
3. Le téléchargement tourne en arrière-plan — le journal affiche la progression.
4. À la fin, le panneau de résultats propose :
   - un résumé de station ;
   - un aperçu **Vue journalière (principale)** (basculable vers
     **Vue horaire (détail)** — 50 premières lignes) ;
   - les boutons **Ouvrir le rapport de contrôle qualité**,
     **Ouvrir la fiche climatologique**,
     **Ouvrir le dossier de sortie**.

---

## Usage — CLI

```bash
python main.py
```

Script interactif :

```
  Sélectionnez la source de données :

    [1]  Météo-France (API DPClim — stations françaises)
    [2]  NOAA ISD-Lite (base mondiale)
```

### Météo-France flow

1. Choisir un mode de sélection :
   - **Par département** — stations d’un département français.
   - **Par identifiant** — saisie directe d’un ID DPClim.
   - **Par nom** — recherche par sous-chaîne (nécessite `mf_stations.csv`).
   - **Par coordonnées** — 10 stations les plus proches (nécessite `mf_stations.csv`).
2. Confirmer la plage d’années.
3. Confirmer la création de commande.
4. Une commande par année est créée, interrogée, puis téléchargée.

### NOAA ISD flow

1. Choisir un mode de recherche :
   - **Par nom** — recherche insensible à la casse.
   - **Par coordonnées** — stations les plus proches (haversine).
2. Confirmer la plage d’années.
3. Un fichier `.gz` par année est téléchargé et décompressé en mémoire —
   aucun fichier intermédiaire.

### Coordinate input formats

| Format | Example | Notes |
|--------|---------|-------|
| Decimal, dot separator | `48.85` / `-2.35` | Standard decimal notation |
| Decimal, comma separator | `48,85` / `-2,35` | French locale style |
| With degree symbol | `48.85°` / `48,85°` | Degree sign optional |
| With cardinal suffix | `44.38°N` / `4.64°E` | N/S/E/W appended |
| With space before cardinal | `44.38° N` / `4.64° E` | Space between ° and letter |
| South / West → negative | `44.38°S` → `-44.38` / `4.64°W` → `-4.64` | S and W flip the sign |

---

## Output files

Tous les fichiers sont écrits dans `out_{station_id}_{station_name}/` :

| File | Description |
|------|-------------|
| `DONNEES_JOURNALIERES_*.csv` | Restitution principale : agrégation journalière UTC, colonnes françaises, métadonnées `#`. |
| `DONNEES_HORAIRES_*.csv` | Détail horaire pour traçabilité / QC, avec colonnes `Qualite_*`. |
| `controle_qualite.pdf` | Rapport de contrôle qualité multi-pages (français). |
| `fiche_climatologique.pdf` | Fiche climatologique multi-pages (français). |
| `sheets/*.png` | Pages A4 exportées (150 dpi). |
| `figs/*.png` | Sous-figures individuelles (300 dpi). |

### CSV journalier

Chaque ligne représente une **journée UTC 00:00–23:00** avec **24 heures
attendues** et un indicateur de **complétude temporelle**.

Principes d’agrégation (détail dans
[docs/DAILY_AGGREGATION.md](docs/DAILY_AGGREGATION.md)) :

- `T` → moyenne / min / max
- `RR1` → cumul
- `DD` → moyenne circulaire

---

## Architecture

### Entry points

| File | Description |
|------|-------------|
| `main_gui.py` | GUI entry point (PyQt6) |
| `main.py` | CLI entry point |

### Core modules (`src/`)

| File | Description |
|------|-------------|
| `mf_client.py` | Météo-France DPClim API client — token and OAuth2 auth, order placement, polling |
| `isd_client.py` | NOAA ISD-Lite client — catalogue search, yearly `.gz` download and parsing |
| `data_handler.py` | `DatasetManager` — subset, quality flags, hourly + daily CSV export |
| `daily_aggregation.py` | Hourly-to-daily meteorological aggregation (canonical engine) |
| `localization.py` | French restitution labels for hourly and daily CSV export |
| `data_quality_report.py` | Quality-control PDF generator |
| `data_facts_report.py` | Climatological factsheet PDF generator |
| `station_selector.py` | Station catalogue helpers shared by the CLI and GUI |
| `utils.py` | Shared utilities — Mann-Kendall trend test, solar geometry, coordinate parsing |
| `fetch_mf_stations.py` | One-time script — builds `mf_stations.csv` (resume/checkpoint supported) |
| `fetch_isd_stations.py` | One-time script — builds `isd_stations.csv` |

### GUI modules (`src/gui/`)

| File | Description |
|------|-------------|
| `main_window.py` | `MainWindow` — top-level window, log handler, API config dialog |
| `station_selector_widget.py` | Station search widget — all five search modes |
| `map_widget.py` | Leaflet.js interactive map (`MapWidget` + `MapDialog`) |
| `download_worker.py` | Background download thread (`QThread`) |
| `results_widget.py` | Results panel — dataset preview and PDF report buttons |

### Data files

| File | Description |
|------|-------------|
| `weather_stations_infos/mf_stations.csv` | Météo-France station catalogue (generated by `fetch_mf_stations.py`) |
| `weather_stations_infos/isd_stations.csv` | NOAA ISD station catalogue (generated by `fetch_isd_stations.py`) |
| `API_config.txt` | Météo-France API credentials (not committed to git) |

---

## Data sources and variables

### Météo-France DPClim — variables available

| Code | Description | Unit |
|------|-------------|------|
| `T` | 2 m air temperature | °C |
| `TD` | Dew-point temperature | °C |
| `U` | Relative humidity | % |
| `UABS` | Absolute humidity | g/m³ |
| `PSTAT` | Station pressure | hPa |
| `GLO` | Global solar radiation | W/m² |
| `DIR` | Direct solar radiation | W/m² |
| `DIF` | Diffuse solar radiation | W/m² |
| `INFRAR` | Downwelling infrared radiation | W/m² |
| `N` | Cloud cover | oktas |
| `DD` | Wind direction | ° |
| `FF` | Wind speed | m/s |
| `RR1` | Hourly precipitation | mm |

Full field documentation: <https://portail-api.meteofrance.fr/web/en/>


### NOAA ISD-Lite — variables available

| Code | Description | Unit |
|------|-------------|------|
| `T` | 2 m air temperature | °C |
| `TD` | Dew-point temperature | °C |
| `U` | Relative humidity (derived) | % |
| `UABS` | Absolute humidity (derived) | g/m³ |
| `PSTAT` | Sea-level pressure (SLP) | hPa |
| `DD` | Wind direction | ° |
| `FF` | Wind speed | m/s |
| `N` | Sky cover | oktas |
| `RR1` | Hourly liquid precipitation | mm |

`U` et `UABS` sont dérivés de `T` et `TD` via l’approximation
August-Roche-Magnus. Les variables de rayonnement (`GLO`, `DIR`, `DIF`,
`INFRAR`) sont absentes d’ISD-Lite — la page rayonnement de la fiche est
ignorée automatiquement.

---

## Quality control methodology

Cinq types de drapeaux sont appliqués à chaque variable indépendamment.

Les codes ci-dessous sont des **codes internes techniques** ; ils ne
correspondent pas aux **libellés français de restitution** exportés dans
les CSV (`Qualite_*`) et les PDF.

| Flag | Description |
|------|-------------|
| `MISSING` | Timestamp present but no measurement recorded. |
| `ABSURD` | Value outside variable-specific physical bounds. |
| `JUMP` | Hourly change exceeds the maximum allowed delta. |
| `PLATEAU` | Too many consecutive identical values (sensor freeze). |
| `CONTEXTUAL` | Statistical outlier vs. typical (month, hour) distribution via Q1 − 3 × IQR / Q3 + 3 × IQR. |

Cross-variable coherence checks are also performed:

| Check | Condition |
|-------|-----------|
| TD > T | Dew point above air temperature — thermodynamically impossible. |
| GLO > DIR + DIF | Global radiation exceeds component sum by more than 20 W/m². |
| RR1 > 0, U = 0 | Precipitation recorded with zero relative humidity. |
| GLO at night | Global radiation > 5 W/m² during astronomical night. |

Les codes internes sont stockés dans des colonnes `FLAG_{var}` du jeu
canonique. Plusieurs drapeaux sur la même observation sont séparés par `|`
(ex. `ABSURD|CONTEXTUAL`).

---

## License

This project is licensed under the **Apache License 2.0**.
See the [LICENSE](LICENSE) file for details.

Fork adapté pour restitution française et données journalières.

---

*Author: Samy KRAIEM — 2024–2026*
