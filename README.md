# tape-taupe-mariage

Joue automatiquement une partie du jeu de tape-taupe et envoie le score.
Python 3, bibliothèque standard uniquement.

## Utilisation

```bash
python launch_one_game.py                       # une partie parfaite
python launch_one_game.py --score 250           # une partie à 250 points
python launch_multiple_games.py -n 10 -s 5      # 10 parties, 5 en même temps au maximum
python launch_multiple_games.py -n 10 --score 250
```

Le score visé se règle avec `--score` ou la constante `SCORE_CIBLE` de
`launch_one_game.py` (`None` = partie parfaite). Le score réellement joué est le
plus proche possible de la cible, plafonné au score parfait de la partie.

Autres options : `--nom`, `--sans-envoi`, et pour `launch_multiple_games.py`
`-n` nombre de parties, `-s` parties simultanées au maximum, `--numeroter`.

`launch_multiple_games.py` lance une partie toutes les 15 s environ, sans jamais
dépasser 40 lancements par période de 10 min (`MAX_PARTIES` et `PERIODE_S`). Les
lancements récents du journal comptent dans ce quota. Ctrl+C arrête proprement.

## Dashboard

Ouvrir `dashboard.html` (double-clic). Il se met à jour toutes les 3 secondes et
propose une vue chronologique et une vue par densité de score.

## Données

Chaque exécution, réussie ou non, est enregistrée dans `data/` :

- `data/runs.jsonl` : une ligne résumée par exécution (date, nom, statut, score,
  score visé, rang, nombre de taupes, temps de réaction, latences, paramètres,
  erreur éventuelle).
- `data/runs/<run_id>.json` : le détail complet (taupes reçues, coups envoyés,
  payload, réponses du serveur, top 10 au moment de l'envoi). Non versionné
  (plus de 160 Mo pour 10 000 parties) : ces fichiers restent en local.
- `data/runs.js` : copie locale du journal pour le dashboard (non versionnée).

## Résultats sur 10 000 parties

Lot `lot_20261217_132338`, du 17/12/2026 13h23 au 19/12/2026 07h11, parties
parfaites (sans score cible) et sans envoi du score.

| | |
|---|---|
| Parties lancées | 10 000 |
| Parties jouées | 9 992 (100 % au score parfait) |
| Erreurs | 8 (5 `URLError`, 3 `HTTPError`) |
| Score moyen | 415,8 (écart-type 23,9) |
| Score médian | 410 |
| Score min / max | 380 / 460 |

Le score parfait dépend uniquement de la partie tirée par le serveur : 10 points
par bonne taupe, soit entre 38 et 46 bonnes taupes. Les autres chiffres :
78 à 87 taupes par partie (82,8 en moyenne), 33 à 48 mauvaises taupes, durée de
partie de 45 s.

Répartition des scores parfaits :

| Score | Parties | Part |
|---:|---:|---:|
| 460 | 626 | 6,3 % |
| 450 | 838 | 8,4 % |
| 440 | 985 | 9,9 % |
| 430 | 1 173 | 11,7 % |
| 420 | 1 318 | 13,2 % |
| 410 | 1 289 | 12,9 % |
| 400 | 1 350 | 13,5 % |
| 390 | 1 282 | 12,8 % |
| 380 | 1 131 | 11,3 % |

Un score de 460, le maximum observé, ne sort donc que dans environ une partie
sur 16.
