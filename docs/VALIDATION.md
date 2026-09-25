# Validation

## Environnement de référence

- Ubuntu 24.04
- Python 3.12 (validé sur dev1)
- mode GUI offscreen (`QT_QPA_PLATFORM=offscreen`, `MPLBACKEND=Agg`)

## Validation automatisée

```bash
source .venv/bin/activate
python -m pip check
python -m compileall -q main.py main_gui.py src
MPLBACKEND=Agg QT_QPA_PLATFORM=offscreen pytest -q
```

## Matrice couverte

| Profil / surface | Couverture |
|------------------|------------|
| Profil MF synthétique | pipeline QC → flags → CSV horaire → CSV journalier → fiche |
| Profil NOAA synthétique (sans rayonnement) | même pipeline, sans colonnes de rayonnement artificielles |
| CSV journalier | métadonnées UTC / 24 h, colonnes françaises |
| CSV horaire | colonnes françaises + `Qualite_*` |
| Contrôle qualité | `controle_qualite.pdf` + `sheets/` / `figs/` |
| Fiche climatologique | `fiche_climatologique.pdf` |
| GUI | import / construction offscreen, libellés FR |
| CLI | localisation des libellés interactifs |

## Invariants

- aucun réseau requis pour les tests
- aucune credential requise (`API_config.txt` non nécessaire)
- fuseau UTC inchangé
- codes internes QC stables (`MISSING`, `ABSURD`, …)
- journalier = restitution principale
