# Localization

## Principe

Les **codes techniques internes** restent stables et inchangés dans
`DatasetManager`, les contrôles qualité, les calculs et l’API :

```text
T, TD, U, UABS, PSTAT, GLO, DIR, DIF, INFRAR, N, DD, FF, RR1
MISSING, ABSURD, JUMP, PLATEAU, CONTEXTUAL
```

Les **libellés français** interviennent uniquement dans la couche de
restitution (export CSV utilisateur), via `src/localization.py`.

```text
codes internes stables  ≠  libellés de restitution français
```

## Périmètre des PR

| PR | Contenu |
|----|---------|
| PR-1 | CSV horaire français (`DONNEES_HORAIRES_*`) |
| PR-2 | Agrégation journalière (hors périmètre ici) |

## Export CSV (PR-1)

- Encodage : UTF-8
- Séparateur de champs : virgule (défaut pandas) — inchangé
- Séparateur décimal : point — inchangé
- Timestamps horaires complets conservés (pas d’agrégation journalière)
- Les fichiers temporaires API `command_*_RAW_DATA.csv` ne sont pas concernés
