# Localization

## Principe

Les **codes techniques internes** restent stables et inchangés dans
`DatasetManager`, les contrôles qualité, l’agrégation journalière, les
calculs et l’API :

```text
T, TD, U, UABS, PSTAT, GLO, DIR, DIF, INFRAR, N, DD, FF, RR1
T_MEAN, RR1_SUM, FLAG_T_CODES, …
MISSING, ABSURD, JUMP, PLATEAU, CONTEXTUAL
```

Les **libellés français** interviennent uniquement dans la couche de
restitution (export CSV utilisateur, rapport PDF de contrôle qualité),
via `src/localization.py`.

```text
codes internes stables  ≠  libellés de restitution français
```

| Interne (canonique) | Externe (CSV / PDF FR) |
|---------------------|------------------------|
| `T_MEAN` | `Temperature_moyenne_C` |
| `RR1_SUM` | `Precipitations_cumul_mm` |
| `FLAG_T_CODES` | `Codes_qualite_temperature` |
| `FLAG_T_COUNT` | `Nb_heures_signalees_temperature` |
| `MISSING` | `MANQUANT` (PDF / CSV) |
| `ABSURD` | `HORS_BORNES` (PDF / CSV) |
| `JUMP` | `VARIATION_BRUTALE` (PDF / CSV) |
| `PLATEAU` | `PLATEAU` (PDF / CSV) |
| `CONTEXTUAL` | `ANOMALIE_CONTEXTUELLE` (PDF / CSV) |

## Périmètre des PR

| PR | Contenu |
|----|---------|
| PR-1 | Export horaire français (`DONNEES_HORAIRES_*`) |
| PR-2 | Moteur journalier canonique (`aggregate_daily`) |
| PR-3 | Export journalier français (`DONNEES_JOURNALIERES_*`) |
| PR-4 | Rapport de contrôle qualité français (`controle_qualite.pdf`) |

## Export CSV horaire (PR-1)

- Fonction : `prepare_french_csv_export(hourly)`
- Encodage : UTF-8
- Séparateur de champs : virgule (défaut pandas) — inchangé
- Séparateur décimal : point — inchangé
- Timestamps horaires complets conservés
- Toutes les colonnes `FLAG_*` voient leurs *valeurs* traduites
- Les fichiers temporaires API `command_*_RAW_DATA.csv` ne sont pas concernés

## Export CSV journalier (PR-3)

- Fonction dédiée : `prepare_french_daily_csv_export(daily)`
  (**ne pas** réutiliser `prepare_french_csv_export` sur le journalier)
- Agrégation : uniquement via `aggregate_daily` (PR-2) — aucune logique
  mean/min/max/sum/circular recopiée dans la couche d’export
- Colonnes `FLAG_*_CODES` : valeurs traduites (`MISSING` → `MANQUANT`, …)
- Colonnes `FLAG_*_COUNT` : entiers **jamais** passés à
  `translate_quality_flags`
- Date exportée en ISO `YYYY-MM-DD` (pas `JJ/MM/AAAA`) : non ambiguë,
  triable lexicalement, portable pandas/R/Excel
- Métadonnées CSV supplémentaires : `#Granularite`, `#Fuseau_horaire`,
  `#Heures_attendues_par_jour`
- Le DataFrame journalier canonique n’est **pas** muté

## Rapport de contrôle qualité (PR-4)

- Fichier : `controle_qualite.pdf` (anciennement `quality_checks.pdf`)
- Fonction inchangée : `generate_quality_pdf(...)`
- Les **codes internes** dans `all_checks['flags']` restent anglais :
  `MISSING`, `ABSURD`, `JUMP`, `PLATEAU`, `CONTEXTUAL`
- Les **libellés du PDF** utilisent `VARIABLE_LABELS_FR`,
  `QUALITY_FLAG_LABELS_FR`, `STATION_METADATA_LABELS_FR`
- Seuils, masques et algorithmes QC : strictement inchangés
- Noms PNG : `controle_qualite_couverture.png`,
  `controle_qualite_<VAR>.png`, etc. (suffixe technique = code variable)

## Rôles des fichiers

| Fichier | Rôle |
|---------|------|
| `DONNEES_JOURNALIERES_*` | Restitution principale destinée à l’utilisateur |
| `DONNEES_HORAIRES_*` | Détail horaire / contrôle qualité / traçabilité |
| `controle_qualite.pdf` | Rapport de contrôle qualité (présentation française) |
