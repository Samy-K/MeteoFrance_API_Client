# Development

## Baseline

```text
Upstream :
Samy-K/MeteoFrance_API_Client

Baseline fork :
4101aafd72f35c061ce32e86809fe595c420e64c
```

## Environnement recommandé

```text
Python ≥ 3.10
Python 3.12 recommandé et validé sur dev1
```

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

## Ubuntu / dev1 — GUI headless

Sur un VPS sans affichage, le chargement de PyQt6 / QtWebEngine nécessite notamment :

```bash
sudo apt install -y libegl1 libxtst6
```

Ces bibliothèques système permettent d'importer les modules GUI en mode offscreen ;
elles ne lancent pas d'interface interactive.

## Tests

La suite automatisée n'a besoin d'aucun accès API, d'aucun token Météo-France,
d'aucun fichier `API_config.txt`, et d'aucun téléchargement NOAA.
Les fixtures utilisent uniquement des données météorologiques synthétiques.

```bash
MPLBACKEND=Agg QT_QPA_PLATFORM=offscreen pytest -q
```

Voir aussi [VALIDATION.md](VALIDATION.md).

## Compilation

```bash
python -m compileall -q main.py main_gui.py src
```

## Localisation française

Voir [LOCALIZATION.md](LOCALIZATION.md) : codes internes stables vs libellés
d’export / restitution.

Progression du fork :

```text
PR-1 → CSV horaire FR
PR-2 → moteur journalier
PR-3 → CSV journalier FR
PR-4 → contrôle qualité FR
PR-5 → fiche climatologique FR
PR-6 → GUI / CLI FR
PR-7 → validation finale
```

## Smoke import GUI

```bash
QT_QPA_PLATFORM=offscreen python - <<'PY'
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWebEngineWidgets import QWebEngineView
from src.gui.results_widget import ResultsWidget
print("Imports GUI/PyQt6: OK")
PY
```
