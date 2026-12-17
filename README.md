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
  payload, réponses du serveur, top 10 au moment de l'envoi).
- `data/runs.js` : copie locale du journal pour le dashboard (non versionnée).
