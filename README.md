# tape-taupe-mariage

Joue automatiquement la partie parfaite du jeu de tape-taupe et envoie le score.
Python 3, bibliothèque standard uniquement.

## Utilisation

```bash
python tape_taupe.py            # une partie
python parallele.py -n 10 -s 5  # 10 parties, 5 en même temps
python dashboard.py             # dashboard en direct sur http://127.0.0.1:8000
```

Options de `parallele.py` : `-n` nombre de parties, `-s` parties simultanées,
`-d` secondes entre deux départs, `--nom`, `--numeroter`, `--sans-envoi`.

## Données

Chaque exécution, réussie ou non, est enregistrée dans `data/` :

- `data/runs.jsonl` : une ligne résumée par exécution (date, nom, statut, score,
  rang, nombre de taupes, temps de réaction, latences, paramètres, erreur éventuelle).
- `data/runs/<run_id>.json` : le détail complet (taupes reçues, coups envoyés,
  payload, réponses du serveur, top 10 au moment de l'envoi).

Le dashboard (`index.html`) relit `data/runs.jsonl` toutes les 3 secondes et
propose une vue chronologique et une vue par densité de score.
