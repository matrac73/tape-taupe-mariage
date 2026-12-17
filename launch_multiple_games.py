#!/usr/bin/env python3
"""Lance plusieurs parties en parallele. Chaque partie est journalisee dans data/.

Exemples :
    python launch_multiple_games.py                 # 5 parties en meme temps
    python launch_multiple_games.py -n 20 -s 4      # 20 parties, 4 simultanees au maximum
    python launch_multiple_games.py -n 3 --numeroter --sans-envoi
    python launch_multiple_games.py -n 10 --score 250   # chaque partie vise 250 points
"""

import argparse
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import launch_one_game as jeu


def main():
    p = argparse.ArgumentParser(description="Lance plusieurs parties en parallele.")
    p.add_argument("-n", "--nombre", type=int, default=5, help="nombre total de parties (defaut : 5)")
    p.add_argument("-s", "--simultanees", type=int, default=None, help="parties en meme temps (defaut : toutes)")
    p.add_argument("-d", "--decalage", type=float, default=0.5, help="secondes entre deux departs (defaut : 0.5)")
    p.add_argument("--score", type=int, default=jeu.SCORE_CIBLE, help="score a atteindre par partie (defaut : partie parfaite)")
    p.add_argument("--nom", default=jeu.NOM, help="nom affiche au classement")
    p.add_argument("--numeroter", action="store_true", help="ajoute un numero au nom (Nom 1, Nom 2, ...)")
    p.add_argument("--sans-envoi", action="store_true", help="demarre les parties sans envoyer les scores")
    args = p.parse_args()

    simultanees = max(1, min(args.simultanees or args.nombre, args.nombre))
    lot_id = datetime.now().strftime("lot_%Y%m%d_%H%M%S")
    print(f"{lot_id} : {args.nombre} parties, {simultanees} simultanees\n")

    def lancer(i):
        time.sleep((i % simultanees) * args.decalage if i < simultanees else 0)
        nom = f"{args.nom} {i + 1}" if args.numeroter else args.nom
        return jeu.jouer(nom=nom, envoyer=jeu.ENVOYER and not args.sans_envoi, score_cible=args.score, lot_id=lot_id, worker=i + 1)

    debut = time.monotonic()
    with ThreadPoolExecutor(max_workers=simultanees) as pool:
        runs = list(pool.map(lancer, range(args.nombre)))

    print(f"\n{'#':>3}  {'statut':<11} {'score':>6} {'rang':>5} {'duree':>8}  nom")
    for r in runs:
        print(
            f"{r['worker']:>3}  {r['statut']:<11} {str(r.get('score', '-')):>6} "
            f"{str(r.get('rang') or '-'):>5} {r['duree_totale_s']:>7.1f}s  {r['nom']}"
        )
    ok = sum(1 for r in runs if r["statut"] == "ok")
    print(f"\n{ok}/{len(runs)} scores envoyes en {time.monotonic() - debut:.1f} s. Details dans data/.")


if __name__ == "__main__":
    main()
